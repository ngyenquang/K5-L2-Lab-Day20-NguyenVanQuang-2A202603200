"""Round 1 c06 (Phát): cao tốc, 3 vạch trắng (trái liền, giữa đứt, phải liền) + drivable giữa 2 vạch biên.

Đầu vào: pre-label vòng 2 đã import CVAT (prelabel_eval/teamQ_c06_phat_base.xml) làm đường thô cho từng vạch.
- Vạch: bám mask vạch sơn (top-hat) quanh đường thô, 2 lượt (rộng rồi hẹp), làm mượt theo thời gian (đa thức bậc 2).
- drivable: lên theo vạch biên trái, xuống theo vạch biên phải; đáy y = 529 (vùng không gán y >= 530: capo + chữ VIETMAP).
  Lề khẩn cấp ngoài vạch phải không tính (model vẽ mảnh vụn ở đó -> bỏ).
"""
import numpy as np
import annio
from lanes_common import track_mask, pts_of, temporal_poly

T = annio.load_tracks(annio.BASE / "teamQ_c06_phat_base.xml")
lanes = {t["id"]: t for t in T if t["label"] == "lane"}
Y_BOT = 529.0
cfg = {1: (322, "solid"), 2: (322, "dashed"), 3: (328, "solid")}   # id vạch trong base: (y trên cùng, kiểu)
res = {}
for lid, (ytop, style) in cfg.items():
    rough = {f: s["geom"] for f, s in lanes[lid]["frames"].items()}
    grid, V, st = track_mask("c06", rough, ytop, Y_BOT, name=f"lane{lid}", smooth=False)
    res[lid] = (grid, temporal_poly(V, deg=2), style)
out = []
for lid, (grid, X, style) in res.items():
    out.append({"label": "lane", "type": "polyline",
                "frames": {f: {"geom": pts_of(grid, X[f], n=7), "attrs": {"style": style, "color": "white"}} for f in X}})
dv = {"label": "drivable", "type": "polygon", "frames": {}}
for f in range(20):
    g1, X1, _ = res[1]; g3, X3, _ = res[3]
    ys = np.linspace(g1[0], g1[-1], 7)
    left = [(float(x), float(y)) for x, y in zip(np.interp(ys, g1, X1[f]), ys)]
    right = pts_of(g3, X3[f], n=7)
    poly = left[::-1] + right
    if right[-1][1] < Y_BOT: poly.append((1279.0, Y_BOT))
    dv["frames"][f] = {"geom": poly, "attrs": {}}
annio.save([dv] + out, annio.OUT / "teamQ_c06_phat_build.xml")
print("->", annio.OUT / "teamQ_c06_phat_build.xml")
