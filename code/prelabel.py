"""Pre-label clip bằng YOLO (COCO) chạy CPU, nối box thành track, xuất CVAT for video 1.1.

YOLO COCO chỉ biết 'traffic light' (lớp 9) và 'stop sign' (lớp 11):
  traffic light -> traffic_light      stop sign -> traffic_sign
Không có lane / drivable / crosswalk... -> người gán tự vẽ (tính là "bỏ sót" ở prelabel_acceptance).

Nối track: frame sau ghép với track đang mở cùng lớp nếu IoU >= 0.3 (ghép tham lam IoU cao trước).
Track mất tối đa MAX_GAP frame vẫn giữ ID (CVAT nội suy phần mất); quá thì đóng track (outside=1).

Bỏ box nhỏ hơn 12×12 px (guideline v0, quy tắc 3) để người gán khỏi phải xoá đèn/biển ở quá xa.

Thuộc tính: model không biết màu đèn / nhóm biển nên mặc định KHÔNG ghi thuộc tính (CVAT lấy giá trị
mặc định của project khi import, người gán phải sửa). Truyền --labels <file nhãn CVAT dạng JSON> nếu muốn
ghi sẵn default_value của từng thuộc tính.

Chạy (venv có ultralytics):
  python code/prelabel.py --model D:/study/AI_Vin/Day-08/models/yolo26m.pt            # cả 10 clip
  python code/prelabel.py --model ... --clips c03 c04 --labels labels.json
-> prelabel/<team>_<clip>_prelabel.xml  và  prelabel/<team>_<clip>_preview.jpg
"""
import argparse
import json
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

from common import FRAMES, ROOT, read_sources
from cvat_xml import box_iou, center_dist

COCO_TO_LABEL = {9: "traffic_light", 11: "traffic_sign"}
IOU_LINK, DIST_LINK, MAX_GAP = 0.3, 1.5, 2


def link_tracks(dets_per_frame):
    """dets_per_frame[f] = [(label, box), ...] -> list of {label, boxes: {frame: box}}

    Ghép được khi IoU >= IOU_LINK, HOẶC khi tâm cách nhau <= DIST_LINK lần chiều cao box cho mỗi
    frame trôi qua (đèn ở xa chỉ ~15-25 px, ở 5 fps xe rẽ làm box dịch xa hơn kích thước của nó
    nên IoU giữa 2 frame gần như bằng 0). Ưu tiên cặp IoU cao, rồi cặp tâm gần.
    """
    tracks, active = [], []
    for f, dets in enumerate(dets_per_frame):
        pairs = []
        for ti, t in enumerate(active):
            last_f = max(t["boxes"])
            last = t["boxes"][last_f]
            for di, (lab, box) in enumerate(dets):
                if lab != t["label"]:
                    continue
                iou, d = box_iou(last, box), center_dist(last, box)
                if iou >= IOU_LINK or d <= DIST_LINK * (f - last_f):
                    pairs.append((-iou, d, ti, di))
        used_t, used_d = set(), set()
        for _, _, ti, di in sorted(pairs):
            if ti in used_t or di in used_d:
                continue
            active[ti]["boxes"][f] = dets[di][1]
            used_t.add(ti)
            used_d.add(di)
        for di, (lab, box) in enumerate(dets):
            if di not in used_d:
                t = {"label": lab, "boxes": {f: box}}
                tracks.append(t)
                active.append(t)
        active = [t for t in active if f - max(t["boxes"]) <= MAX_GAP]
    return tracks


