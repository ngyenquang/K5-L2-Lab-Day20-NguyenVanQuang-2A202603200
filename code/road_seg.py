"""YOLOP (ONNX, BDD100K) -> drivable polygon + lane polyline cho từng frame.

YOLOP cho 2 mặt nạ: vùng xe chạy được (drivable) và vạch làn (lane line). Ở đây đổi mặt nạ thành
hình CVAT theo guideline v0:
  drivable : 1 polygon bao vùng mặt đường liền khối lớn nhất (bỏ mảnh vụn), cắt ở vùng không gán đáy hình.
  lane     : mỗi vạch sơn 1 polyline theo tâm vạch. Mặt nạ vạch được quét theo hàng từ dưới lên, các đoạn
             vạch ở hàng kề nhau được nối thành chuỗi (đoạn đứt của vạch đứt được nối nếu thẳng hàng).
             YOLOP (học trên BDD) coi cả MÉP ĐƯỜNG là vạch -> loại chuỗi không sáng hơn mặt đường hai bên
             (vạch sơn trắng/vàng luôn sáng hơn mặt đường; mép đường, vỉa hè thì không).
Thuộc tính lane đoán từ ảnh: color = yellow nếu đa số điểm có màu vàng (HSV), style = dashed nếu mặt nạ
phủ < 75% chiều dài vạch.
"""
import cv2
import numpy as np

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def yolop_masks(sess, img):
    """ảnh BGR -> (drivable, lane) mặt nạ uint8 cùng kích thước ảnh"""
    h, w = img.shape[:2]
    r = 640 / max(h, w)
    nh, nw = round(h * r), round(w * r)
    top, left = (640 - nh) // 2, (640 - nw) // 2
    canvas = np.full((640, 640, 3), 114, np.uint8)
    canvas[top:top + nh, left:left + nw] = cv2.resize(img, (nw, nh))
    x = (cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).astype(np.float32) / 255 - MEAN) / STD
    _, da, ll = sess.run(None, {"images": x.transpose(2, 0, 1)[None]})
    masks = []
    for m in (da, ll):
        m = m[0].argmax(0)[top:top + nh, left:left + nw].astype(np.uint8)
        masks.append(cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST))
    return masks


# ---------------- drivable ----------------
MAX_POLY_PTS = 40  # polygon quá nhiều đỉnh thì người gán sửa rất mệt


def simplify(contour, eps, closed=True, max_pts=MAX_POLY_PTS):
    """approxPolyDP, tăng dần độ đơn giản hoá tới khi còn <= max_pts đỉnh"""
    approx = cv2.approxPolyDP(contour, eps, closed)
    while len(approx) > max_pts:
        eps *= 1.5
        approx = cv2.approxPolyDP(contour, eps, closed)
    return approx[:, 0, :]


def drivable_polygons(da, cut_y, min_frac=0.01, eps=2.5):
    """mặt nạ drivable -> list polygon [(x,y),...]: thành phần lớn nhất + thành phần >= 30% của nó"""
    m = da.copy()
    m[cut_y:] = 0
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return []
    areas = stats[1:, cv2.CC_STAT_AREA]
    big = areas.max()
    polys = []
    for i in np.argsort(-areas):
        if areas[i] < max(min_frac * m.size, 0.3 * big):
            break
        comp = (lab == i + 1).astype(np.uint8)
        cs, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea)
        approx = simplify(c, eps)
        if len(approx) >= 3:
            polys.append([(float(x), float(y)) for x, y in approx])
    return polys


# ---------------- lane ----------------
STEP = 6            # quét mỗi 6 hàng
MAX_GAP_ROWS = 6    # cho phép mất mặt nạ tối đa 6 bước (36 px) trong 1 chuỗi
MAX_RUN_W = 60      # đoạn rộng hơn 60 px không phải vạch


def _runs(row):
    """các đoạn liên tục có mặt nạ trong 1 hàng -> list (x_center, width)"""
    d = np.diff(np.concatenate(([0], row, [0])).astype(np.int8))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    return [((s + e - 1) / 2, e - s) for s, e in zip(starts, ends) if 2 <= e - s <= MAX_RUN_W]


def _predict(ch, y):
    pts = ch["pts"][-4:]
    if len(pts) >= 2:
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        slope = (x1 - x0) / (y1 - y0) if y1 != y0 else 0.0
        return x1 + slope * (y - y1)
    return pts[-1][0]


