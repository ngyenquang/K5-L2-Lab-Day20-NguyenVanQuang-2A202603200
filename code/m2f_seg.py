"""Mask2Former (Swin-L, Mapillary Vistas, 65 lớp) -> mặt nạ phân đoạn từng frame, có cache.

Dùng các lớp:
  23 Lane Marking - Crosswalk -> crosswalk (gom các sọc thành 1 polygon, guideline v0)
  24 Lane Marking - General   -> xác nhận vạch làn của YOLOP (loại mép đường / chân rào)
  50 Traffic Sign (Front)     -> thêm box traffic_sign mà YOLO (chỉ biết biển STOP) bỏ sót
  49 Traffic Sign (Back)      -> biển quay lưng: KHÔNG gán; dùng để bỏ box YOLO rơi vào mặt sau biển
Chạy CPU chậm (~10-30 s/frame) nên mặt nạ được lưu ở prelabel_cache/<clip>/<frame>.npz (không commit).
"""
from pathlib import Path

import cv2
import numpy as np

from road_seg import simplify

NAME = "facebook/mask2former-swin-large-mapillary-vistas-semantic"
CROSSWALK, LANE_MARK, SIGN_BACK, SIGN_FRONT = 23, 24, 49, 50


class M2F:
    def __init__(self, cache_dir, short_edge=720):
        self.cache = Path(cache_dir)
        self.short_edge = short_edge
        self.model = None

    def _load(self):
        import torch
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
        torch.set_num_threads(max(1, (torch.get_num_threads() or 4)))
        self.torch = torch
        self.proc = AutoImageProcessor.from_pretrained(NAME)
        self.model = Mask2FormerForUniversalSegmentation.from_pretrained(NAME).eval()

    def seg(self, clip, frame_path):
        cp = self.cache / clip / (Path(frame_path).stem + ".npz")
        if cp.exists():
            return np.load(cp)["seg"]
        if self.model is None:
            self._load()
        from PIL import Image
        im = Image.open(frame_path).convert("RGB")
        with self.torch.no_grad():
            inp = self.proc(images=im, return_tensors="pt", size={"shortest_edge": self.short_edge, "longest_edge": 1280})
            out = self.model(**inp)
        seg = self.proc.post_process_semantic_segmentation(out, target_sizes=[im.size[::-1]])[0].numpy().astype(np.uint8)
        cp.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cp, seg=seg)
        return seg


def components(mask, min_area):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    return [(lab == i).astype(np.uint8) for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= min_area]


def sign_boxes(seg, cut_y, min_size=12):
    """biển mặt trước -> list box (x1,y1,x2,y2); 2 biển trên cùng cột thường dính nhau nên tách theo
    khe hẹp theo chiều dọc"""
    m = (seg == SIGN_FRONT).astype(np.uint8)
    m[cut_y:] = 0
    boxes = []
    for comp in components(m, min_size * min_size // 2):
        ys, xs = np.nonzero(comp)
        x1, y1, x2, y2 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        # tách theo hàng "eo" hẹp (2 biển chồng nhau trên 1 cột): độ rộng < 35% độ rộng lớn nhất
        widths = comp[y1:y2, x1:x2].sum(1)
        cuts = [y1]
        if y2 - y1 > 1.6 * (x2 - x1):
            thin = np.where(widths < 0.35 * widths.max())[0]
            for t in thin:
                if t - (cuts[-1] - y1) >= min_size and (y2 - y1) - t >= min_size:
                    cuts.append(y1 + t)
                    break
        cuts.append(y2)
        for a, b in zip(cuts[:-1], cuts[1:]):
            sub = comp[a:b, x1:x2]
            yy, xx = np.nonzero(sub)
            if len(yy) == 0:
                continue
            bx = (x1 + xx.min(), a + yy.min(), x1 + xx.max() + 1, a + yy.max() + 1)
            if bx[2] - bx[0] >= min_size and bx[3] - bx[1] >= min_size:
                boxes.append(tuple(float(v) for v in bx))
    return boxes


def crosswalk_polygons(seg, cut_y, min_area=1500, eps=3.0):
    """sọc vạch qua đường -> gom (đóng hình thái học) thành vùng -> polygon bao ngoài"""
    m = (seg == CROSSWALK).astype(np.uint8)
    m[cut_y:] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (41, 15)))
    polys = []
    for comp in components(m, min_area):
        cs, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = cv2.convexHull(max(cs, key=cv2.contourArea))
        approx = simplify(c, eps, max_pts=16)
        if len(approx) >= 3:
            polys.append([(float(x), float(y)) for x, y in approx])
    return polys


def lane_support(seg, points, radius=6):
    """tỉ lệ điểm của polyline nằm gần vùng 'Lane Marking - General' (xác nhận là vạch sơn thật)"""
    m = cv2.dilate((seg == LANE_MARK).astype(np.uint8), np.ones((2 * radius + 1, 2 * radius + 1), np.uint8))
    p = sorted(points, key=lambda q: q[1])
    ys = np.arange(int(p[0][1]), int(p[-1][1]) + 1, 4)
    xs = np.interp(ys, [q[1] for q in p], [q[0] for q in p]).round().astype(int)
    h, w = m.shape
    ok = [m[y, x] for x, y in zip(xs, ys) if 0 <= x < w and 0 <= y < h]
    return float(np.mean(ok)) if ok else 0.0


def back_of_sign(seg, box, thr=0.4):
    """box rơi chủ yếu vào vùng 'Traffic Sign (Back)'"""
    x1, y1, x2, y2 = (int(v) for v in box)
    sub = seg[max(0, y1):y2, max(0, x1):x2]
    return sub.size > 0 and (sub == SIGN_BACK).mean() >= thr and (sub == SIGN_FRONT).mean() < 0.2
