"""Tự kiểm 1 file CVAT for video 1.1 trước khi nộp (Task 3): python code/assist/selfqc.py FILE.xml [...]

- QCV-22 flicker: thuộc tính đổi A -> B -> A ở 3 frame liền nhau.
- QCV-23 giật: sai phân bậc 2 |p(f+1) - 2 p(f) + p(f-1)| > 10 px (chuyển động đều thì ~0, giật thì lớn).
    box: 4 toạ độ; polygon: tâm diện tích; polyline: vị trí vạch trên dải hàng (hoặc cột, vạch thoải) chung của 3 frame.
  Cờ này cần soát bằng mắt: vật lại gần camera (tăng tốc trên ảnh), ra khỏi khung hay bị cắt ở đáy ảnh
  cũng làm sai phân bậc 2 lớn mà không phải lỗi.
- Quy tắc 3: box nhỏ hơn 12x12 px.
"""
import sys

import cv2
import numpy as np

import annio


def _centroid(p):
    m = cv2.moments(np.array(p, np.float32))
    return np.array([m["m10"] / m["m00"], m["m01"] / m["m00"]])


def _polyline_acc(P):
    """P: 3 polyline liên tiếp -> sai phân bậc 2 lớn nhất của vị trí vạch trên dải chung (None nếu dải quá ngắn)."""
    steep = np.ptp(P[1][:, 1]) >= np.ptp(P[1][:, 0]) * 0.6
    a, b = (1, 0) if steep else (0, 1)
    lo = max(p[:, a].min() for p in P); hi = min(p[:, a].max() for p in P)
    if hi - lo < 10: return None
    ts = np.linspace(lo, hi, 15)
    X = [np.interp(ts, *zip(*sorted(zip(p[:, a], p[:, b])))) for p in P]
    return np.abs(X[2] - 2 * X[1] + X[0]).max()


def check(path):
    T = annio.load_tracks(path); issues = []
    for t in T:
        fs = sorted(t["frames"]); F = t["frames"]
        for k in F[fs[0]]["attrs"]:
            seq = [F[f]["attrs"].get(k) for f in fs]
            for i in range(1, len(seq) - 1):
                if seq[i] != seq[i - 1] and seq[i + 1] == seq[i - 1]:
                    issues.append(f"#{t['id']} {k} flicker f{fs[i]}")
        for f in fs:
            if f - 1 not in F or f + 1 not in F: continue
            if t["type"] == "box":
                G = [np.array(F[g]["geom"]) for g in (f - 1, f, f + 1)]; acc = np.abs(G[2] - 2 * G[1] + G[0]).max()
            elif t["type"] == "polygon":
                G = [_centroid(F[g]["geom"]) for g in (f - 1, f, f + 1)]; acc = np.abs(G[2] - 2 * G[1] + G[0]).max()
            else:
                acc = _polyline_acc([np.array(F[g]["geom"], float) for g in (f - 1, f, f + 1)])
            if acc is not None and acc > 10:
                issues.append(f"#{t['id']} {t['label']} giật f{f} ({acc:.0f}px)")
        if t["type"] == "box":
            small = [f for f in fs if min(F[f]["geom"][2] - F[f]["geom"][0], F[f]["geom"][3] - F[f]["geom"][1]) < 12]
            if small: issues.append(f"#{t['id']} box < 12 px ở f{small}")
    labs = {}
    for t in T: labs[t["label"]] = labs.get(t["label"], 0) + 1
    return labs, issues


if __name__ == "__main__":
    for p in sys.argv[1:]:
        labs, issues = check(p)
        print(p, labs, "->", issues if issues else "OK")
