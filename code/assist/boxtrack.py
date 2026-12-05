"""Bám box theo template (đa tỉ lệ) từ frame có box tin cậy sang các frame kế tiếp; và tạo ảnh soi box."""
import cv2, numpy as np
from lanes_common import img
from annio import OUT

def follow(clip, f0, box, frames, scales=np.linspace(0.92, 1.25, 12), pad=1.5):
    """box ở f0 -> {f: box} cho các frame trong 'frames' (theo thứ tự), template cập nhật mỗi bước."""
    out = {}; cur = np.array(box, float); fprev = f0
    for f in frames:
        a = img(clip, fprev); b = img(clip, f)
        x1, y1, x2, y2 = cur.astype(int); tpl = a[y1:y2, x1:x2]
        w, h = x2 - x1, y2 - y1; cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        best = (-1, None)
        for s in scales:
            tw, th = max(4, int(w * s)), max(4, int(h * s))
            t = cv2.resize(tpl, (tw, th))
            sx1, sy1 = int(max(0, cx - pad * w - tw)), int(max(0, cy - pad * h - th))
            sx2, sy2 = int(min(b.shape[1], cx + pad * w + tw)), int(min(b.shape[0], cy + pad * h + th))
            reg = b[sy1:sy2, sx1:sx2]
            if reg.shape[0] < th or reg.shape[1] < tw: continue
            r = cv2.matchTemplate(reg, t, cv2.TM_CCOEFF_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(r)
            if mv > best[0]: best = (mv, (sx1 + ml[0], sy1 + ml[1], sx1 + ml[0] + tw, sy1 + ml[1] + th))
        out[f] = (best[1], best[0]); cur = np.array(best[1], float); fprev = f
    return out

def sheet(clip, boxes, out, zoom=4, ctx=1.0):
    """boxes: {f: (x1,y1,x2,y2)} -> ảnh ghép crop quanh box (vẽ box mảnh)"""
    tiles = []
    for f in sorted(boxes):
        x1, y1, x2, y2 = boxes[f]; w, h = x2 - x1, y2 - y1
        m = int(max(w, h) * ctx) + 6
        im = img(clip, f); H, W = im.shape[:2]
        a, b, c, d = int(max(0, x1 - m)), int(max(0, y1 - m)), int(min(W, x2 + m)), int(min(H, y2 + m))
        crop = cv2.resize(im[b:d, a:c], None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
        cv2.rectangle(crop, (int((x1 - a) * zoom), int((y1 - b) * zoom)), (int((x2 - a) * zoom), int((y2 - b) * zoom)), (0, 255, 0), 1)
        cv2.putText(crop, f"f{f} {w:.0f}x{h:.0f}", (2, 14), 0, 0.45, (0, 255, 255), 1)
        tiles.append(cv2.resize(crop, (200, 200)))
    while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
    OUT.mkdir(exist_ok=True); cv2.imwrite(str(OUT / out), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]))

def tight_color(clip, f, box, colors=("red", "yellow"), grow=0.6, smin=90, vmin=70):
    """box ôm sát vùng màu (biển/đèn) quanh box thô: thành phần liên thông lớn nhất gần tâm."""
    im = img(clip, f); H, W = im.shape[:2]
    x1, y1, x2, y2 = box; w, h = x2 - x1, y2 - y1
    a, b = int(max(0, x1 - grow * w)), int(max(0, y1 - grow * h)); c, d = int(min(W, x2 + grow * w)), int(min(H, y2 + grow * h))
    hsv = cv2.cvtColor(im[b:d, a:c], cv2.COLOR_BGR2HSV); hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = np.zeros(hh.shape, bool)
    if "red" in colors: m |= ((hh <= 10) | (hh >= 165)) & (ss >= smin) & (vv >= vmin)
    if "yellow" in colors: m |= (hh >= 15) & (hh <= 35) & (ss >= smin) & (vv >= 90)
    if "blue" in colors: m |= (hh >= 95) & (hh <= 130) & (ss >= smin) & (vv >= 50)
    if "green" in colors: m |= (hh >= 45) & (hh <= 95) & (ss >= smin) & (vv >= 90)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    if n <= 1: return None
    cx, cy = (x1 + x2) / 2 - a, (y1 + y2) / 2 - b
    best = max(range(1, n), key=lambda i: st[i, 4] - 0.5 * ((cen[i][0] - cx) ** 2 + (cen[i][1] - cy) ** 2) ** 0.5)
    X, Y, ww, hh2, area = st[best]
    return (a + X, b + Y, a + X + ww, b + Y + hh2)
