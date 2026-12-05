"""Round 1 c05 (Phát): đường trên cao Vành đai 3, ban ngày.

Vạch (5, đều trắng), đường thô đo tay trên ảnh lưới (fgrid.py) rồi bám mask vạch sơn:
  L  liền, sát dải phân cách giữa      R1 liền, mép phải làn xe mình
  R2 đứt, song song sát R1 (vạch đôi)  R3 đứt, chia 2 làn bên phải (gần nằm ngang -> dò theo cột)
  R4 liền, mép đường sát dải phân cách phải (gần nằm ngang)
  Pre-label vòng 2: 2 "vạch đứt" bên trái là bóng hàng rào -> xoá; R1 bị đứt thành 2 track -> 1; thiếu R2, R3, R4.
drivable: từ vạch L sang vạch mép R4, tới đáy ảnh (phủ cả phần dưới xe, cách hiểu EC-02 của Phát).
Biển: tam giác "ĐI CHẬM" = cảnh báo (`warning`; model đoán nhầm `prohibition`). Model dừng ở f16, biển còn tới f19:
  f17-19 bám bằng template, mọi frame ôm sát theo màu đỏ/vàng; box cao hơn rộng là dính cột sơn đỏ-trắng -> cắt.
Không gán: khối xanh giữa ảnh là bảng quảng cáo; đường cao tốc không có đèn.
"""
import numpy as np
import annio, boxtrack
from lanes_common import track_mask, pts_of, temporal_poly

LN = [  # tên, đường thô [(x,y)...], dải t, thoải?, kiểu
    ("L", [(548, 498), (215, 720)], 505, 719, False, "solid"),
    ("R1", [(606, 500), (890, 720)], 505, 719, False, "solid"),
    ("R2", [(624, 505), (955, 720)], 512, 719, False, "dashed"),
    ("R3", [(612, 500), (1280, 632)], 700, 1279, True, "dashed"),
    ("R4", [(610, 497), (1200, 555)], 700, 1279, True, "solid"),
]
res = {}
for k, r, t0, t1, sh, style in LN:
    grid, V, st = track_mask("c05", r, t0, t1, shallow=sh, name=k, smooth=False)
    res[k] = (grid, temporal_poly(V, deg=2), sh, style)
tracks = []
dv = {"label": "drivable", "type": "polygon", "frames": {}}
for f in range(20):
    gL, VL, _, _ = res["L"]; g4, V4, _, _ = res["R4"]
    left = pts_of(gL, VL[f], False, n=6)          # y = 505 -> 719
    right = pts_of(g4, V4[f], True, n=6)          # x = 700 -> 1279
    dv["frames"][f] = {"geom": [left[-1]] + left[::-1][1:] + right + [(1279.0, 719.0)], "attrs": {}}
tracks.append(dv)
for k, (grid, V, sh, style) in res.items():
    tracks.append({"label": "lane", "type": "polyline",
                   "frames": {f: {"geom": pts_of(grid, V[f], sh, n=7), "attrs": {"style": style, "color": "white"}} for f in V}})

base = annio.load_tracks(annio.BASE / "teamQ_c05_phat_base.xml")
B = {f: s["geom"] for f, s in [t for t in base if t["label"] == "traffic_sign"][0]["frames"].items()}
for f, (b, score) in boxtrack.follow("c05", 16, B[16], [17, 18, 19]).items():
    B[f] = tuple(int(round(v)) for v in b)
S = {}
for f in range(20):
    x1, y1, x2, y2 = [float(v) for v in boxtrack.tight_color("c05", f, B[f])]
    if (y2 - y1) > (x2 - x1): y2 = y1 + 0.9 * (x2 - x1)
    S[f] = (x1, y1, x2, y2)
tracks.append({"label": "traffic_sign", "type": "box", "frames": {f: {"geom": S[f], "attrs": {"group": "warning"}} for f in S}})
annio.save(tracks, annio.OUT / "teamQ_c05_phat_build.xml")
print("->", annio.OUT / "teamQ_c05_phat_build.xml")
