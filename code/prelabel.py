"""Pre-label đủ 5 lớp của guideline v0 cho từng clip, xuất 1 file CVAT for video 1.1 (track).

  traffic_light : YOLO26m (COCO 'traffic light'), màu đèn đoán từ ảnh, khử nhấp nháy (>= 3 frame mới đổi)
  traffic_sign  : YOLO26m (COCO 'stop sign') + Mask2Former Mapillary 'Traffic Sign (Front)';
                  bỏ box rơi vào mặt sau biển; nhóm biển đoán từ màu + hình dạng
  drivable      : YOLOP (BDD100K) vùng lái -> polygon
  lane          : YOLOP vạch làn -> polyline; chỉ giữ vạch sơn thật (sáng hơn mặt đường 2 bên, và nếu có
                  Mask2Former thì phải trùng 'Lane Marking - General'); style/color đoán từ ảnh, cố định theo track
  crosswalk     : Mask2Former 'Lane Marking - Crosswalk' -> 1 polygon bao cụm sọc
Áp dụng guideline v0: box tối thiểu 12x12 px; không gán vùng nắp capo / chữ in đáy hình (NO_LABEL_BOTTOM).

Chạy (Day-20/.venv: ultralytics + onnxruntime + transformers):
  python code/prelabel.py --yolo D:/study/AI_Vin/Day-08/models/yolo26m.pt --yolop ../models/yolop-640-640.onnx --m2f
  (--clips c01 c03 để chạy vài clip; bỏ --m2f thì không có crosswalk và biển chỉ từ YOLO)
-> prelabel/<team>_<clip>_prelabel.xml, prelabel/<team>_<clip>_preview.jpg
"""
import argparse
import xml.etree.ElementTree as ET
from collections import Counter

import cv2
import numpy as np

import attr_guess as A
import road_seg as R
from common import FRAMES, ROOT, read_sources
from cvat_xml import box_iou, center_dist

COCO_TO_LABEL = {9: "traffic_light", 11: "traffic_sign"}
IOU_LINK, DIST_LINK, MAX_GAP = 0.3, 1.5, 2
# track quá ngắn gần như luôn là nhiễu (vật thật thấy được qua nhiều frame liên tiếp ở 5 fps)
MIN_TRACK_FRAMES = {"lane": 3, "crosswalk": 2, "drivable": 2, "traffic_light": 2, "traffic_sign": 3}
# guideline v0 mục 2: nắp capo + chữ/logo camera ở đáy hình là vùng không gán (đo trên ảnh)
NO_LABEL_BOTTOM = {"c06": 530, "c08": 665}
SIGN_MAX_BOTTOM = 0.8


# ---------------- box tracks (giống bản cũ) ----------------
def link_boxes(dets_per_frame):
    """dets_per_frame[f] = [(label, box), ...] -> list {label, boxes: {f: box}}.
    Ghép khi IoU >= 0.3 hoặc tâm cách <= 1.5 lần chiều cao box mỗi frame (đèn xa ~20 px dịch nhanh)."""
    tracks, active = [], []
    for f, dets in enumerate(dets_per_frame):
        pairs = []
        for ti, t in enumerate(active):
            lf = max(t["boxes"])
            last = t["boxes"][lf]
            for di, (lab, box) in enumerate(dets):
                if lab != t["label"]:
                    continue
                iou, d = box_iou(last, box), center_dist(last, box)
                if iou >= IOU_LINK or d <= DIST_LINK * (f - lf):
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


def box_keyframes(boxes, must, tol=3.0):
    """chọn ít keyframe nhất sao cho nội suy tuyến tính giữa các keyframe lệch <= tol px ở mọi frame.
    must: các frame bắt buộc là keyframe (đầu/cuối, quanh khoảng mất, frame đổi thuộc tính)."""
    fs = sorted(boxes)
    keys = {fs[0], fs[-1]} | set(must)
    for a, b in zip(fs[:-1], fs[1:]):
        if b - a > 1:
            keys |= {a, b}
    changed = True
    while changed:
        changed = False
        ks = sorted(keys)
        for a, b in zip(ks[:-1], ks[1:]):
            worst, wf = 0.0, None
            for f in fs:
                if a < f < b:
                    t = (f - a) / (b - a)
                    interp = [boxes[a][i] + t * (boxes[b][i] - boxes[a][i]) for i in range(4)]
                    err = max(abs(interp[i] - boxes[f][i]) for i in range(4))
                    if err > worst:
                        worst, wf = err, f
            if worst > tol:
                keys.add(wf)
                changed = True
    return keys


