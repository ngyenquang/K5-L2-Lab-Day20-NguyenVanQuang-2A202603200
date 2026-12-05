"""Round 1 c01 (Phát, overlap): giao lộ đêm dưới gầm cầu vượt.

Điểm xuất phát giống Hưng: pre-label vòng 1 (chỉ đèn, prelabel_eval/teamQ_c01_prelabel_v1.xml). Các lớp vòng 1
không có (drivable, crosswalk, lane, biển) vẽ thêm với trợ giúp: mặt nạ Mask2Former (drivable), polygon vạch qua đường
của pre-label vòng 2 (prelabel_eval/teamQ_c01_phat_base_v2.xml), bám vạch theo ảnh; mọi frame soát lại bằng mắt.

Quyết định (ứng viên Task 5):
- drivable phủ cả phần đường dưới xe (EC-02); biên xa sau xe nội suy/lan truyền theo thời gian (drivable.py).
- crosswalk: bao lồi -> phủ cả phần dưới xe; f0-f8 (sau đó ra khỏi đáy ảnh).
- Box đèn = cả cụm: thân đèn + bảng đếm ngược gắn liền. Đèn đang sáng xác định theo màu (lights.py), màu cố định
  vì 4 s không đổi pha: giữa đỏ (đếm 52->51), giữa xanh, 2 cụm đỏ xa bên trái, đèn xanh góc phải (f0-f12, ra khỏi khung),
  đèn cột trái (f0-f2, đo tay).
- Không gán: màn LED xanh bên trái (quảng cáo), tờ dán dưới dầm cầu (model gán `indication`), cặp biển xa
  "cấm đi ngược chiều" + R.302 (chỉ ~12x11 px < 12x12, quy tắc 3), đèn người đi bộ / đèn quay ngang.
"""
import cv2
import numpy as np
import annio, boxtrack, drivable, lights
from lanes_common import track_mask, pts_of, temporal_poly

V2 = annio.load_tracks(annio.BASE / "teamQ_c01_phat_base_v2.xml")
tracks = []
PR = drivable.smooth_profiles(drivable.profiles("c01"))
tracks.append({"label": "drivable", "type": "polygon",
               "frames": {f: {"geom": drivable.polygon_from_profile(PR[f]), "attrs": {}} for f in range(20)}})

cw = [t for t in V2 if t["label"] == "crosswalk"][0]
def hull(p):
    h = cv2.convexHull(np.array(p, np.float32)); return [(float(x), float(y)) for x, y in h[:, 0]]
tracks.append({"label": "crosswalk", "type": "polygon", "frames": {f: {"geom": hull(s["geom"]), "attrs": {}} for f, s in cw["frames"].items()}})
cw_top = {f: min(y for _, y in s["geom"]) for f, s in cw["frames"].items()}

# vạch đứt trắng L1, f4-f19: f4-14 đa thức bậc 2; f15-19 vạch rất mờ -> đường thẳng, chỉ phần thấy được (y >= 560)
ln = [t for t in V2 if t["label"] == "lane"][0]
rough = {f: s["geom"] for f, s in ln["frames"].items()}
rough.update({f: [(282, 664), (369, 589)] for f in (16, 17, 18, 19)})       # 2 vạch đứt đo tay ở f19
grid, V, st = track_mask("c01", rough, 470, 719, name="L1", thr=18, frames=range(4, 15), smooth=False, S1=25)
_, V2b, st2 = track_mask("c01", rough, 470, 719, name="L1 thẳng", thr=18, frames=range(14, 20), smooth=False, S1=25, deg=1)
for f in range(15, 20): V[f], st[f] = V2b[f], st2[f]
good = [f for f in V if st[f][0] >= 15 and st[f][1] <= 2.0]
G = np.array(sorted(good)); A = np.array([V[f] for f in G])
L = {f: (V[f] if f in good else np.array([np.interp(f, G, A[:, j]) for j in range(len(grid))])) for f in range(4, 20)}
LS = temporal_poly(L, deg=3); LP = {}
for f in range(4, 20):
    ylo = max(470.0 if f < 15 else 560.0, (st[f][2][0] if st[f][2] is not None and f in good else 520.0) - 4)
    yhi = 719.0 if f not in cw_top else min(719.0, cw_top[f] - 2)                # không kéo vạch vào vạch qua đường
    LP[f] = pts_of(grid, LS[f], lo=ylo, hi=yhi, n=6)
tracks.append({"label": "lane", "type": "polyline", "frames": {f: {"geom": LP[f], "attrs": {"style": "dashed", "color": "white"}} for f in LP}})

A0 = {0: (52, 135, 92, 284), 1: (17, 116, 63, 275), 2: (0, 98, 28, 265)}        # đèn cột trái, đo tay
tracks.append({"label": "traffic_light", "type": "box", "frames": {f: {"geom": b, "attrs": {"color": "red"}} for f, b in A0.items()}})
UNITS = [  # tên, màu, box ở f0 (đo trên ảnh), tham số bám
    ("Rc", "red", (576, 345, 604, 367), dict(vmin=200)),
    ("Gc", "green", (618, 347, 651, 376), dict(vmin=200)),
    ("U1", "red", (176, 349, 189, 362), dict(vmin=150, grow=8)),
    ("U2", "red", (204, 354, 215, 366), dict(vmin=150, grow=8)),
    ("Rg", "green", (1087, 384, 1100, 395), dict(vmin=200)),
]
for k, color, b0, kw in UNITS:
    r = lights.track_unit("c01", color, b0, list(range(20)), **kw)
    S = lights.smooth_boxes({f: v for f, v in r.items() if v})
    tracks.append({"label": "traffic_light", "type": "box", "frames": {f: {"geom": b, "attrs": {"color": color}} for f, b in S.items()}})

hl = [t for t in V2 if t["label"] == "traffic_sign" and t["id"] == 2][0]           # biển hạn chế chiều cao 4,75 m
HB = {}
for f, s in hl["frames"].items():
    b = boxtrack.tight_color("c01", f, s["geom"], colors=("red",), grow=0.3, smin=70, vmin=60)
    HB[f] = tuple(float(v) for v in (b if b is not None else s["geom"]))
HB = lights.smooth_boxes(HB, tol=2.0)
tracks.append({"label": "traffic_sign", "type": "box", "frames": {f: {"geom": b, "attrs": {"group": "prohibition"}} for f, b in HB.items()}})
annio.save(tracks, annio.OUT / "teamQ_c01_phat_build.xml")
print("->", annio.OUT / "teamQ_c01_phat_build.xml")
