"""Box đèn tín hiệu theo màu bóng đang sáng (dùng cho Round 1 c01, c02).

blobs: vùng điểm ảnh bão hoà + sáng theo dải màu đỏ/vàng/xanh (HSV).
track_unit: bám 1 cụm đèn (bóng đèn + bảng đếm ngược cùng màu) qua các frame: mỗi frame gộp các blob cùng màu nằm
  trong vùng dự đoán (box frame trước + vận tốc), box = bao các blob + lề `margin` px.
smooth_boxes: làm mượt box theo thời gian (đa thức bậc 2 mỗi toạ độ, bỏ frame lệch) -> không giật (QCV-23).
show: ảnh soát các blob (assist_out/), để chọn box khởi đầu.
"""
import cv2, numpy as np
from lanes_common import img
from annio import OUT

def blobs(clip, f, ymax=470, smin=110, vmin=150):
    hsv = cv2.cvtColor(img(clip, f), cv2.COLOR_BGR2HSV); h, s, v = [hsv[..., i].astype(int) for i in range(3)]
    out = []
    for col, m in (("red", (h <= 8) | (h >= 165)), ("yellow", (h >= 12) & (h <= 32)), ("green", (h >= 55) & (h <= 95))):
        mm = (m & (s >= smin) & (v >= vmin)).astype(np.uint8); mm[ymax:] = 0
        mm = cv2.dilate(mm, np.ones((3, 3), np.uint8))
        n, lab, st, cen = cv2.connectedComponentsWithStats(mm)
        for i in range(1, n):
            x, y, w, hh, a = st[i]
            if a >= 12: out.append((col, x, y, x + w, y + hh, a))
    return out

def show(clip, f, out, ymax=470):
    im = img(clip, f).copy()
    for col, x1, y1, x2, y2, a in blobs(clip, f, ymax):
        c = {"red": (0, 0, 255), "yellow": (0, 255, 255), "green": (0, 255, 0)}[col]
        cv2.rectangle(im, (x1 - 2, y1 - 2), (x2 + 2, y2 + 2), c, 1)
        cv2.putText(im, f"{x1},{y1} {x2-x1}x{y2-y1}", (x1, y1 - 4), 0, 0.35, (255, 255, 255), 1)
    OUT.mkdir(exist_ok=True); cv2.imwrite(str(OUT / out), im[:ymax])

def track_unit(clip, color, box0, frames, vmin=200, smin=100, grow=12, margin=2):
    """bám 1 cụm đèn: mỗi frame lấy các blob cùng màu trong vùng dự đoán, gộp thành 1 box."""
    out = {}; prev = np.array(box0, float); vel = np.zeros(4)
    for f in frames:
        pred = prev + vel
        bl = [b for b in blobs(clip, f, ymax=720, smin=smin, vmin=vmin) if b[0] == color]
        x1, y1, x2, y2 = pred; sel = []
        for b in bl:
            cx, cy = (b[1] + b[3]) / 2, (b[2] + b[4]) / 2
            if x1 - grow <= cx <= x2 + grow and y1 - grow <= cy <= y2 + grow: sel.append(b)
        if not sel: out[f] = None; continue
        u = [min(b[1] for b in sel), min(b[2] for b in sel), max(b[3] for b in sel), max(b[4] for b in sel)]
        box = np.array([u[0] - margin, u[1] - margin, u[2] + margin, u[3] + margin], float)
        box[[0, 2]] = box[[0, 2]].clip(0, 1279); box[[1, 3]] = box[[1, 3]].clip(0, 719)
        vel = 0.5 * vel + 0.5 * (box - prev) if f != frames[0] else vel
        out[f] = tuple(box); prev = box
    return out

def smooth_boxes(bx, deg=2, tol=3.0):
    """làm mượt box theo thời gian: mỗi toạ độ fit đa thức bậc 2 (bỏ điểm lệch > tol px)"""
    fs = np.array(sorted(f for f, b in bx.items() if b is not None)); B = np.array([bx[f] for f in fs], float)
    out = np.zeros_like(B); d = min(deg, len(fs) - 1)
    for j in range(4):
        keep = np.ones(len(fs), bool)
        for _ in range(3):
            c = np.polyfit(fs[keep], B[keep, j], d); r = np.abs(np.polyval(c, fs) - B[:, j])
            nk = r <= max(tol, 2.5 * np.median(r[keep]))
            if nk.sum() < d + 2 or (nk == keep).all(): break
            keep = nk
        out[:, j] = np.polyval(c, fs)
    return {int(f): tuple(float(v) for v in out[i]) for i, f in enumerate(fs)}