# ---------------- XML ----------------
def pts_str(pts):
    return ";".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def write_xml(tracks, n_frames, path):
    """tracks: list {label, kind: box|polygon|polyline, frames: {f: geom}, attrs: {f: dict}, keys: set}"""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    task = ET.SubElement(ET.SubElement(root, "meta"), "task")
    ET.SubElement(task, "size").text = str(n_frames)
    for tid, t in enumerate(tracks):
        tr = ET.SubElement(root, "track", id=str(tid), label=t["label"], source="auto")
        fs = sorted(t["frames"])
        keys = t.get("keys") or set(fs)
        for f in fs:
            if f not in keys:
                continue
            g = t["frames"][f]
            common = dict(frame=str(f), keyframe="1", outside="0", occluded="0", z_order="0")
            if t["kind"] == "box":
                el = ET.SubElement(tr, "box", **common, xtl=f"{g[0]:.2f}", ytl=f"{g[1]:.2f}", xbr=f"{g[2]:.2f}", ybr=f"{g[3]:.2f}")
            else:
                el = ET.SubElement(tr, t["kind"], **common, points=pts_str(g))
            for k, v in t["attrs"].get(f, {}).items():
                ET.SubElement(el, "attribute", name=k).text = v
            # vật biến mất giữa chừng (> MAX_GAP) đã thành track khác; khoảng mất ngắn: CVAT nội suy
        last = fs[-1]
        if last + 1 < n_frames:
            g = t["frames"][last]
            common = dict(frame=str(last + 1), keyframe="1", outside="1", occluded="0", z_order="0")
            if t["kind"] == "box":
                el = ET.SubElement(tr, "box", **common, xtl=f"{g[0]:.2f}", ytl=f"{g[1]:.2f}", xbr=f"{g[2]:.2f}", ybr=f"{g[3]:.2f}")
            else:
                el = ET.SubElement(tr, t["kind"], **common, points=pts_str(g))
            for k, v in t["attrs"].get(last, {}).items():
                ET.SubElement(el, "attribute", name=k).text = v
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


# ---------------- preview ----------------
COLORS = {"traffic_light": (0, 0, 255), "traffic_sign": (255, 120, 0), "drivable": (0, 200, 0),
          "lane": (255, 0, 255), "crosswalk": (0, 220, 255)}