def lane_chains(ll, cut_y, horizon_y=0):
    """mặt nạ lane -> list chuỗi điểm (x, y) từ dưới lên"""
    h = ll.shape[0]
    chains, done = [], []
    for y in range(min(cut_y, h) - 1, horizon_y, -STEP):
        runs = _runs(ll[y] > 0)
        alive = [c for c in chains if (c["pts"][-1][1] - y) <= MAX_GAP_ROWS * STEP]
        done += [c for c in chains if c not in alive]
        chains = alive
        pairs = []
        for ci, c in enumerate(chains):
            xp = _predict(c, y)
            tol = 10 + 0.5 * (c["pts"][-1][1] - y) / STEP * 4
            for ri, (x, _) in enumerate(runs):
                if abs(x - xp) <= tol:
                    pairs.append((abs(x - xp), ci, ri))
        used_c, used_r = set(), set()
        for _, ci, ri in sorted(pairs):
            if ci in used_c or ri in used_r:
                continue
            chains[ci]["pts"].append((runs[ri][0], y))
            used_c.add(ci)
            used_r.add(ri)
        for ri, (x, _) in enumerate(runs):
            if ri not in used_r:
                chains.append({"pts": [(x, y)]})
    done += chains
    return [c["pts"] for c in done if len(c["pts"]) >= 5 and c["pts"][0][1] - c["pts"][-1][1] >= 36]


def _merge_dashed(chains, max_gap=200, tol=25):
    """nối các đoạn của cùng 1 vạch đứt: chuỗi trên nằm đúng phần kéo dài của chuỗi dưới"""
    chains = sorted(chains, key=lambda p: -p[0][1])  # từ dưới lên
    merged = True
    while merged:
        merged = False
        for i, a in enumerate(chains):
            (xa0, ya0), (xa1, ya1) = a[0], a[-1]
            slope = (xa1 - xa0) / (ya1 - ya0) if ya1 != ya0 else 0
            for j, b in enumerate(chains):
                if j == i:
                    continue
                xb, yb = b[0]
                gap = ya1 - yb
                if 0 < gap <= max_gap and abs(xa1 + slope * (yb - ya1) - xb) <= tol:
                    chains[i] = a + b
                    del chains[j]
                    merged = True
                    break
            if merged:
                break
    return chains


STRIPE_MIN = 12      # sơn phải sáng hơn mặt đường CẢ HAI bên ít nhất 12 (thang V 0-255)
MIN_COVERAGE = 0.15  # ít nhất 15% chiều dài có sơn (vạch đứt ở xa ~15-50%)
SOLID_COVERAGE = 0.7


def paint_profile(pts, img, hsv):
    """Quét dọc chuỗi theo ẢNH (không theo mặt nạ): mỗi hàng, sơn = điểm sáng nhất quanh tâm vạch,
    so với mặt đường ngay bên trái VÀ bên phải. Vạch sơn sáng hơn cả 2 bên; chân rào / mép vỉa hè chỉ
    sáng hơn 1 bên nên bị loại.
    -> (coverage, contrast trung vị ở các hàng có sơn, tỉ lệ điểm sơn màu vàng)"""
    v = hsv[..., 2].astype(np.int16)
    h, w = v.shape
    p = sorted(pts, key=lambda q: q[1])
    ys_all = np.arange(int(p[0][1]), int(p[-1][1]) + 1, 2)
    xs_all = np.interp(ys_all, [q[1] for q in p], [q[0] for q in p])
    bright, cons, yellow = 0, [], 0
    for x, y in zip(xs_all, ys_all):
        xi = int(round(x))
        half = 3 + int(max(0, y - 250) * 0.025)          # vạch gần camera to hơn
        lo, hi = max(0, xi - half), min(w, xi + half + 1)
        if hi - lo < 2:
            continue
        seg = v[y, lo:hi]
        k = lo + int(np.argmax(seg))
        gap = half + 4
        # 2 vùng mỗi bên (sát và xa hơn): vạch sơn là dải HẸP nên tối lại ở cả 4 vùng;
        # vỉa hè / chân rào sáng kéo dài nên vùng xa phía đó vẫn sáng -> bị loại
        sides = [v[y, max(0, a):max(0, b)] for a, b in ((k - gap - 6, k - gap), (k - gap - 20, k - gap - 8))] + \
                [v[y, min(w, a):min(w, b)] for a, b in ((k + gap, k + gap + 6), (k + gap + 8, k + gap + 20))]
        if any(len(s) == 0 for s in sides):
            continue
        c = int(seg.max()) - max(int(np.median(s)) for s in sides)
        if c >= STRIPE_MIN:
            bright += 1
            cons.append(c)
            hh, ss = hsv[y, k, 0], hsv[y, k, 1]
            yellow += 12 <= hh <= 38 and ss >= 70
    n = len(ys_all)
    return (bright / n if n else 0.0, float(np.median(cons)) if cons else 0.0,
            yellow / bright if bright else 0.0)


