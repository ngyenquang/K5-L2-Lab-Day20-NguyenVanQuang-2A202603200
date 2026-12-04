"""Compare annotator exports against team-gold XML and compute Release/Hold/Rework decision from QC2 sheet."""

from __future__ import annotations

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cvat_xml import parse_cvat_video_xml  # noqa: E402
from iaa_video import compare_pair  # noqa: E402


def _normalize_severity(raw: str) -> str:
    val = (raw or "").strip().lower()
    if val in {"nặng", "nang", "critical", "crit", "high"}:
        return "critical"
    if val in {"chính", "chinh", "major", "med", "medium"}:
        return "major"
    if val in {"nhẹ", "nhe", "minor", "low"}:
        return "minor"
    return "ok"


def parse_qc2_csv(qc_path: str | Path) -> dict:
    """Parse QC2 CSV and summarize sample counts and severities."""
    total_samples = 0
    critical_count = 0
    major_count = 0
    minor_count = 0
    open_ambiguous = 0

    with Path(qc_path).open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Skip completely blank rows
            if not any((v or "").strip() for v in row.values()):
                continue
            total_samples += 1
            sev = _normalize_severity(row.get("severity", ""))
            if sev == "critical":
                critical_count += 1
            elif sev == "major":
                major_count += 1
            elif sev == "minor":
                minor_count += 1

            status = (row.get("status", "") or "").strip().lower()
            if status in {"hold", "pending", "open", "need info", "need_info"}:
                open_ambiguous += 1

    return {
        "total_samples": total_samples,
        "critical_count": critical_count,
        "major_count": major_count,
        "minor_count": minor_count,
        "major_rate": round(major_count / total_samples, 4) if total_samples > 0 else 0.0,
        "open_ambiguous": open_ambiguous,
    }


def decide_release(qc_summary: dict, hold_open_ec: int = 0) -> tuple[str, str]:
    """Apply Day 20 Release / Hold / Rework decision rules."""
    total = qc_summary["total_samples"]
    crit = qc_summary["critical_count"]
    major = qc_summary["major_count"]
    open_ec = qc_summary.get("open_ambiguous", 0) + max(0, hold_open_ec)

    if total < 60:
        return ("NEED_MORE_SAMPLES", f"Mẫu kiểm mới có {total} nhãn (< 60 nhãn yêu cầu).")
    if crit >= 1:
        return ("Rework", f"Có {crit} lỗi nặng (>= 1 lỗi nặng -> Rework).")
    if (major / total) > 0.05:
        return ("Rework", f"Tỉ lệ lỗi chính {major}/{total} ({major/total*100:.1f}% > 5% -> Rework).")
    if open_ec > 0:
        return ("Hold", f"Còn {open_ec} ca mơ hồ chờ quyết định / duyệt form.")
    return ("Release", f"Đạt chuẩn QA ({total} nhãn, 0 lỗi nặng, lỗi chính {major/total*100:.1f}% <= 5%).")


def evaluate_gold_and_qa(
    gold_path: str | Path,
    annotator_paths: list[str | Path] | None = None,
    qc_path: str | Path | None = None,
    hold_open_ec: int = 0,
    iou_thresh: float = 0.5,
    polyline_match_px: float = 15.0,
    team: str = "Nhóm ...",
    guideline: str = "v1",
) -> dict:
    """Compare annotators against team-gold and compute QA release decision."""
    gold_ann = parse_cvat_video_xml(gold_path)
    annotator_results: list[dict] = []

    for p in annotator_paths or []:
        ann = parse_cvat_video_xml(p)
        res = compare_pair(
            gold_ann,
            ann,
            iou_thresh=iou_thresh,
            polyline_match_px=polyline_match_px,
        )
        annotator_results.append(res)

    qc_summary = parse_qc2_csv(qc_path) if qc_path else None
    decision = None
    reason = None
    if qc_summary is not None:
        decision, reason = decide_release(qc_summary, hold_open_ec=hold_open_ec)

    mean_f1 = (
        round(sum(r["overall_f1"] for r in annotator_results) / len(annotator_results), 4)
        if annotator_results
        else None
    )
    kappas = [r["mean_kappa"] for r in annotator_results if r["mean_kappa"] is not None]
    mean_kappa = round(sum(kappas) / len(kappas), 4) if kappas else None
    total_id_sw = sum(r["id_switches"] for r in annotator_results) if annotator_results else 0

    memo_lines = [
        f"Nhóm: {team}   Guideline: {guideline}   Ngày: {date.today().isoformat()}",
    ]
    if qc_summary is not None:
        memo_lines.append(
            f"Mẫu kiểm: {qc_summary['total_samples']} nhãn (>= 60) · "
            f"lỗi nặng: {qc_summary['critical_count']} · "
            f"lỗi chính: {qc_summary['major_rate']*100:.1f}% · "
            f"lỗi nhẹ: {qc_summary['minor_count']}"
        )
    else:
        memo_lines.append("Mẫu kiểm: (chưa cung cấp --qc)")

    f1_txt = f"{mean_f1:.4f}" if mean_f1 is not None else "N/A"
    kap_txt = f"{mean_kappa:.4f}" if mean_kappa is not None else "N/A"
    memo_lines.append(f"Đối chiếu team-gold: F1 {f1_txt}, kappa {kap_txt}, ID switch {total_id_sw}")
    memo_lines.append(f"Quyết định: {decision or 'N/A'} — lý do: {reason or 'Chưa có bảng QC'}")
    memo_lines.append("Rủi ro còn lại: ...")

    return {
        "gold_file": Path(gold_path).name,
        "annotators": annotator_results,
        "summary_vs_gold": {
            "mean_f1": mean_f1,
            "mean_kappa": mean_kappa,
            "total_id_switches": total_id_sw,
        },
        "qc_summary": qc_summary,
        "decision": decision,
        "decision_reason": reason,
        "memo": "\n".join(memo_lines),
    }


