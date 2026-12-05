"""Vẽ mọi track của 1 file CVAT video (export, đủ mọi frame) lên frame để soát; ghép 2 cột.
python code/assist/render.py FILE.xml CLIP TÊN_RA [--frames 0,5,10] [--scale 0.5] [--per 4] [--crop x1,y1,x2,y2] [--only lane,drivable] [--thin]
Ảnh ra ở assist_out/ (không commit: có biển số, mặt người)."""
import argparse, cv2, numpy as np
from annio import load_tracks, frame_path, OUT
COL = {"traffic_light": (0, 0, 255), "traffic_sign": (255, 120, 0), "drivable": (0, 200, 0), "lane": (0, 255, 255), "crosswalk": (255, 0, 255)}
ap = argparse.ArgumentParser(); ap.add_argument("xml"); ap.add_argument("clip"); ap.add_argument("out")
ap.add_argument("--frames"); ap.add_argument("--scale", type=float, default=0.5); ap.add_argument("--per", type=int, default=4)
ap.add_argument("--crop"); ap.add_argument("--only"); ap.add_argument("--thin", action="store_true")
a = ap.parse_args()
tracks = load_tracks(a.xml) if a.xml != "-" else []
if a.only: tracks = [t for t in tracks if t["label"] in a.only.split(",")]
frames = [int(x) for x in a.frames.split(",")] if a.frames else list(range(20))
tiles = []
for f in frames:
    im = cv2.imread(str(frame_path(a.clip, f))); ov = im.copy()
    for t in tracks:
        if f not in t["frames"]: continue
        s = t["frames"][f]; g = s["geom"]; col = COL[t["label"]]
        tag = f"{t['id']}" + ("" if not s["attrs"] else ":" + "/".join(v[:3] for v in s["attrs"].values())) + ("*" if s["occluded"] else "")
        if t["type"] == "box":
            cv2.rectangle(im, (int(g[0]), int(g[1])), (int(g[2]), int(g[3])), col, 1); org = (int(g[0]), max(12, int(g[1]) - 3))
        else:
            pts = np.array(g, np.int32)
            if t["type"] == "polygon": cv2.fillPoly(ov, [pts], col)
            cv2.polylines(im, [pts], t["type"] == "polygon", col, 1 if a.thin else 2)
            [cv2.circle(im, tuple(int(v) for v in p), 3, col, -1) for p in pts if not a.thin]
            org = tuple(int(v) for v in g[len(g) // 2])
        cv2.putText(im, tag, org, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
        cv2.putText(im, tag, org, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    im = cv2.addWeighted(ov, 0.25, im, 0.75, 0)
    if a.crop:
        x1, y1, x2, y2 = map(int, a.crop.split(",")); im = im[y1:y2, x1:x2]
    im = cv2.resize(im, None, fx=a.scale, fy=a.scale)
    cv2.putText(im, f"f{f}", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2); tiles.append(im)
OUT.mkdir(exist_ok=True)
for i in range(0, len(tiles), a.per):
    grp = tiles[i:i + a.per]
    while len(grp) % 2 and a.per > 1: grp.append(np.zeros_like(grp[0]))
    rows = [np.hstack(grp[j:j + 2]) for j in range(0, len(grp), 2)] if a.per > 1 else grp
    cv2.imwrite(str(OUT / f"{a.out}_{i // a.per}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("ảnh ở", OUT)