def lane_polylines(ll, img, cut_y, keep_rejected=False):
    """-> list {points, color, style, coverage, contrast, ok} cho các vạch sơn (đã loại mép đường)"""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    out = []
    for pts in _merge_dashed(lane_chains(ll, cut_y)):
        coverage, contrast, yellow = paint_profile(pts, img, hsv)
        ok = coverage >= MIN_COVERAGE
        if not ok and not keep_rejected:
            continue
        arr = np.array(pts, np.float32).reshape(-1, 1, 2)
        simp = cv2.approxPolyDP(arr, 2.0, False)[:, 0, :]
        out.append({"points": [(float(x), float(y)) for x, y in simp],
                    "color": "yellow" if yellow >= 0.4 else "white",
                    "style": "solid" if coverage >= SOLID_COVERAGE else "dashed",
                    "coverage": coverage, "contrast": contrast, "ok": ok})
    return out


# ---------------- nối qua các frame ----------------
def polyline_dist(a, b):
    """khoảng cách ngang trung bình giữa 2 polyline trên đoạn y chung (px); inf nếu chồng < 30 px"""
    def xs(p, ys):
        p = sorted(p, key=lambda q: q[1])
        return np.interp(ys, [q[1] for q in p], [q[0] for q in p])
    lo = max(min(q[1] for q in a), min(q[1] for q in b))
    hi = min(max(q[1] for q in a), max(q[1] for q in b))
    if hi - lo < 30:
        return float("inf")
    ys = np.arange(lo, hi, 8)
    return float(np.mean(np.abs(xs(a, ys) - xs(b, ys))))


def polygon_iou(a, b, shape):
    ma, mb = np.zeros(shape, np.uint8), np.zeros(shape, np.uint8)
    cv2.fillPoly(ma, [np.array(a, np.int32)], 1)
    cv2.fillPoly(mb, [np.array(b, np.int32)], 1)
    inter = np.logical_and(ma, mb).sum()
    union = np.logical_or(ma, mb).sum()
    return inter / union if union else 0.0


def merge_lane_tracks(tracks, get_pts, max_gap=6, base_px=30, per_frame_px=10):
    """gộp 2 track vạch nối tiếp nhau theo thời gian (A kết thúc trước khi B bắt đầu, cách <= max_gap
    frame) khi vị trí cuối của A gần vị trí đầu của B: vạch bị xe che / mờ vài frame rồi hiện lại vẫn là
    1 vạch (guideline v0 quy tắc 1-2: giữ ID khi chắc là cùng vật)"""
    tracks = sorted(tracks, key=lambda t: min(t["frames"]))
    merged = True
    while merged:
        merged = False
        best = None
        for i, a in enumerate(tracks):
            for j, b in enumerate(tracks):
                if i == j:
                    continue
                common = set(a["frames"]) & set(b["frames"])
                if common:
                    # chồng thời gian: chỉ gộp nếu ở MỌI frame chung là cùng 1 vạch (trùng chỗ, lệch <= 15 px)
                    ds = [polyline_dist(get_pts(a["frames"][f]), get_pts(b["frames"][f])) for f in common]
                    if j > i and max(ds) <= 15:
                        d = max(ds)
                    else:
                        continue
                else:
                    ea, sb = max(a["frames"]), min(b["frames"])
                    gap = sb - ea
                    if not 0 < gap <= max_gap:
                        continue
                    d = polyline_dist(get_pts(a["frames"][ea]), get_pts(b["frames"][sb]))
                    if d > base_px + per_frame_px * (gap - 1):
                        continue
                if best is None or d < best[0]:
                    best = (d, i, j)
        if best:
            _, i, j = best
            a, b = tracks[i], tracks[j]
            for f, item in b["frames"].items():
                if f not in a["frames"] or len(get_pts(item)) > len(get_pts(a["frames"][f])):
                    a["frames"][f] = item  # frame chung: giữ polyline dài hơn
            del tracks[j]
            merged = True
    return tracks


def link(items_per_frame, score, ok, max_gap=2):
    """nối đối tượng qua frame. score(a, b): nhỏ = giống; ok(score, gap) -> có nối không.
    -> list track {frames: {f: item}}"""
    tracks, active = [], []
    for f, items in enumerate(items_per_frame):
        pairs = []
        for ti, t in enumerate(active):
            lf = max(t["frames"])
            for ii, it in enumerate(items):
                s = score(t["frames"][lf], it)
                if ok(s, f - lf):
                    pairs.append((s, ti, ii))
        used_t, used_i = set(), set()
        for _, ti, ii in sorted(pairs, key=lambda p: p[0]):
            if ti in used_t or ii in used_i:
                continue
            active[ti]["frames"][f] = items[ii]
            used_t.add(ti)
            used_i.add(ii)
        for ii, it in enumerate(items):
            if ii not in used_i:
                t = {"frames": {f: it}}
                tracks.append(t)
                active.append(t)
        active = [t for t in active if f - max(t["frames"]) <= max_gap]
    return tracks