def format_markdown(report: dict) -> str:
    lines = [f"# Đối chiếu Team-Gold & Quyết định QA ({report['gold_file']})", ""]
    if report["annotators"]:
        lines.extend(["## Kết quả từng annotator so với Team-Gold", "", "| File | F1 | Kappa | Polyline TB (px) | ID switches |", "| :--- | ---: | ---: | ---: | ---: |"])
        for r in report["annotators"]:
            k_str = f"{r['mean_kappa']:.4f}" if r["mean_kappa"] is not None else "N/A"
            p_str = f"{r['polyline_mean_dev_px']:.2f}" if r["polyline_mean_dev_px"] is not None else "N/A"
            lines.append(f"| {r['file_b']} | {r['overall_f1']:.4f} | {k_str} | {p_str} | {r['id_switches']} |")
        lines.append("")

    if report["qc_summary"]:
        q = report["qc_summary"]
        lines.extend([
            "## Tổng hợp Phiếu QC 2",
            f"- Tổng mẫu kiểm: **{q['total_samples']}**",
            f"- Lỗi nặng: **{q['critical_count']}** | Lỗi chính: **{q['major_count']}** ({q['major_rate']*100:.1f}%) | Lỗi nhẹ: **{q['minor_count']}**",
            f"- Ca mơ hồ đang mở: **{q['open_ambiguous']}**",
            f"- **Quyết định:** `{report['decision']}` — {report['decision_reason']}",
            "",
        ])

    lines.extend(["## Memo quyết định (5 dòng)", "", "```text", report["memo"], "```"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="So sánh annotator với team-gold và áp luật Release/Hold/Rework.")
    parser.add_argument("--gold", required=True, help="File CVAT XML team-gold.")
    parser.add_argument("--annotators", nargs="*", default=[], help="Các file CVAT XML của annotator.")
    parser.add_argument("--qc", dest="qc_csv", help="File CSV Phiếu QC 2 mở rộng.")
    parser.add_argument("--hold-open-ec", type=int, default=0, help="Số ca mơ hồ đang chờ duyệt form ngoài bảng QC.")
    parser.add_argument("--iou", type=float, default=0.5, help="Ngưỡng IoU (mặc định: 0.5).")
    parser.add_argument("--polyline-match-px", type=float, default=15.0, help="Ngưỡng px khớp polyline (mặc định: 15.0).")
    parser.add_argument("--team", default="Nhóm ...", help="Tên nhóm ghi vào memo.")
    parser.add_argument("--guideline", default="v1", help="Phiên bản guideline ghi vào memo.")
    parser.add_argument("--json", dest="json_out", help="Lưu báo cáo JSON.")
    parser.add_argument("--md", dest="md_out", help="Lưu báo cáo Markdown.")
    args = parser.parse_args(argv)

    report = evaluate_gold_and_qa(
        gold_path=args.gold,
        annotator_paths=args.annotators,
        qc_path=args.qc_csv,
        hold_open_ec=args.hold_open_ec,
        iou_thresh=args.iou,
        polyline_match_px=args.polyline_match_px,
        team=args.team,
        guideline=args.guideline,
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
