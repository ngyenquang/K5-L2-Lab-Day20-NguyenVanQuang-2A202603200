"""Đếm giữ / sửa / xoá / bỏ sót theo track: so file pre-label với file người đã sửa (CVAT for video 1.1).

Cách làm trên CVAT (để so được cả thuộc tính):
  1. Import prelabel/<team>_<clip>_prelabel.xml vào task (Upload annotations, CVAT 1.1).
  2. Export NGAY (CVAT for video 1.1)  -> base.xml   (CVAT đã nội suy + điền thuộc tính mặc định)
  3. Sửa trên CVAT, export lại        -> fixed.xml
  4. python code/prelabel_acceptance.py --pre base.xml --fixed fixed.xml
  (Dùng thẳng file prelabel.xml làm --pre cũng được, nhưng khi đó bỏ qua so thuộc tính.)

Ghép theo TỪNG FRAME, cùng kiểu hình: ở frame f, hình pre "khớp" hình fixed nếu
  box: IoU >= --iou (0.5) hoặc tâm cách <= 0.5 lần chiều cao box (đèn/biển ~20 px bị dời vẫn là cùng vật)
  polygon (drivable, crosswalk): IoU vùng phủ >= --iou
  polyline (lane): lệch ngang trung bình <= 20 px trên đoạn y chung
  - Mỗi track pre ghép với track fixed khớp nhiều frame nhất (ghép chính).
  - Nhiều track pre vào cùng 1 track fixed (ở các frame khác nhau) = model làm ĐỨT ID của 1 vật.
  - 1 track pre khớp track fixed này ở đầu clip và track fixed khác ở cuối clip = model GỘP NHẦM
    2 vật vào 1 ID (QCV-21); người đã tách ra -> track fixed thứ hai không tính là bỏ sót.

  giữ  (accept): cùng lớp, hình gần như không đổi ở mọi frame chung (box/polygon IoU >= 0.9, polyline lệch
                 <= 3 px), cùng khoảng frame, cùng thuộc tính, không đứt/gộp
  sửa  (edit)  : ghép được nhưng khác ít nhất 1 điều trên
  xoá  (delete): không khớp track fixed nào
  bỏ sót (missed): track fixed không ứng với track pre nào (người vẽ thêm, kể cả lane/drivable...)
"""
import argparse
from collections import Counter

from cvat_xml import box_iou, center_dist, load_tracks
from road_seg import polygon_iou, polyline_dist

KEEP_IOU = 0.9          # box / polygon: giữ nguyên khi IoU >= 0.9 ở mọi frame
KEEP_LINE_PX = 3.0      # polyline: giữ nguyên khi lệch ngang trung bình <= 3 px ở mọi frame
MAX_CENTER_DIST = 0.5   # box nhỏ bị dời vẫn là cùng vật
MATCH_LINE_PX = 20.0    # polyline: cùng 1 vạch khi lệch ngang trung bình <= 20 px
SHAPE = (720, 1280)     # kích thước frame (để tính IoU polygon)


def same_object(kind, a, b, min_iou):
    if kind == "box":
        return box_iou(a, b) >= min_iou or center_dist(a, b) <= MAX_CENTER_DIST
    if kind == "polygon":
        return polygon_iou(a, b, SHAPE) >= min_iou
    return polyline_dist(a, b) <= MATCH_LINE_PX


def geom_quality(kind, a, b):
    """-> (điểm, có coi là giữ nguyên không)"""
    if kind == "box":
        v = box_iou(a, b)
        return v, v >= KEEP_IOU
    if kind == "polygon":
        v = polygon_iou(a, b, SHAPE)
        return v, v >= KEEP_IOU
    v = polyline_dist(a, b)
    return v, v <= KEEP_LINE_PX


def good_frames(p, q, min_iou):
    """các frame mà hình của p và q là cùng một vật"""
    out = set()
    for f in set(p["frames"]) & set(q["frames"]):
        if same_object(p["type"], p["frames"][f]["geom"], q["frames"][f]["geom"], min_iou):
            out.add(f)
    return out


def match(pre, fixed, min_iou):
    """-> primary {i: j}, splits {i: [j, ...]}"""
    good = {}
    for i, p in enumerate(pre):
        for j, q in enumerate(fixed):
            if q["type"] == p["type"]:
                g = good_frames(p, q, min_iou)
                if len(g) >= min(2, len(p["frames"])):
                    good[i, j] = g
    primary, taken = {}, {}  # taken[j] = frame của j đã có track pre nhận
    for (i, j), g in sorted(good.items(), key=lambda kv: -len(kv[1])):
        if i in primary or g & taken.get(j, set()):
            continue
        primary[i] = j
        taken.setdefault(j, set()).update(g)
    splits = {}
    for j in range(len(fixed)):
        if j in taken:
            continue
        for i, pj in primary.items():
            g = good.get((i, j))
            if g and not g & good[i, pj]:
                splits.setdefault(i, []).append(j)
                taken[j] = g
                break
    return primary, splits


