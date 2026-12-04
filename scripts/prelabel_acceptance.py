"""Evaluate pre-label quality by comparing pre-label XML against reviewed CVAT Video 1.1 XML.

Counts per track:
- accept: matched with same label, same attributes, span diff <= 1, and tight geometry
- edit: matched but modified in geometry, label, attributes, or frame span
- delete: pre-label track not present in reviewed XML
- missed: reviewed track not predicted by pre-label
- prelabel_id_switches: extra pre-label tracks mapped onto the same reviewed track across frames
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cvat_xml import (  # noqa: E402
    hungarian_min_cost,
    match_shapes,
    parse_cvat_video_xml,
)


def evaluate_prelabel(
    prelabel_path: str | Path,
    reviewed_path: str | Path,
    iou_thresh: float = 0.5,
    accept_iou: float = 0.90,
    polyline_match_px: float = 15.0,
    polyline_accept_px: float = 3.0,
) -> dict:
    """Compare pre-label XML with reviewed XML and classify tracks."""
    pre = parse_cvat_video_xml(prelabel_path)
    rev = parse_cvat_video_xml(reviewed_path)

    all_frames = sorted(set(pre.active_frames) | set(rev.active_frames))
    pair_scores: dict[tuple[str, str], list[tuple[int, float, object, object]]] = defaultdict(list)

    for frame in all_frames:
        pre_shapes = pre.shapes_by_frame.get(frame, [])
        rev_shapes = rev.shapes_by_frame.get(frame, [])
        matches, _, _ = match_shapes(
            pre_shapes,
            rev_shapes,
            iou_thresh=iou_thresh,
            polyline_match_px=polyline_match_px,
        )
        for sp, sr, score in matches:
            pair_scores[(sp.track_id, sr.track_id)].append((frame, score, sp, sr))

    pre_ids = sorted(pre.tracks.keys())
    rev_ids = sorted(rev.tracks.keys())

    # 1-to-1 primary assignment between pre tracks and rev tracks maximizing matched frame count
    cost_matrix = [[1e6] * len(rev_ids) for _ in range(len(pre_ids))]
    for i, pid in enumerate(pre_ids):
        for j, rid in enumerate(rev_ids):
            hits = pair_scores.get((pid, rid), [])
            if hits:
                cost_matrix[i][j] = -float(len(hits))

    assignment = hungarian_min_cost(cost_matrix)
    matched_pre_to_rev: dict[str, str] = {}
    matched_rev_set: set[str] = set()
    for i, j in assignment:
        if cost_matrix[i][j] < 0:
            pid = pre_ids[i]
            rid = rev_ids[j]
            matched_pre_to_rev[pid] = rid
            matched_rev_set.add(rid)

    # Count pre-label ID switches: how many distinct pre tracks touched a single rev track
    rev_to_touching_pre: dict[str, set[str]] = defaultdict(set)
    for (pid, rid), hits in pair_scores.items():
        if hits:
            rev_to_touching_pre[rid].add(pid)
    prelabel_id_switches = sum(max(0, len(pids) - 1) for pids in rev_to_touching_pre.values())

    per_class: dict[str, dict[str, int]] = defaultdict(
        lambda: {"accept": 0, "edit": 0, "delete": 0, "missed": 0}
    )
    track_details: list[dict] = []

    for pid in pre_ids:
        ptrack = pre.tracks[pid]
        p_active = ptrack.active_shapes
        if pid not in matched_pre_to_rev:
            per_class[ptrack.label]["delete"] += 1
            track_details.append({"track_id": pid, "label": ptrack.label, "status": "delete", "reason": "no_match"})
            continue

        rid = matched_pre_to_rev[pid]
        rtrack = rev.tracks[rid]
        r_active = rtrack.active_shapes
        hits = pair_scores[(pid, rid)]

        # Check acceptance criteria
        same_label = ptrack.label == rtrack.label
        span_diff = abs(len(p_active) - len(r_active))
        attr_ok = all(sp.attrs == sr.attrs for _, _, sp, sr in hits)

        stype = p_active[0].shape_type if p_active else "box"
        scores = [sc for _, sc, _, _ in hits]
        mean_score = sum(scores) / len(scores) if scores else 0.0

        if stype in {"polyline", "points"}:
            geom_ok = mean_score <= polyline_accept_px
        else:
            geom_ok = mean_score >= accept_iou

        if same_label and span_diff <= 1 and attr_ok and geom_ok and len(hits) >= max(1, len(r_active) - 1):
            status = "accept"
            reason = "exact_or_near_exact"
        else:
            status = "edit"
            reasons = []
            if not same_label:
                reasons.append("label_changed")
            if not attr_ok:
                reasons.append("attr_changed")
            if span_diff > 1 or len(hits) < max(1, len(r_active) - 1):
                reasons.append("span_changed")
            if not geom_ok:
                reasons.append("geom_edited")
            reason = ",".join(reasons) if reasons else "edited"

        per_class[ptrack.label][status] += 1
        track_details.append(
            {
                "track_id": pid,
                "matched_rev_id": rid,
                "label": ptrack.label,
                "status": status,
                "mean_score": round(mean_score, 4),
                "reason": reason,
            }
        )

    for rid in rev_ids:
        if rid not in matched_rev_set:
            rtrack = rev.tracks[rid]
            per_class[rtrack.label]["missed"] += 1
            track_details.append({"track_id": f"rev:{rid}", "label": rtrack.label, "status": "missed", "reason": "not_predicted"})

    tot_accept = sum(v["accept"] for v in per_class.values())
    tot_edit = sum(v["edit"] for v in per_class.values())
    tot_delete = sum(v["delete"] for v in per_class.values())
    tot_missed = sum(v["missed"] for v in per_class.values())
    tot_pre = tot_accept + tot_edit + tot_delete

    return {
        "prelabel_file": Path(prelabel_path).name,
        "reviewed_file": Path(reviewed_path).name,
        "totals": {
            "prelabel_tracks": tot_pre,
            "reviewed_tracks": len(rev_ids),
            "accept": tot_accept,
            "edit": tot_edit,
            "delete": tot_delete,
            "missed": tot_missed,
            "accept_rate": round(tot_accept / tot_pre, 4) if tot_pre else 0.0,
            "edit_rate": round(tot_edit / tot_pre, 4) if tot_pre else 0.0,
            "delete_rate": round(tot_delete / tot_pre, 4) if tot_pre else 0.0,
            "prelabel_id_switches": prelabel_id_switches,
        },
        "per_class": dict(sorted(per_class.items())),
        "tracks": track_details,
    }


def format_markdown(report: dict) -> str:
    t = report["totals"]
    lines = [
        "# Báo cáo Pre-label Acceptance",
        "",
        f"- **Pre-label:** {report['prelabel_file']}",
        f"- **Reviewed:** {report['reviewed_file']}",
        f"- **Tổng track pre-label:** {t['prelabel_tracks']} (Accept: {t['accept']} [{t['accept_rate']*100:.1f}%], Edit: {t['edit']} [{t['edit_rate']*100:.1f}%], Delete: {t['delete']} [{t['delete_rate']*100:.1f}%])",
        f"- **Missed (model bỏ sót):** {t['missed']}",
        f"- **ID switch trước khi sửa:** {t['prelabel_id_switches']}",
        "",
        "| Lớp | Accept | Edit | Delete | Missed |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for label, c in report["per_class"].items():
        lines.append(f"| {label} | {c['accept']} | {c['edit']} | {c['delete']} | {c['missed']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Đo tỉ lệ accept/edit/delete/missed của pre-label theo track.")
    parser.add_argument("--prelabel", required=True, help="File CVAT XML đầu ra của pre-label model.")
    parser.add_argument("--reviewed", required=True, help="File CVAT XML sau khi con người review/sửa.")
    parser.add_argument("--iou", type=float, default=0.5, help="Ngưỡng IoU để ghép track (mặc định: 0.5).")
    parser.add_argument("--accept-iou", type=float, default=0.90, help="Ngưỡng IoU tối thiểu để tính accept (mặc định: 0.90).")
    parser.add_argument("--polyline-match-px", type=float, default=15.0, help="Ngưỡng px để ghép polyline (mặc định: 15.0).")
    parser.add_argument("--polyline-accept-px", type=float, default=3.0, help="Ngưỡng px tối đa để tính accept polyline (mặc định: 3.0).")
    parser.add_argument("--json", dest="json_out", help="Lưu kết quả JSON.")
    parser.add_argument("--md", dest="md_out", help="Lưu kết quả Markdown.")
    args = parser.parse_args(argv)

    report = evaluate_prelabel(
        args.prelabel,
        args.reviewed,
        iou_thresh=args.iou,
        accept_iou=args.accept_iou,
        polyline_match_px=args.polyline_match_px,
        polyline_accept_px=args.polyline_accept_px,
    )
    md_text = format_markdown(report)
    print(md_text)

    if args.md_out:
        Path(args.md_out).write_text(md_text, encoding="utf-8")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
