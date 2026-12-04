"""Đếm giữ / sửa / xoá / bỏ sót theo track: so file pre-label với file người đã sửa (CVAT for video 1.1).

Cách làm trên CVAT (để so được cả thuộc tính):
  1. Import prelabel/<team>_<clip>_prelabel.xml vào task (Upload annotations, CVAT 1.1).
  2. Export NGAY (CVAT for video 1.1)  -> base.xml   (CVAT đã nội suy + điền thuộc tính mặc định)
  3. Sửa trên CVAT, export lại        -> fixed.xml
  4. python code/prelabel_acceptance.py --pre base.xml --fixed fixed.xml
  (Dùng thẳng file prelabel.xml làm --pre cũng được, nhưng khi đó bỏ qua so thuộc tính.)

Ghép track: mỗi track box của pre ghép với track box của fixed có IoU trung bình cao nhất trên các frame
chung (>= --iou, mặc định 0.5). Nhiều track pre ghép vào cùng 1 track fixed = model làm đứt ID
-> mỗi mảnh thừa tính 1 ID switch của model.

  giữ  (accept): ghép được, cùng lớp, IoU >= 0.9 ở mọi frame chung, cùng khoảng frame, cùng thuộc tính,
                 không bị gộp với mảnh khác
  sửa  (edit)  : ghép được nhưng khác ít nhất 1 điều trên
  xoá  (delete): không ghép được track nào trong fixed
  bỏ sót (missed): track trong fixed không ghép với track pre nào (người vẽ thêm, kể cả lane/drivable...)
"""
import argparse
from collections import Counter

from cvat_xml import box_iou, center_dist, load_tracks

KEEP_IOU = 0.9
MAX_CENTER_DIST = 0.5  # đèn/biển nhỏ ~20 px: sửa lệch 15 px đã làm IoU < 0.5 nhưng vẫn là cùng vật


def match(pre, fixed, min_iou):
    """-> {pre_index: (fixed_index, mean_iou)}

    Ứng viên: IoU trung bình >= min_iou, HOẶC tâm box cách nhau trung bình <= 0.5 lần chiều cao box
    (vật nhỏ bị người dời vị trí vẫn là 'sửa' chứ không thành 'xoá' + 'bỏ sót').
    Ghép tham lam từ cặp tốt nhất. Nhiều track pre chỉ được vào cùng 1 track fixed khi chúng KHÔNG cùng
    xuất hiện ở frame nào (mảnh đứt của cùng một vật nối tiếp nhau theo thời gian; hai đèn cạnh nhau
    trên cùng giá đèn thì xuất hiện cùng lúc nên không bị gộp nhầm).
    """
    cands = []
    for i, p in enumerate(pre):
        for j, q in enumerate(fixed):
            if q["type"] != "box":
                continue
            common = set(p["frames"]) & set(q["frames"])
            if not common:
                continue
            m = sum(box_iou(p["frames"][f]["geom"], q["frames"][f]["geom"]) for f in common) / len(common)
            d = sum(center_dist(p["frames"][f]["geom"], q["frames"][f]["geom"]) for f in common) / len(common)
            if m >= min_iou or d <= MAX_CENTER_DIST:
                cands.append((m, -d, i, j))
    out, taken = {}, {}  # taken[j] = set các frame đã có track pre ghép vào j
    for m, _, i, j in sorted(cands, reverse=True):
        frames_i = set(pre[i]["frames"])
        if i in out or frames_i & taken.get(j, set()):
            continue
        out[i] = (j, m)
        taken.setdefault(j, set()).update(frames_i)
    return out


def classify(p, q, n_fragments, compare_attrs):
    reasons = []
    if p["label"] != q["label"]:
        reasons.append(f"đổi lớp {p['label']}->{q['label']}")
    common = set(p["frames"]) & set(q["frames"])
    worst = min(box_iou(p["frames"][f]["geom"], q["frames"][f]["geom"]) for f in common)
    if worst < KEEP_IOU:
        reasons.append(f"sửa hình (IoU thấp nhất {worst:.2f})")
    span_p = (min(p["frames"]), max(p["frames"]))
    span_q = (min(q["frames"]), max(q["frames"]))
    if span_p != span_q:
        reasons.append(f"đổi vòng đời f{span_p[0]}-{span_p[1]} -> f{span_q[0]}-{span_q[1]}")
    if compare_attrs and any(p["frames"][f]["attrs"] != q["frames"][f]["attrs"] for f in common):
        reasons.append("sửa thuộc tính")
    if any(p["frames"][f]["occluded"] != q["frames"][f]["occluded"] for f in common):
        reasons.append("sửa occluded")
    if n_fragments > 1:
        reasons.append(f"gộp {n_fragments} mảnh thành 1 track (nối ID)")
    return ("edit", "; ".join(reasons)) if reasons else ("accept", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre", required=True, help="pre-label (tốt nhất: export ngay sau khi import)")
    ap.add_argument("--fixed", required=True, help="export sau khi người đã sửa")
    ap.add_argument("--first", type=int, default=10, help="số track đầu để đếm theo đề (mặc định 10)")
    ap.add_argument("--iou", type=float, default=0.5)
    args = ap.parse_args()

    pre = sorted(load_tracks(args.pre), key=lambda t: (min(t["frames"]), t["id"]))
    fixed = load_tracks(args.fixed)
    compare_attrs = any(s["attrs"] for t in pre for s in t["frames"].values())
    m = match(pre, fixed, args.iou)
    fragments = Counter(j for j, _ in m.values())

    rows = []
    for i, p in enumerate(pre):
        if i not in m:
            rows.append((p, "delete", "", "không còn trong bản sửa"))
            continue
        j, miou = m[i]
        kind, why = classify(p, fixed[j], fragments[j], compare_attrs)
        rows.append((p, kind, f"#{fixed[j]['id']} (IoU {miou:.2f})", why))
    matched_fixed = set(fragments)
    missed = [q for j, q in enumerate(fixed) if j not in matched_fixed]
    id_switch = sum(k - 1 for k in fragments.values())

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
    print(f"\nID switch của model trước khi sửa (mảnh track bị người gộp lại): {id_switch}")
    print("Bỏ sót theo lớp:", dict(Counter(q["label"] for q in missed)) or "không")

    print("\n| # | Lớp | Frame | Kết quả | Ghép với | Lý do |\n|---|---|---|---|---|---|")
    for i, (p, kind, to, why) in enumerate(rows):
        mark = " *" if i < args.first else ""
        print(f"| {p['id']}{mark} | {p['label']} | f{min(p['frames'])}-{max(p['frames'])} | {kind} | {to} | {why} |")
    for q in missed:
        print(f"| — | {q['label']} | f{min(q['frames'])}-{max(q['frames'])} | missed | #{q['id']} | người vẽ thêm |")
    print("\n(* = nằm trong 10 track đầu, xếp theo frame xuất hiện)")


if __name__ == "__main__":
    main()
