"""Bám vạch sơn trên ảnh từ một đường thô (pre-label hoặc đo tay), cho polyline `lane`.

Cách làm cho mỗi frame:
1. Mask vạch sơn = top-hat (pixel sáng hơn hẳn nền xung quanh): ngang (41x1) cho vạch dốc, dọc (1x17) cho vạch
   gần nằm ngang. Vạch thoải được xử lý trên ảnh chuyển vị: dò theo cột, y = f(x) thay vì x = f(y).
2. Mỗi hàng (cột): trong cửa sổ ±S quanh đường thô, lấy đoạn mask gần đường thô nhất -> tâm vạch ở hàng đó.
3. Khớp đa thức bậc 2 (hoặc 1 nếu ít điểm), bỏ điểm lệch; lượt 2 dò lại quanh đường vừa khớp với cửa sổ hẹp.
Theo thời gian: temporal_poly làm mượt vị trí vạch tại mỗi hàng bằng đa thức theo chỉ số frame (QCV-23: không giật).
"""
import cv2
import numpy as np
from annio import frame_path


def img(clip, f):
    return cv2.imread(str(frame_path(clip, f)))


def _interp(pts, t):
    """pts: [(v, t)] -> v tại t (nội/ngoại suy tuyến tính)."""
    pts = sorted(pts, key=lambda p: p[1])
    ts = np.array([p[1] for p in pts], float); vs = np.array([p[0] for p in pts], float)
    if len(pts) == 1: return vs[0]
    i = 0 if t <= ts[0] else (len(ts) - 2 if t >= ts[-1] else max(0, np.searchsorted(ts, t) - 1))
    if ts[i + 1] == ts[i]: return vs[i]
    return vs[i] + (vs[i + 1] - vs[i]) * (t - ts[i]) / (ts[i + 1] - ts[i])


def fit(hits, deg=2, tol=3.0, min_span=60):
    """hits [(v, t, ...)] -> (hệ số v = a t^2 + b t + c, số điểm giữ, các điểm giữ). Bỏ dần điểm lệch > tol px."""
    if len(hits) < 4: return None
    h = np.array(hits, float); ts, vs = h[:, 1], h[:, 0]
    keep = np.ones(len(h), bool)
    for _ in range(6):
        d = deg if keep.sum() >= 8 and (ts[keep].max() - ts[keep].min()) > min_span else 1
        coef = np.polyfit(ts[keep], vs[keep], d)
        res = np.abs(np.polyval(coef, ts) - vs)
        nk = res <= max(tol, 2.5 * np.median(res[keep]))
        if nk.sum() < 4 or (nk == keep).all(): break
        keep = nk
    if len(coef) == 2: coef = np.array([0.0, *coef])
    return coef, int(keep.sum()), h[keep]


def pts_of(grid, v, shallow=False, n=7, W=1279.0, H=719.0, lo=None, hi=None):
    """n điểm polyline (x, y) từ lưới t -> v; lo/hi giới hạn đoạn t; bỏ phần ra ngoài ảnh."""
    ts = np.linspace(grid[0] if lo is None else lo, grid[-1] if hi is None else hi, n)
    vs = np.interp(ts, grid, v)
    pts = [(float(t), float(a)) if shallow else (float(a), float(t)) for a, t in zip(vs, ts)]
    return [(min(max(x, 0.0), W), min(max(y, 0.0), H)) for x, y in pts if -1 <= x <= W + 1 and -1 <= y <= H + 1]


_MASKS = {}


def masks(clip, f, thr=25):
    k = (clip, f, thr)
    if k not in _MASKS:
        g = cv2.cvtColor(img(clip, f), cv2.COLOR_BGR2GRAY)
        mh = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (41, 1))) > thr
        mv = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 17))) > thr
        _MASKS[k] = (mh, mv)
    return _MASKS[k]


