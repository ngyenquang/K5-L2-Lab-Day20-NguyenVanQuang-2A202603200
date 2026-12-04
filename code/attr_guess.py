"""Đoán thuộc tính từ màu ảnh (model không cho thuộc tính).

traffic_light.color : đếm điểm ảnh sáng + bão hoà trong box theo dải màu đỏ / vàng / xanh.
                      Không đủ điểm sáng -> 'off'. Theo dõi theo thời gian: chỉ đổi màu khi màu mới giữ
                      >= MIN_RUN frame liên tiếp (guideline v0 quy tắc 5: đổi đúng khi đèn đổi thật; đèn LED
                      hay đồng hồ đếm ngược tối 1-2 frame do camera thì giữ màu cũ).
traffic_sign.group  : QCV 41: cấm = tròn viền đỏ; cảnh báo = tam giác vàng viền đỏ; hiệu lệnh = tròn nền xanh;
                      chỉ dẫn = vuông/chữ nhật nền xanh. Tròn hay vuông: góc box của biển tròn không có màu biển.
"""
from collections import Counter

import cv2
import numpy as np

MIN_RUN = 3


def _crop(img, box, pad=0):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = box
    return img[max(0, int(y1) - pad):min(h, int(y2) + pad), max(0, int(x1) - pad):min(w, int(x2) + pad)]


def light_color(img, box):
    """điểm 'sáng' = bão hoà màu cao VÀ sáng >= 55% điểm sáng nhất trong box (ngưỡng tương đối: camera
    tự chỉnh phơi sáng làm bóng LED lúc sáng lúc tối giữa các frame)"""
    c = _crop(img, box)
    if c.size == 0:
        return "off"
    hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1], hsv[..., 2]
    lit = (s >= 110) & (v >= max(100, 0.55 * int(v.max())))
    counts = {
        "red": int(np.sum(lit & ((h <= 8) | (h >= 165)))),
        "yellow": int(np.sum(lit & (h >= 12) & (h <= 32))),
        "green": int(np.sum(lit & (h >= 45) & (h <= 95))),
    }
    best = max(counts, key=counts.get)
    return best if counts[best] >= max(4, 0.01 * c.shape[0] * c.shape[1]) else "off"


# đèn thật hầu như không tắt giữa chừng; bóng LED / đồng hồ đếm ngược tối vài frame do camera hay lúc
# đổi số -> cần tối liên tục >= 6 frame (1,2 s) mới coi là 'off'; đổi giữa các màu cần >= MIN_RUN frame
MIN_RUN_FOR = {"off": 6}


def stable_sequence(values):
    """chuỗi giá trị theo frame -> chuỗi đã khử nhấp nháy: giữ giá trị cũ cho tới khi giá trị mới
    xuất hiện đủ số frame liên tiếp (MIN_RUN, riêng 'off' là 6). Giá trị đầu = giá trị phổ biến nhất
    trong các frame đầu (không tính 'off' nếu có màu khác)."""
    if not values:
        return []
    head = values[:MIN_RUN_FOR.get("off", MIN_RUN)]
    colored = [v for v in head if v != "off"]
    cur = Counter(colored or head).most_common(1)[0][0]
    out = []
    i = 0
    while i < len(values):
        v = values[i]
        if v != cur:
            run = 1
            while i + run < len(values) and values[i + run] == v:
                run += 1
            if run >= MIN_RUN_FOR.get(v, MIN_RUN):
                cur = v
        out.append(cur)
        i += 1
    return out


def sign_group(img, box):
    c = _crop(img, box)
    if c.size == 0 or min(c.shape[:2]) < 8:
        return None
    hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1], hsv[..., 2]
    col = (s >= 80) & (v >= 60)
    red = col & ((h <= 8) | (h >= 165))
    yellow = col & (h >= 15) & (h <= 35)
    blue = col & (h >= 95) & (h <= 130)
    n = c.shape[0] * c.shape[1]
    fr, fy, fb = red.sum() / n, yellow.sum() / n, blue.sum() / n
    if fy >= 0.2 and fr >= 0.03:
        return "warning"
    if fr >= 0.08:
        return "prohibition"
    if fb >= 0.3:
        k = max(2, min(c.shape[:2]) // 5)
        corners = np.concatenate([blue[:k, :k].ravel(), blue[:k, -k:].ravel(), blue[-k:, :k].ravel(), blue[-k:, -k:].ravel()])
        return "indication" if corners.mean() >= 0.5 else "mandatory"
    return None


def majority(values, default):
    vals = [v for v in values if v]
    return Counter(vals).most_common(1)[0][0] if vals else default
