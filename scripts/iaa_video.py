"""Compute video Inter-Annotator Agreement (IAA) from CVAT Video 1.1 XML files.

Metrics:
- Per-class F1 (IoU >= threshold for boxes/polygons; row deviation <= threshold for polylines)
- Polyline mean row deviation (px) and % <= 5 px
- Cohen's kappa on matched attributes
- Cross-annotator ID switches across frames
- Per-track attribute flicker count and flicker rate
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import itertools
import json
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cvat_xml import (  # noqa: E402
    AnnotationFile,
    cohens_kappa,
    count_attribute_flickers,
    match_shapes,
    parse_cvat_video_xml,
)


def compute_file_flicker(ann: AnnotationFile) -> dict[str, float | int]:
    """Compute attribute flicker count and rate across all tracks in one annotation file."""
    total_flickers = 0
    total_adjacent_pairs = 0

    for track in ann.tracks.values():
        active = track.active_shapes
        if len(active) < 2:
            continue
        attr_names: set[str] = set()
        for s in active:
            attr_names.update(s.attrs.keys())
        for attr_name in sorted(attr_names):
            values = [s.attrs.get(attr_name, "") for s in active]
            flickers, _ = count_attribute_flickers(values)
            total_flickers += flickers
            total_adjacent_pairs += len(values) - 1

    rate = (total_flickers / total_adjacent_pairs) if total_adjacent_pairs > 0 else 0.0
    return {
        "flickers": total_flickers,
        "adjacent_pairs": total_adjacent_pairs,
        "flicker_rate": round(rate, 4),
    }


def compare_pair(
    ann_a: AnnotationFile,
    ann_b: AnnotationFile,
    iou_thresh: float = 0.5,
    polyline_match_px: float = 15.0,
) -> dict:
    """Compare two CVAT Video 1.1 annotation files and return detailed IAA metrics."""
    all_frames = sorted(set(ann_a.active_frames) | set(ann_b.active_frames))

    class_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"matched": 0, "a": 0, "b": 0})
    poly_devs: dict[str, list[float]] = defaultdict(list)
    attr_pairs: dict[tuple[str, str], tuple[list[str], list[str]]] = defaultdict(lambda: ([], []))

    last_b_for_a: dict[str, str] = {}
    last_a_for_b: dict[str, str] = {}
    id_switches = 0

    for frame in all_frames:
        sa_list = ann_a.shapes_by_frame.get(frame, [])
        sb_list = ann_b.shapes_by_frame.get(frame, [])

        for s in sa_list:
            class_counts[s.label]["a"] += 1
        for s in sb_list:
            class_counts[s.label]["b"] += 1

        matches, _, _ = match_shapes(
            sa_list,
            sb_list,
            iou_thresh=iou_thresh,
            polyline_match_px=polyline_match_px,
        )

        for sa, sb, score in matches:
            class_counts[sa.label]["matched"] += 1
            if sa.shape_type == "polyline":
                poly_devs[sa.label].append(score)

            common_attrs = sorted(set(sa.attrs.keys()) & set(sb.attrs.keys()))
            for attr_name in common_attrs:
                seq_a, seq_b = attr_pairs[(sa.label, attr_name)]
                seq_a.append(sa.attrs[attr_name])
                seq_b.append(sb.attrs[attr_name])

            # Cross-annotator ID switch check
            prev_b = last_b_for_a.get(sa.track_id)
            prev_a = last_a_for_b.get(sb.track_id)
            if (prev_b is not None and prev_b != sb.track_id) or (
                prev_a is not None and prev_a != sa.track_id
            ):
                id_switches += 1
            last_b_for_a[sa.track_id] = sb.track_id
            last_a_for_b[sb.track_id] = sa.track_id

    per_class: dict[str, dict[str, float | int]] = {}
    tot_matched = 0
    tot_a = 0
    tot_b = 0

    for label in sorted(class_counts.keys()):
        c = class_counts[label]
        m, ca, cb = c["matched"], c["a"], c["b"]
        tot_matched += m
        tot_a += ca
        tot_b += cb
        prec = (m / cb) if cb > 0 else 0.0
        rec = (m / ca) if ca > 0 else 0.0
        f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class[label] = {
            "matched": m,
            "count_a": ca,
            "count_b": cb,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        }

    overall_prec = (tot_matched / tot_b) if tot_b > 0 else 0.0
    overall_rec = (tot_matched / tot_a) if tot_a > 0 else 0.0
    overall_f1 = (
        (2.0 * overall_prec * overall_rec / (overall_prec + overall_rec))
        if (overall_prec + overall_rec) > 0
        else 0.0
    )

    polyline_summary: dict[str, dict[str, float | int]] = {}
    all_devs: list[float] = []
    for label, devs in sorted(poly_devs.items()):
        all_devs.extend(devs)
        within_5 = sum(1 for d in devs if d <= 5.0)
        polyline_summary[label] = {
            "count": len(devs),
            "mean_dev_px": round(sum(devs) / len(devs), 2),
            "pct_within_5px": round(100.0 * within_5 / len(devs), 1),
        }

    overall_poly_mean = round(sum(all_devs) / len(all_devs), 2) if all_devs else None
    overall_poly_pct5 = (
        round(100.0 * sum(1 for d in all_devs if d <= 5.0) / len(all_devs), 1) if all_devs else None
    )

    kappa_summary: dict[str, dict[str, float | int | None]] = {}
    valid_kappas: list[float] = []
    for (label, attr_name), (seq_a, seq_b) in sorted(attr_pairs.items()):
        k = cohens_kappa(seq_a, seq_b)
        key = f"{label}.{attr_name}"
        kappa_summary[key] = {
            "n": len(seq_a),
            "kappa": round(k, 4) if k is not None else None,
        }
        if k is not None:
            valid_kappas.append(k)

    mean_kappa = round(sum(valid_kappas) / len(valid_kappas), 4) if valid_kappas else None

    flicker_a = compute_file_flicker(ann_a)
    flicker_b = compute_file_flicker(ann_b)

    return {
        "file_a": Path(ann_a.path).name,
        "file_b": Path(ann_b.path).name,
        "overall_precision": round(overall_prec, 4),
        "overall_recall": round(overall_rec, 4),
        "overall_f1": round(overall_f1, 4),
        "per_class": per_class,
        "polyline_mean_dev_px": overall_poly_mean,
        "polyline_pct_within_5px": overall_poly_pct5,
        "per_polyline_class": polyline_summary,
        "mean_kappa": mean_kappa,
        "per_attribute_kappa": kappa_summary,
        "id_switches": id_switches,
        "flicker_a": flicker_a,
        "flicker_b": flicker_b,
    }


def evaluate_files(
    xml_paths: list[str | Path],
    iou_thresh: float = 0.5,
    polyline_match_px: float = 15.0,
) -> dict:
    """Evaluate all pairwise combinations across >= 2 CVAT Video 1.1 XML files."""
    if len(xml_paths) < 2:
        raise ValueError("Cần ít nhất 2 file XML để tính đồng thuận (IAA).")

    parsed = [parse_cvat_video_xml(p) for p in xml_paths]
    pair_results = [
        compare_pair(a, b, iou_thresh=iou_thresh, polyline_match_px=polyline_match_px)
        for a, b in itertools.combinations(parsed, 2)
    ]

    mean_f1 = round(sum(r["overall_f1"] for r in pair_results) / len(pair_results), 4)
    kappas = [r["mean_kappa"] for r in pair_results if r["mean_kappa"] is not None]
    mean_kappa = round(sum(kappas) / len(kappas), 4) if kappas else None
    poly_devs = [r["polyline_mean_dev_px"] for r in pair_results if r["polyline_mean_dev_px"] is not None]
    mean_poly = round(sum(poly_devs) / len(poly_devs), 2) if poly_devs else None
    total_id_switches = sum(r["id_switches"] for r in pair_results)

    file_flickers = {Path(ann.path).name: compute_file_flicker(ann) for ann in parsed}

    # Collect lowest-agreement diagnostics (top 3)
    issues: list[tuple[float, str]] = []
    for r in pair_results:
        pair_name = f"{r['file_a']} vs {r['file_b']}"
        for label, stats in r["per_class"].items():
            issues.append((float(stats["f1"]), f"Lớp `{label}` ({pair_name}): F1 = {stats['f1']:.2f}"))
        for attr_key, kstats in r["per_attribute_kappa"].items():
            if kstats["kappa"] is not None:
                issues.append(
                    (float(kstats["kappa"]), f"Thuộc tính `{attr_key}` ({pair_name}): kappa = {kstats['kappa']:.2f}")
                )
        for label, pstats in r["per_polyline_class"].items():
            if pstats["mean_dev_px"] > 5.0:
                issues.append(
                    (
                        max(0.0, 1.0 - pstats["mean_dev_px"] / 20.0),
                        f"Polyline `{label}` ({pair_name}): lệch TB = {pstats['mean_dev_px']:.2f} px (> 5 px)",
                    )
                )
    issues.sort(key=lambda x: x[0])
    lowest_3 = [msg for _, msg in issues[:3]]

    return {
        "files": [Path(p).name for p in xml_paths],
        "iou_threshold": iou_thresh,
        "polyline_match_px": polyline_match_px,
        "summary": {
            "mean_f1": mean_f1,
            "mean_kappa": mean_kappa,
            "mean_polyline_dev_px": mean_poly,
            "total_id_switches": total_id_switches,
        },
        "file_flickers": file_flickers,
        "pairs": pair_results,
        "lowest_agreement_top3": lowest_3,
    }


def format_markdown(report: dict) -> str:
    """Format IAA report as Markdown tables."""
    s = report["summary"]
    lines = [
        "# Báo cáo đồng thuận (IAA)",
        "",
        f"- **Files:** {', '.join(report['files'])}",
        f"- **Mean F1 (IoU ≥ {report['iou_threshold']}):** {s['mean_f1']:.4f}",
        f"- **Mean Cohen's kappa:** {s['mean_kappa']:.4f}" if s["mean_kappa"] is not None else "- **Mean Cohen's kappa:** N/A",
        f"- **Mean Polyline deviation:** {s['mean_polyline_dev_px']:.2f} px" if s["mean_polyline_dev_px"] is not None else "- **Mean Polyline deviation:** N/A",
        f"- **Total ID switches:** {s['total_id_switches']}",
        "",
        "## Chi tiết từng cặp",
        "",
        "| Cặp file | F1 | Kappa | Polyline TB (px) | ID switches |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for r in report["pairs"]:
        k_str = f"{r['mean_kappa']:.4f}" if r["mean_kappa"] is not None else "N/A"
        p_str = f"{r['polyline_mean_dev_px']:.2f}" if r["polyline_mean_dev_px"] is not None else "N/A"
        lines.append(f"| {r['file_a']} vs {r['file_b']} | {r['overall_f1']:.4f} | {k_str} | {p_str} | {r['id_switches']} |")

    lines.extend(["", "## Flicker theo từng file", "", "| File | Flickers | Adjacent pairs | Flicker rate |", "| :--- | ---: | ---: | ---: |"])
    for fname, fl in report["file_flickers"].items():
        lines.append(f"| {fname} | {fl['flickers']} | {fl['adjacent_pairs']} | {fl['flicker_rate']:.4f} |")

    if report["lowest_agreement_top3"]:
        lines.extend(["", "## 3 điểm đồng thuận thấp nhất (đầu vào Triage)"])
        for item in report["lowest_agreement_top3"]:
            lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Đo đồng thuận video IAA từ các file CVAT Video 1.1 XML.")
    parser.add_argument("xmls", nargs="+", help="Từ 2 file CVAT XML trở lên (cùng overlap clip).")
    parser.add_argument("--iou", type=float, default=0.5, help="Ngưỡng IoU cho box/polygon (mặc định: 0.5).")
    parser.add_argument("--polyline-match-px", type=float, default=15.0, help="Ngưỡng lệch tối đa (px) để khớp polyline (mặc định: 15.0).")
    parser.add_argument("--json", dest="json_out", help="Đường dẫn lưu báo cáo JSON.")
    parser.add_argument("--md", dest="md_out", help="Đường dẫn lưu báo cáo Markdown.")
    args = parser.parse_args(argv)

    if len(args.xmls) < 2:
        parser.error("Cần ít nhất 2 file XML để so sánh đồng thuận.")

    report = evaluate_files(args.xmls, iou_thresh=args.iou, polyline_match_px=args.polyline_match_px)
    md_text = format_markdown(report)
    print(md_text)

    if args.md_out:
        Path(args.md_out).write_text(md_text, encoding="utf-8")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
