"""Round 2 c01, c02 (Phát, overlap): sửa bản Round 1 (cvat_export/v0/teamQ_c0X_phat.xml) theo guideline_v1.

python code/assist/build_v1.py  -> assist_out/teamQ_c01_phat_v1_build.xml, teamQ_c02_phat_v1_build.xml

Track bị ảnh hưởng (các track khác giữ nguyên hình và thuộc tính của v0):
- drivable (CR-03): v0 phủ cả phần đường dưới xe (cách hiểu EC-02 cũ). v1: chỉ mặt đường nhìn thấy trực tiếp,
  biên trên cắt theo chân bánh xe gần nhất, lấp khe hẹp < 41 px giữa các xe (không vẽ mảnh đường vụn lọt qua
  khe), vẫn 1 polygon liên thông (drivable.visible_profiles).
- traffic_sign (soát lại khi làm Round 2): box v0 làm mượt bằng đa thức bậc 2 theo thời gian bị lệch khỏi biển khi
  biển tăng tốc trên ảnh (c01 biển 4,75 m lệch ở f0, f4-5, f12-14, f18-19; c02 bảng chỉ dẫn lệch ở f0, f10-17).
  v1: mỗi frame lấy vùng màu của biển (vành đỏ / nền xanh) quanh vị trí dự đoán, rồi trung bình 1-2-1 theo thời gian.
Không đổi: đèn (CR-01, CR-02: bảng đếm ngược chung vỏ hộp với đèn, 1 box/cụm, không có box lồng nhau, không có
đèn quay lưng), lane, crosswalk (1 polygon bao cụm vạch); không có biển phụ (`supplementary`) trong 2 clip.
"""
import numpy as np

import annio
import boxtrack
import drivable

V0 = annio.ROOT / "cvat_export" / "v0"


def sign_track(clip, box0, color, frames, grow, smin, vmin):
    """box biển theo màu từng frame (dự đoán = box trước + vận tốc), rồi trung bình 1-2-1 (đầu, cuối giữ nguyên)."""
    raw = {}; prev = None; vel = np.zeros(4)
    for f in frames:
        pred = np.array(box0, float) if prev is None else prev + vel
        t = np.array(boxtrack.tight_color(clip, f, tuple(pred), colors=(color,), grow=grow, smin=smin, vmin=vmin), float)
        if prev is not None: vel = t - prev
        prev = t; raw[f] = t
    out = {}
    for f in frames:
        nb = [raw[g] * (2 if g == f else 1) for g in (f - 1, f, f + 1) if g in raw]
        out[f] = sum(nb) / 4 if len(nb) == 3 else raw[f]
        out[f] = (float(min(max(out[f][0], 0), 1279)), float(min(max(out[f][1], 0), 719)),
                  float(min(max(out[f][2], 0), 1279)), float(min(max(out[f][3], 0), 719)))
    return out


def build(clip, sign_cfg):
    T = annio.load_tracks(V0 / f"teamQ_{clip}_phat.xml"); out = []
    PR = drivable.visible_profiles(clip)
    for t in sorted(T, key=lambda t: t["id"]):
        fr = {f: {"geom": s["geom"], "attrs": s["attrs"], "occluded": s["occluded"]} for f, s in t["frames"].items()}
        if t["label"] == "drivable":
            fr = {f: {"geom": drivable.polygon_from_profile(PR[f], med=9), "attrs": {}} for f in range(20)}
        elif t["label"] == "traffic_sign":
            fs = sorted(t["frames"]); B = sign_track(clip, sign_cfg["box0"], frames=fs, **sign_cfg["kw"])
            fr = {f: {"geom": B[f], "attrs": t["frames"][f]["attrs"]} for f in fs}
        out.append({"label": t["label"], "type": t["type"], "frames": fr})
    path = annio.OUT / f"teamQ_{clip}_phat_v1_build.xml"
    annio.save(out, path); print("->", path)


if __name__ == "__main__":
    # c01: biển hạn chế chiều cao 4,75 m (vành đỏ), f0-f19; box khởi đầu = box v0 ở f0
    build("c01", {"box0": (731, 225, 753, 250), "kw": dict(color="red", grow=0.5, smin=70, vmin=60)})
    # c02: bảng chỉ dẫn nền xanh trên cột sơn đỏ-trắng, f0-f17; box f0 đo tay (Round 1)
    build("c02", {"box0": (848, 360, 879, 381), "kw": dict(color="blue", grow=0.4, smin=70, vmin=50)})