def hits_mask(m, rough, t0, t1, S, step=2, minlen=2, maxlen=60):
    """m: mask (đã chuyển vị nếu vạch thoải, hàng = t). Mỗi hàng: tâm đoạn mask gần đường thô nhất."""
    H, W = m.shape; hits = []
    for t in range(int(t0), int(t1) + 1, step):
        if not (0 <= t < H): continue
        v0 = _interp(rough, t); a, b = int(max(0, v0 - S)), int(min(W, v0 + S + 1))
        row = m[t, a:b].astype(np.int8)
        if row.sum() == 0: continue
        d = np.diff(np.concatenate([[0], row, [0]]))
        st, en = np.where(d == 1)[0], np.where(d == -1)[0]
        best = None
        for s, e in zip(st, en):
            if not (minlen <= e - s <= maxlen): continue
            c = a + (s + e - 1) / 2.0
            if best is None or abs(c - v0) < abs(best[0] - v0): best = (c, t, e - s)
        if best: hits.append(best)
    return hits


def track_mask(clip, rough, t0, t1, shallow=False, S1=18, S2=7, smooth=True, name="", frames=None, thr=25,
               maxlen=60, deg=2, verbose=True):
    """rough: {f: [(x,y)..]} hoặc 1 đường dùng chung. t0..t1: dải y (vạch dốc) hoặc dải x (vạch thoải).
    Trả (lưới t, {f: v(t)}, thống kê {f: (số điểm, sai số TB, dải t có điểm)})."""
    grid = np.arange(t0, t1 + 1, 4.0); V = {}; stat = {}
    for f in (frames if frames is not None else range(20)):
        r = rough.get(f) if isinstance(rough, dict) else rough
        if r is None: continue
        mh, mv = masks(clip, f, thr)
        m = np.ascontiguousarray(mv.T) if shallow else mh
        r2 = [(y, x) for x, y in r] if shallow else r
        h = hits_mask(m, r2, t0, t1, S1, maxlen=maxlen)
        res = fit(h, deg=deg)
        if res is not None:
            ts = np.arange(t0, t1 + 1, 10.0)
            h = hits_mask(m, list(zip(np.polyval(res[0], ts), ts)), t0, t1, S2, maxlen=maxlen)
            res = fit(h, deg=deg) or res
        if res is None: stat[f] = (len(h), None, None); continue
        coef, n, kept = res
        V[f] = np.polyval(coef, grid)
        stat[f] = (n, float(np.abs(np.polyval(coef, kept[:, 1]) - kept[:, 0]).mean()), (kept[:, 1].min(), kept[:, 1].max()))
    if verbose:
        print(f"  {name}: " + " ".join(f"f{f}:{s[0]}" + ("" if s[1] is None else f"/{s[1]:.1f}") for f, s in sorted(stat.items())))
    if smooth and len(V) >= 3:
        S = {}
        for f in V:
            nb = [(V[g], 2.0 if g == f else 1.0) for g in (f - 1, f, f + 1) if g in V]
            S[f] = np.average([a for a, _ in nb], axis=0, weights=[w for _, w in nb])
        V = S
    return grid, V, stat


def temporal_poly(V, deg=2, tol=3.0):
    """V: {f: v(lưới)} -> mỗi điểm lưới khớp đa thức bậc deg theo frame (bỏ điểm lệch): vạch không giật giữa frame."""
    fs = np.array(sorted(V)); A = np.array([V[f] for f in fs]); out = np.zeros_like(A)
    d = min(deg, len(fs) - 2) if len(fs) > 2 else 0
    for j in range(A.shape[1]):
        keep = np.ones(len(fs), bool)
        for _ in range(4):
            c = np.polyfit(fs[keep], A[keep, j], d); r = np.abs(np.polyval(c, fs) - A[:, j])
            nk = r <= max(tol, 2.5 * np.median(r[keep]))
            if nk.sum() < d + 3 or (nk == keep).all(): break
            keep = nk
        out[:, j] = np.polyval(c, fs)
    return {int(f): out[i] for i, f in enumerate(fs)}