def to_cvat_xml(tracks, n_frames, default_attrs):
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    task = ET.SubElement(ET.SubElement(root, "meta"), "task")
    ET.SubElement(task, "size").text = str(n_frames)
    labs = ET.SubElement(task, "labels")
    for name in sorted(set(COCO_TO_LABEL.values())):
        ET.SubElement(ET.SubElement(labs, "label"), "name").text = name

    def add_box(tr, f, b, outside):
        el = ET.SubElement(tr, "box", frame=str(f), keyframe="1", outside=outside, occluded="0",
                           xtl=f"{b[0]:.2f}", ytl=f"{b[1]:.2f}", xbr=f"{b[2]:.2f}", ybr=f"{b[3]:.2f}", z_order="0")
        for k, v in default_attrs.get(tr.get("label"), {}).items():
            ET.SubElement(el, "attribute", name=k).text = v

    for tid, t in enumerate(tracks):
        tr = ET.SubElement(root, "track", id=str(tid), label=t["label"], source="auto")
        frames = sorted(t["boxes"])
        for f in frames:
            add_box(tr, f, t["boxes"][f], "0")
        if frames[-1] + 1 < n_frames:  # đóng track: vật ra khỏi khung
            add_box(tr, frames[-1] + 1, t["boxes"][frames[-1]], "1")
    ET.indent(root)
    return ET.ElementTree(root)


def preview(files, tracks, path):
    """frame đầu, giữa, cuối có vẽ box + ID track (đỏ = đèn, xanh = biển)"""
    thumbs = []
    for fi in (0, len(files) // 2, len(files) - 1):
        im = Image.open(files[fi]).convert("RGB")
        d = ImageDraw.Draw(im)
        for tid, t in enumerate(tracks):
            if fi in t["boxes"]:
                b = t["boxes"][fi]
                d.rectangle(b, outline=(255, 0, 0) if t["label"] == "traffic_light" else (0, 255, 0), width=3)
                d.text((b[0], b[1] - 12), f"#{tid}", fill=(255, 255, 0))
        thumbs.append(im.resize((640, 360)))
    sheet = Image.new("RGB", (640 * 3, 360))
    for i, im in enumerate(thumbs):
        sheet.paste(im, (640 * i, 0))
    sheet.save(path, quality=85)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--clips", nargs="*", help="mặc định: mọi clip trong sources.csv")
    ap.add_argument("--labels", help="file nhãn CVAT (JSON) để điền thuộc tính mặc định")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--min-size", type=float, default=12,
                    help="bỏ box nhỏ hơn N×N px (guideline v0 quy tắc 3: box tối thiểu 12×12 px)")
    args = ap.parse_args()

    default_attrs = {}
    if args.labels:
        for lab in json.load(open(args.labels, encoding="utf-8")):
            default_attrs[lab["name"]] = {a["name"]: a["default_value"] for a in lab.get("attributes", [])}

    from ultralytics import YOLO
    model = YOLO(args.model)
    out = ROOT / "prelabel"
    out.mkdir(exist_ok=True)
    clips = args.clips or [r["clip_id"] for r in read_sources()]
    for clip in clips:
        files = sorted((FRAMES / clip).glob("*.jpg"))
        team = files[0].name.split(f"_{clip}_")[0]
        dets = []
        for f in files:
            r = model.predict(str(f), conf=args.conf, classes=list(COCO_TO_LABEL), device="cpu", verbose=False)[0]
            dets.append([(COCO_TO_LABEL[int(c)], tuple(map(float, b)))
                         for b, c in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist())
                         if b[2] - b[0] >= args.min_size and b[3] - b[1] >= args.min_size])
        tracks = link_tracks(dets)
        xml_path = out / f"{team}_{clip}_prelabel.xml"
        to_cvat_xml(tracks, len(files), default_attrs).write(xml_path, encoding="utf-8", xml_declaration=True)
        preview(files, tracks, out / f"{team}_{clip}_preview.jpg")
        print(f"{clip}: {sum(len(d) for d in dets):3d} box / {len(files)} frame -> {len(tracks):2d} track "
              f"({sum(t['label'] == 'traffic_light' for t in tracks)} traffic_light, "
              f"{sum(t['label'] == 'traffic_sign' for t in tracks)} traffic_sign)")


if __name__ == "__main__":
    main()