def classify(p, q, n_fragments, n_split, compare_attrs):
    reasons = []
    if p["label"] != q["label"]:
        reasons.append(f"đổi lớp {p['label']}->{q['label']}")
    common = set(p["frames"]) & set(q["frames"])
    qual = [geom_quality(p["type"], p["frames"][f]["geom"], q["frames"][f]["geom"]) for f in common]
    if not all(ok for _, ok in qual) and not n_split:
        if p["type"] == "polyline":
            reasons.append(f"sửa hình (lệch tối đa {max(v for v, _ in qual):.1f} px)")
        else:
            reasons.append(f"sửa hình (IoU thấp nhất {min(v for v, _ in qual):.2f})")
    span_p = (min(p["frames"]), max(p["frames"]))
    span_q = (min(q["frames"]), max(q["frames"]))
    if span_p != span_q:
        reasons.append(f"đổi vòng đời f{span_p[0]}-{span_p[1]} -> f{span_q[0]}-{span_q[1]}")
    if compare_attrs and any(p["frames"][f]["attrs"] != q["frames"][f]["attrs"] for f in common):
        reasons.append("sửa thuộc tính")
    if any(p["frames"][f]["occluded"] != q["frames"][f]["occluded"] for f in common):
        reasons.append("sửa occluded")
    if n_fragments > 1:
        reasons.append(f"nối {n_fragments} mảnh thành 1 track (model đứt ID)")
    if n_split:
        reasons.append(f"tách thành {n_split + 1} track (model gộp {n_split + 1} vật vào 1 ID)")
    return ("edit", "; ".join(reasons)) if reasons else ("accept", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre", required=True, help="pre-label (tốt nhất: export ngay sau khi import)")
    ap.add_argument("--fixed", required=True, help="export sau khi người đã sửa")
    ap.add_argument("--first", type=int, default=10, help="số track đầu để đếm theo đề (mặc định 10)")
    ap.add_argument("--iou", type=float, default=0.5)
    ap.add_argument("--labels", nargs="*", help="chỉ chấm các lớp này (vd: --labels lane drivable crosswalk)")
    args = ap.parse_args()

    keep = (lambda t: t["label"] in args.labels) if args.labels else (lambda t: True)
    pre = sorted(filter(keep, load_tracks(args.pre)), key=lambda t: (min(t["frames"]), t["id"]))
    fixed = list(filter(keep, load_tracks(args.fixed)))
    compare_attrs = any(s["attrs"] for t in pre for s in t["frames"].values())
    primary, splits = match(pre, fixed, args.iou)
    fragments = Counter(primary.values())

    rows = []
    for i, p in enumerate(pre):
        if i not in primary:
            rows.append((p, "delete", "", "không còn trong bản sửa"))
            continue
        j = primary[i]
        kind, why = classify(p, fixed[j], fragments[j], len(splits.get(i, [])), compare_attrs)
        to = ", ".join(f"#{fixed[k]['id']}" for k in [j] + splits.get(i, []))
        rows.append((p, kind, to, why))
    used = set(primary.values()) | {j for js in splits.values() for j in js}
    missed = [q for j, q in enumerate(fixed) if j not in used]
    n_broken = sum(k - 1 for k in fragments.values())
    n_merged = sum(len(js) for js in splits.values())

    def summary(sub, n_missed):
        c = Counter(k for _, k, _, _ in sub)
        n = len(sub) or 1
        return (f"| {len(sub)} | {c['accept']} ({c['accept'] / n:.0%}) | {c['edit']} ({c['edit'] / n:.0%}) "
                f"| {c['delete']} ({c['delete'] / n:.0%}) | {n_missed} |")

    print(f"pre: {args.pre}\nfixed: {args.fixed}")
    if not compare_attrs:
        print("(pre không có thuộc tính -> KHÔNG so thuộc tính; nên dùng file export ngay sau khi import)")
    print("\n| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |\n|---|---|---|---|---|---|")
    print(f"| {args.first} track đầu " + summary(rows[:args.first], "—"))
    print("| Toàn clip " + summary(rows, len(missed)))
    print(f"\nID switch của model trước khi sửa: {n_broken + n_merged} "
          f"({n_broken} lần đứt ID một vật, {n_merged} lần gộp nhầm 2 vật vào 1 ID)")
    print("Bỏ sót theo lớp:", dict(Counter(q["label"] for q in missed)) or "không")

    print("\n| # | Lớp | Frame | Kết quả | Ghép với | Lý do |\n|---|---|---|---|---|---|")
    for i, (p, kind, to, why) in enumerate(rows):
        mark = " *" if i < args.first else ""
        print(f"| {p['id']}{mark} | {p['label']} | f{min(p['frames'])}-{max(p['frames'])} | {kind} | {to} | {why} |")
    for q in missed:
        print(f"| — | {q['label']} | f{min(q['frames'])}-{max(q['frames'])} | missed | #{q['id']} | người vẽ thêm |")
    print(f"\n(* = nằm trong {args.first} track đầu, xếp theo frame xuất hiện)")


if __name__ == "__main__":
    main()
