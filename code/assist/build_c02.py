"""Round 1 c02 (Phát, overlap): giao lộ ban ngày, xe máy dày đặc.

Điểm xuất phát giống Hưng: pre-label vòng 1 (chỉ đèn, prelabel_eval/teamQ_c02_prelabel_v1.xml).
- drivable: mặt nạ Mask2Former, phủ cả phần đường dưới xe (EC-02); không vượt qua vỉa hè/bó vỉa trong cùng cột.
- lane: vạch đứt trắng đã mờ bên phải, f3-f19 (f0-2 bị xe máy che); f9-12 bộ bám dính mép xe máy -> nội suy.
- Đèn (cụm = bảng đếm ngược + thân đèn), cả hai xanh suốt clip:
  LA cột trái: đo tay 5 keyframe (f0,5,10,15,19), CVAT-style nội suy tuyến tính (bám màu mất bóng mũi tên từ f5).
  LB cột phải: bám màu từ f2 (đếm 32->28 + bóng xanh); f0 đo tay (model vòng 1 chỉ bắt từ f4), f1 nội suy.
- Biển: bảng xanh nhiều chữ trên cột sơn đỏ-trắng bên phải -> `indication`, f0-f17 (f18 ra khỏi khung).
Không gán: bảng xanh "BẢO HIỂM..." giữa ảnh (quảng cáo; model vòng 2 gán `mandatory`), cặp biển tròn xa
("cấm đi ngược chiều" + R.302) ~12x11 px < 12x12, đèn trên giá ngang xa (cao ~7 px), đèn người đi bộ,
đầu đèn đen trên giá trái (quay ngang, không thấy mặt đèn).
"""
import numpy as np
import annio, boxtrack, drivable, lights
from lanes_common import track_mask, pts_of, temporal_poly

tracks = []
PR = drivable.smooth_profiles(drivable.profiles("c02"))
tracks.append({"label": "drivable", "type": "polygon",
               "frames": {f: {"geom": drivable.polygon_from_profile(PR[f]), "attrs": {}} for f in range(20)}})

g, V, st = track_mask("c02", {f: [(1051, 599), (1143, 641)] for f in range(3, 20)}, 980, 1279, shallow=True,
                      name="R", thr=12, frames=range(3, 20), smooth=False, S1=20, deg=1)
good = [f for f in V if f not in (9, 10, 11, 12) and st[f][0] >= 15 and st[f][1] <= 4.0]
G = np.array(sorted(good)); A = np.array([V[f] for f in G])
X = {f: (V[f] if f in good else np.array([np.interp(f, G, A[:, j]) for j in range(len(g))])) for f in range(3, 20)}
XS = temporal_poly(X, deg=2)
LP = {f: pts_of(g, XS[f], shallow=True, n=5, lo=990) for f in range(3, 20)}
tracks.append({"label": "lane", "type": "polyline", "frames": {f: {"geom": LP[f], "attrs": {"style": "dashed", "color": "white"}} for f in LP}})

KA = {0: (324, 288, 338, 338), 5: (284, 272, 296, 330), 10: (221, 249, 236, 317), 15: (120, 209, 142, 296), 19: (0, 159, 22, 264)}
ks = sorted(KA)
LA = {f: tuple(float(np.interp(f, ks, [KA[k][j] for k in ks])) for j in range(4)) for f in range(20)}
r = lights.track_unit("c02", "green", (773, 315, 785, 361), list(range(20)), vmin=140, smin=80, grow=10, margin=2)
LB = {f: tuple(b) for f, b in r.items() if b is not None and f >= 2}
LB[0] = (773, 315, 785, 361)
LB[1] = tuple((np.array(LB[0]) + np.array(LB[2])) / 2)
LB = lights.smooth_boxes(LB, tol=2.5)
tracks.append({"label": "traffic_light", "type": "box", "frames": {f: {"geom": b, "attrs": {"color": "green"}} for f, b in LA.items()}})
tracks.append({"label": "traffic_light", "type": "box", "frames": {f: {"geom": b, "attrs": {"color": "green"}} for f, b in LB.items()}})

S4 = {0: (848, 360, 879, 381)}
for f, (b, score) in boxtrack.follow("c02", 0, S4[0], list(range(1, 20))).items():
    t = boxtrack.tight_color("c02", f, b, colors=("blue",), grow=0.3, smin=70, vmin=50)
    if t is not None: S4[f] = tuple(float(v) for v in t)
S4 = lights.smooth_boxes(S4, tol=2.5)
S4 = {f: (b[0], b[1], min(b[2], 1279.0), b[3]) for f, b in S4.items()}
tracks.append({"label": "traffic_sign", "type": "box", "frames": {f: {"geom": b, "attrs": {"group": "indication"}} for f, b in S4.items()}})
annio.save(tracks, annio.OUT / "teamQ_c02_phat_build.xml")
print("->", annio.OUT / "teamQ_c02_phat_build.xml")