def preview(files, tracks, path):
    tiles = []
    for fi in (0, len(files) // 2, len(files) - 1):
        im = cv2.imread(str(files[fi]))
        for tid, t in enumerate(tracks):
            if fi not in t["frames"]:
                continue
            g, col = t["frames"][fi], COLORS[t["label"]]
            a = t["attrs"].get(fi, {})
            tag = f"#{tid} " + "/".join(a.values())
            if t["kind"] == "box":
                cv2.rectangle(im, (int(g[0]), int(g[1])), (int(g[2]), int(g[3])), col, 2)
                org = (int(g[0]), max(12, int(g[1]) - 4))
            else:
                cv2.polylines(im, [np.array(g, np.int32)], t["kind"] == "polygon", col, 3)
                org = tuple(int(v) for v in g[len(g) // 2])
            cv2.putText(im, tag, org, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 3)
            cv2.putText(im, tag, org, cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)
        tiles.append(cv2.resize(im, (640, 360)))
    cv2.imwrite(str(path), np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 85])


# ---------------- main ----------------
def run_clip(clip, files, yolo, sess, m2f, args):
    import m2f_seg as M
    img0 = cv2.imread(str(files[0]))
    H, W = img0.shape[:2]
    cut = NO_LABEL_BOTTOM.get(clip, H)
    n = len(files)
    dets, drv, lanes, xwalk = [], [], [], []
    for f, fp in enumerate(files):
        img = cv2.imread(str(fp))
        seg = m2f.seg(clip, fp) if m2f else None
        # đèn / biển
        r = yolo.predict(str(fp), conf=args.conf, classes=list(COCO_TO_LABEL), device="cpu", verbose=False)[0]
        d = []
        for b, c in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist()):
            if b[2] - b[0] < args.min_size or b[3] - b[1] < args.min_size or (b[1] + b[3]) / 2 >= cut:
                continue
            lab = COCO_TO_LABEL[int(c)]
            if lab == "traffic_sign" and seg is not None and M.back_of_sign(seg, b):
                continue  # mặt sau biển: không gán
            d.append((lab, tuple(map(float, b))))
        if seg is not None:
            for b in M.sign_boxes(seg, cut, args.min_size):
                if all(box_iou(b, o) < 0.3 for lab, o in d if lab == "traffic_sign"):
                    d.append(("traffic_sign", b))
        # biển báo luôn treo cao; box có đáy ở 20% dưới cùng khung hình là tấm phản quang trên dải phân
        # cách, chân rào... (Mask2Former hay nhầm thành biển)
        d = [(lab, b) for lab, b in d if lab != "traffic_sign" or b[3] <= SIGN_MAX_BOTTOM * H]
        dets.append(d)
        # mặt đường
        da, ll = R.yolop_masks(sess, img)
        drv.append(R.drivable_polygons(da, cut))
        ls = R.lane_polylines(ll, img, cut)
        if seg is not None:
            ls = [L for L in ls if M.lane_support(seg, L["points"]) >= args.lane_support]
        lanes.append(ls)
        xwalk.append(M.crosswalk_polygons(seg, cut) if seg is not None else [])

    tracks = []
    dropped = Counter()
    # đèn / biển
    for t in link_boxes(dets):
        fs = sorted(t["boxes"])
        imgs = {}
        if t["label"] == "traffic_light":
            raw = [A.light_color(imgs.setdefault(f, cv2.imread(str(files[f]))), t["boxes"][f]) for f in fs]
            if all(c == "off" for c in raw) and not args.keep_dark_lights:
                # không frame nào thấy bóng sáng = mặt sau / mặt bên cụm đèn, không quay về xe mình
                # -> guideline v0 mục 2: chỉ gán đèn đúng hướng lưu thông của xe gắn cam
                dropped["traffic_light"] += 1
                continue
            seq = A.stable_sequence(raw)
            attrs = {f: {"color": c} for f, c in zip(fs, seq)}
            must = {f for i, f in enumerate(fs[1:], 1) if seq[i] != seq[i - 1]}
        else:
            g = A.majority([A.sign_group(cv2.imread(str(files[f])), t["boxes"][f]) for f in fs], "indication")
            attrs = {f: {"group": g} for f in fs}
            must = set()
        tracks.append({"label": t["label"], "kind": "box", "frames": t["boxes"], "attrs": attrs,
                       "keys": box_keyframes(t["boxes"], must)})
    # drivable / crosswalk: nối theo IoU polygon
    for label, items in (("drivable", drv), ("crosswalk", xwalk)):
        for t in R.link(items, lambda a, b: -R.polygon_iou(a, b, (H, W)), lambda s, gap: -s >= 0.3):
            tracks.append({"label": label, "kind": "polygon", "frames": t["frames"], "attrs": {}})
    # lane: nối theo khoảng cách ngang; thuộc tính cố định theo track (đa số phiếu) để không nhấp nháy
    lane_items = [[L for L in ls] for ls in lanes]
    lane_tracks = R.link(lane_items, lambda a, b: R.polyline_dist(a["points"], b["points"]),
                         lambda s, gap: s <= 25 + 15 * (gap - 1))
    for t in R.merge_lane_tracks(lane_tracks, lambda L: L["points"]):
        color = Counter(L["color"] for L in t["frames"].values()).most_common(1)[0][0]
        style = Counter(L["style"] for L in t["frames"].values()).most_common(1)[0][0]
        tracks.append({"label": "lane", "kind": "polyline",
                       "frames": {f: L["points"] for f, L in t["frames"].items()},
                       "attrs": {f: {"style": style, "color": color} for f in t["frames"]}})
    tracks = [t for t in tracks if len(t["frames"]) >= MIN_TRACK_FRAMES[t["label"]]]
    return tracks, n, dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yolo", required=True, help="trọng số YOLO COCO (vd yolo26m.pt)")
    ap.add_argument("--yolop", required=True, help="yolop-640-640.onnx")
    ap.add_argument("--m2f", action="store_true", help="dùng Mask2Former Mapillary (crosswalk, biển, xác nhận vạch)")
    ap.add_argument("--clips", nargs="*")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--min-size", type=float, default=12, help="guideline v0 quy tắc 3: box >= 12x12 px")
    ap.add_argument("--keep-dark-lights", action="store_true",
                    help="giữ cả đèn không thấy bóng sáng nào (mặc định bỏ: mặt sau/bên cụm đèn)")
    ap.add_argument("--lane-support", type=float, default=0.3,
                    help="tỉ lệ điểm vạch tối thiểu nằm trên 'Lane Marking - General' (khi có --m2f)")
    args = ap.parse_args()

    import onnxruntime as ort
    from ultralytics import YOLO
    import m2f_seg as M
    yolo = YOLO(args.yolo)
    sess = ort.InferenceSession(args.yolop, providers=["CPUExecutionProvider"])
    m2f = M.M2F(ROOT / "prelabel_cache") if args.m2f else None
    out = ROOT / "prelabel"
    out.mkdir(exist_ok=True)
    for clip in args.clips or [r["clip_id"] for r in read_sources()]:
        files = sorted((FRAMES / clip).glob("*.jpg"))
        team = files[0].name.split(f"_{clip}_")[0]
        tracks, n, dropped = run_clip(clip, files, yolo, sess, m2f, args)
        write_xml(tracks, n, out / f"{team}_{clip}_prelabel.xml")
        preview(files, tracks, out / f"{team}_{clip}_preview.jpg")
        cnt = Counter(t["label"] for t in tracks)
        print(f"{clip}: " + ", ".join(f"{k} {cnt.get(k, 0)}" for k in COLORS)
              + (f"  (bỏ {dropped['traffic_light']} đèn không thấy bóng sáng)" if dropped else ""), flush=True)


if __name__ == "__main__":
    main()
