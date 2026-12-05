"""drivable từ mặt nạ Mask2Former (Mapillary Vistas, cache của code/prelabel.py --m2f).

Round 2 (guideline v1, CR-03): visible_profiles ở cuối file, chỉ mặt đường nhìn thấy trực tiếp, cắt theo chân xe.
Round 1 (guideline v0), các hàm dưới đây: phủ cả phần đường dưới xe.
Cách hiểu EC-02 của Phát ở v0: "bao toàn bộ mặt đường" -> polygon theo mép đường, không khoét quanh từng xe.
1. profile: mỗi cột ảnh đi từ đáy lên qua các pixel mặt đường; gặp xe/người thì đi xuyên nếu phía trên còn đường,
   không thì đánh dấu cột "bị che" (biên xa nằm sau xe, không nhìn thấy).
2. profiles: cột bị che lấy biên đã ước lượng ở frame trước (frame đầu: nội suy từ cột không bị che);
   mặt đường không vượt qua vỉa hè / bó vỉa phía trên nó trong cùng cột.
3. smooth_profiles: trung vị 3 frame rồi trung bình 1-2-1 theo thời gian (QCV-23).
4. polygon_from_profile: lọc trung vị theo chiều ngang (bỏ gai), đơn giản hoá còn <= 40 đỉnh.
"""
import cv2, numpy as np
from annio import CACHE
ROAD = [7, 8, 10, 13, 14, 23, 24, 36, 41, 43]          # bike lane, crosswalk, parking, road, service lane, vạch sơn, nắp cống...
SIDE = [2, 9, 11, 15]                                     # bó vỉa, vạt vỉa, khu đi bộ, vỉa hè
OCC = [19, 20, 21, 22, 52, 54, 55, 56, 57, 59, 60, 61, 62]  # người, xe các loại

def seg(clip, f):
    return np.load(CACHE / clip / f"teamQ_{clip}_{f+1:03d}.npz")["seg"]

def profile(clip, f, y_bottom=719):
    """-> (top(x): y cao nhất của mặt đường đi lên được từ đáy, NaN nếu cột không có đường;
         occl(x): True nếu dừng vì xe/người che)."""
    s = seg(clip, f); H, W = s.shape
    road = np.isin(s, ROAD); occ = np.isin(s, OCC)
    road = cv2.morphologyEx(road.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    top = np.full(W, np.nan); occl = np.zeros(W, bool)
    for x in range(W):
        y = y_bottom
        if not (road[y, x] or occ[y, x]):
            # đáy không phải đường (vd vỉa hè): tìm đường trong 40 px phía trên
            ys = np.where(road[y_bottom - 40:y_bottom + 1, x])[0]
            if len(ys) == 0: continue
            y = y_bottom - 40 + ys[-1]
        while y > 0:
            if road[y - 1, x]: y -= 1; continue
            if not occ[y - 1, x] and occ[max(0, y - 16):y - 1, x].any():   # bóng đổ/khe hẹp ngay dưới xe
                y -= 1; continue
            if occ[y - 1, x]:
                # đi xuyên vật che; nếu phía trên vật che còn đường (trong 25 px) thì tiếp tục, không thì cột bị che
                yy = y - 1
                while yy > 0 and occ[yy, x]: yy -= 1
                if yy > 0 and road[max(0, yy - 25):yy + 1, x].any(): y = yy; continue
                occl[x] = True; break
            break
        top[x] = y
    return top, occl

def profiles(clip, frames=range(20)):
    """biên xa cả clip. Cột bị xe che: lấy biên đã ước lượng ở frame trước (lan truyền xuôi thời gian);
    frame đầu: nội suy từ các cột không bị che cùng frame."""
    frames = list(frames); raw = {f: profile(clip, f) for f in frames}
    W = len(raw[frames[0]][0]); xs = np.arange(W); out = {}; prev = None
    for f in frames:
        top, occl = raw[f]; top = top.copy()
        good = ~np.isnan(top) & ~occl
        ti = np.interp(xs, xs[good], top[good]) if good.sum() >= 2 else np.full(W, np.nan)
        ref = ti if prev is None else np.where(np.isnan(prev), ti, prev)
        top = np.where(occl & ~np.isnan(ref), np.minimum(top, ref), top)
        prev = top.copy()
        # mặt đường không vượt qua vỉa hè / bó vỉa nằm phía trên nó trong cùng cột
        side = np.isin(seg(clip, f), SIDE)
        for x in range(W):
            if np.isnan(top[x]): continue
            ys = np.where(side[int(top[x]):, x])[0]
            if len(ys): top[x] = top[x] + ys[-1] + 1
        out[f] = top
    return out

def polygon_from_profile(top, y_bottom=719, step=4, eps=2.0, max_pts=40, med=21):
    from scipy.ndimage import median_filter
    ok = ~np.isnan(top); t = top.copy(); t[~ok] = y_bottom
    t = median_filter(t, size=med, mode="nearest"); t[~ok] = np.nan; top = t   # bỏ gai hẹp
    e = 15                                                                      # mép ảnh: theo cột phía trong
    if ok[e]: top[:e] = np.where(ok[:e], np.maximum(top[:e], top[e]), np.nan)
    if ok[-e - 1]: top[-e:] = np.where(ok[-e:], np.maximum(top[-e:], top[-e - 1]), np.nan)
    W = len(top); xs = [x for x in range(0, W, step)] + [W - 1]
    pts = [(float(x), float(top[x])) for x in xs if not np.isnan(top[x])]
    if not pts: return None
    poly = [(pts[0][0], float(y_bottom))] + pts + [(pts[-1][0], float(y_bottom))]
    c = np.array(poly, np.float32).reshape(-1, 1, 2); e = eps
    while True:
        p = cv2.approxPolyDP(c, e, True)
        if len(p) <= max_pts: break
        e *= 1.3
    return [(float(x), float(y)) for x, y in p[:, 0]]

def smooth_profiles(P):
    """P: {f: top(x)} -> trung vị 3 frame rồi trung bình 1-2-1 theo thời gian"""
    fs = sorted(P); M = {}
    for f in fs:
        st = np.array([P[g] for g in (f - 1, f, f + 1) if g in P]); M[f] = np.nanmedian(st, axis=0)
    S = {}
    for f in fs:
        nb = [(M[g], 2 if g == f else 1) for g in (f - 1, f, f + 1) if g in M]
        A = np.array([a for a, _ in nb]); w = np.array([w for _, w in nb], float)
        S[f] = np.nansum(A * w[:, None], 0) / np.sum(~np.isnan(A) * w[:, None], 0)
    return S


# ---------------- guideline v1 (CR-03): chỉ mặt đường nhìn thấy trực tiếp ----------------
# "1 polygon liên thông cho mặt đường thấy trực tiếp phía trước xe, cắt vòng theo chân bánh xe gần nhất,
#  không vẽ xuyên qua khối xe máy, không vẽ mảnh đường vụn bị che giữa các xe ở xa."
def profile_visible(clip, f, y_bottom=719, gap=16):
    """-> (top(x): y cao nhất của mặt đường đi lên liên tục từ đáy, dừng ở vật che đầu tiên;
         blocked(x): True nếu cột dừng vì xe/người). Khe không phải đường <= gap px ngay dưới xe (bóng, khe
         gầm) tính là chân xe -> dừng ở đó."""
    s = seg(clip, f); H, W = s.shape
    road = np.isin(s, ROAD); occ = np.isin(s, OCC)
    road = cv2.morphologyEx(road.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool) & ~occ
    top = np.full(W, np.nan); blocked = np.zeros(W, bool)
    for x in range(W):
        y = y_bottom
        if occ[y, x]: top[x] = y_bottom; blocked[x] = True; continue
        if not road[y, x]:
            ys = np.where(road[y_bottom - 40:y_bottom + 1, x])[0]
            if len(ys) == 0: continue
            y = y_bottom - 40 + ys[-1]
        while y > 0 and road[y - 1, x]: y -= 1
        if y > 0 and occ[max(0, y - 1 - gap):y, x].any(): blocked[x] = True
        top[x] = y
    side = np.isin(s, SIDE)                      # không vượt qua vỉa hè / bó vỉa phía trên trong cùng cột
    for x in range(W):
        if np.isnan(top[x]): continue
        ys = np.where(side[int(top[x]):, x])[0]
        if len(ys): top[x] = top[x] + ys[-1] + 1
    return top, blocked


def visible_profiles(clip, frames=range(20), min_gap=41):
    """Biên mặt đường thấy trực tiếp cho cả clip.
    1. Mỗi frame: profile_visible; khe hẹp < min_gap px giữa các xe (đường lọt qua khe tới phía xa) bị lấp:
       grey closing theo chiều ngang trên y (bỏ 'gai' lên trên hẹp).
    2. Theo thời gian: trung bình 1-2-1 (QCV-23), nhưng ở cột đang bị xe che thì không được cao hơn chân xe
       của chính frame đó (không vẽ đè lên xe)."""
    from scipy.ndimage import grey_closing
    frames = list(frames); raw = {}
    for f in frames:
        top, bl = profile_visible(clip, f)
        ok = ~np.isnan(top); t = np.where(ok, top, 719.0)
        t = grey_closing(t, size=min_gap, mode="nearest"); t[~ok] = np.nan
        bl = bl | (t > top + 0.5)                # cột bị lấp khe cũng coi như bị che ở frame này
        raw[f] = (t, bl)
    out = {}
    for f in frames:
        nb = [(raw[g][0], 2.0 if g == f else 1.0) for g in (f - 1, f, f + 1) if g in raw]
        A = np.array([a for a, _ in nb]); w = np.array([w for _, w in nb])
        sm = np.nansum(A * w[:, None], 0) / np.maximum(np.sum(~np.isnan(A) * w[:, None], 0), 1e-9)
        t, bl = raw[f]; sm[np.isnan(t)] = np.nan
        out[f] = np.where(bl, np.maximum(sm, t), sm)
    return out
