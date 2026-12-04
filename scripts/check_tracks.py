"""Automated partial checks for video QC codes QCV-21 through QCV-24 on CVAT Video 1.1 XML."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cvat_xml import (  # noqa: E402
    box_iou,
    count_attribute_flickers,
    parse_cvat_video_xml,
    polygon_iou,
    polyline_or_polygon_jump,
    polyline_row_deviation,
)


@dataclass
class QCFinding:
    qc_code: str
    severity: str
    track_id: str
    label: str
    frames: str
    detail: str


def check_annotation_tracks(
    xml_path: str | Path,
    jump_px: float = 10.0,
    gap_frames: int = 5,
) -> dict:
    """Run automated QCV-21..24 checks on a single CVAT Video 1.1 XML file."""
    ann = parse_cvat_video_xml(xml_path)
    findings: list[QCFinding] = []

    all_active_frames = ann.active_frames
    min_clip_frame = all_active_frames[0] if all_active_frames else 0
    max_clip_frame = all_active_frames[-1] if all_active_frames else 0

    sorted_tracks = sorted(ann.tracks.values(), key=lambda t: (t.label, t.track_id))

    for track in sorted_tracks:
        active = track.active_shapes
        if not active:
            continue

        # QCV-24: simultaneous occluded=1 and outside=1
        for sh in track.shapes:
            if sh.occluded and sh.outside:
                findings.append(
                    QCFinding(
                        qc_code="QCV-24",
                        severity="chính",
                        track_id=track.track_id,
                        label=track.label,
                        frames=str(sh.frame),
                        detail="occluded=1 và outside=1 đồng thời trên cùng frame.",
                    )
                )

        # QCV-24: single-frame stray track not on clip boundary
        if len(active) == 1:
            f = active[0].frame
            if f != min_clip_frame and f != max_clip_frame:
                findings.append(
                    QCFinding(
                        qc_code="QCV-24",
                        severity="chính",
                        track_id=track.track_id,
                        label=track.label,
                        frames=str(f),
                        detail="Track chỉ xuất hiện 1 frame ở giữa clip (nghi lỗi vòng đời/nhiễu).",
                    )
                )

        # QCV-22: attribute flicker
        attr_names: set[str] = set()
        for sh in active:
            attr_names.update(sh.attrs.keys())
        for attr_name in sorted(attr_names):
            values = [sh.attrs.get(attr_name, "") for sh in active]
            flickers, transitions = count_attribute_flickers(values)
            if flickers > 0:
                findings.append(
                    QCFinding(
                        qc_code="QCV-22",
                        severity="chính",
                        track_id=track.track_id,
                        label=track.label,
                        frames=f"{active[0].frame}-{active[-1].frame}",
                        detail=f"Thuộc tính '{attr_name}' nhấp nháy {flickers} lần (tổng {transitions} lần đổi).",
                    )
                )

        # Frame-to-frame checks within track
        for idx in range(1, len(active)):
            prev_s = active[idx - 1]
            curr_s = active[idx]
            frame_diff = curr_s.frame - prev_s.frame

            # QCV-24: internal frame gap > 1 without occluded flag
            if frame_diff > 1 and not prev_s.occluded and not curr_s.occluded:
                findings.append(
                    QCFinding(
                        qc_code="QCV-24",
                        severity="chính",
                        track_id=track.track_id,
                        label=track.label,
                        frames=f"{prev_s.frame}->{curr_s.frame}",
                        detail=f"Track bị ngắt quãng {frame_diff} frame nhưng không đánh dấu occluded=1.",
                    )
                )

            if frame_diff == 1:
                # QCV-21: sudden teleport (IoU == 0) on box/polygon
                if prev_s.shape_type == "box" and curr_s.shape_type == "box":
                    if box_iou(prev_s.coords, curr_s.coords) == 0.0:
                        findings.append(
                            QCFinding(
                                qc_code="QCV-21",
                                severity="chính",
                                track_id=track.track_id,
                                label=track.label,
                                frames=f"{prev_s.frame}->{curr_s.frame}",
                                detail="Box nhảy vị trí (IoU = 0) giữa 2 frame liên tiếp (nghi gộp nhầm 2 vật thể).",
                            )
                        )
                elif prev_s.shape_type == "polygon" and curr_s.shape_type == "polygon":
                    if polygon_iou(prev_s.coords, curr_s.coords) == 0.0:
                        findings.append(
                            QCFinding(
                                qc_code="QCV-21",
                                severity="chính",
                                track_id=track.track_id,
                                label=track.label,
                                frames=f"{prev_s.frame}->{curr_s.frame}",
                                detail="Polygon nhảy vị trí (IoU = 0) giữa 2 frame liên tiếp.",
                            )
                        )

                # QCV-23: polyline / polygon geometry jitter > jump_px
                if prev_s.shape_type in {"polyline", "polygon"} and curr_s.shape_type == prev_s.shape_type:
                    jump = polyline_or_polygon_jump(prev_s, curr_s)
                    if jump > jump_px:
                        findings.append(
                            QCFinding(
                                qc_code="QCV-23",
                                severity="nhẹ",
                                track_id=track.track_id,
                                label=track.label,
                                frames=f"{prev_s.frame}->{curr_s.frame}",
                                detail=f"Hình học giật {jump:.1f} px (> {jump_px:.1f} px) giữa 2 frame liên tiếp.",
                            )
                        )

    # QCV-21: potential split track (ID switch) across two tracks of same label with small gap
    tracks_by_label: dict[str, list] = {}
    for track in sorted_tracks:
        if track.active_shapes:
            tracks_by_label.setdefault(track.label, []).append(track)

    for label, tlist in tracks_by_label.items():
        for i in range(len(tlist)):
            ta = tlist[i]
            end_a = ta.active_shapes[-1]
            for j in range(len(tlist)):
                if i == j:
                    continue
                tb = tlist[j]
                start_b = tb.active_shapes[0]
                gap = start_b.frame - end_a.frame
                if 0 < gap <= gap_frames and end_a.shape_type == start_b.shape_type:
                    close = False
                    if end_a.shape_type == "box":
                        close = box_iou(end_a.coords, start_b.coords) >= 0.3
                    elif end_a.shape_type == "polygon":
                        close = polygon_iou(end_a.coords, start_b.coords) >= 0.3
                    elif end_a.shape_type == "polyline":
                        dev = polyline_row_deviation(end_a.coords, start_b.coords)
                        close = dev is not None and dev <= 20.0
                    if close:
                        findings.append(
                            QCFinding(
                                qc_code="QCV-21",
                                severity="chính",
                                track_id=f"{ta.track_id}->{tb.track_id}",
                                label=label,
                                frames=f"{end_a.frame}->{start_b.frame}",
                                detail=f"Nghi ID switch: track {ta.track_id} kết thúc rồi track {tb.track_id} nối ngay sau {gap} frame.",
                            )
                        )

    counts_by_code = {"QCV-21": 0, "QCV-22": 0, "QCV-23": 0, "QCV-24": 0}
    for f in findings:
        counts_by_code[f.qc_code] = counts_by_code.get(f.qc_code, 0) + 1

    return {
        "file": Path(xml_path).name,
        "total_tracks": len(ann.tracks),
        "total_findings": len(findings),
        "counts_by_code": counts_by_code,
        "findings": [asdict(f) for f in findings],
    }


def format_report(report: dict) -> str:
    lines = [
        f"# Kiểm tra tự động QCV-21..24: {report['file']}",
        f"- **Tổng track:** {report['total_tracks']}",
        f"- **Tổng cảnh báo:** {report['total_findings']} "
        f"(QCV-21: {report['counts_by_code']['QCV-21']}, "
        f"QCV-22: {report['counts_by_code']['QCV-22']}, "
        f"QCV-23: {report['counts_by_code']['QCV-23']}, "
        f"QCV-24: {report['counts_by_code']['QCV-24']})",
        "",
    ]
    if report["findings"]:
        lines.extend(["| Mã QC | Mức | Track | Lớp | Frame | Chi tiết |", "| :--- | :--- | :--- | :--- | :--- | :--- |"])
        for f in report["findings"]:
            lines.append(f"| {f['qc_code']} | {f['severity']} | {f['track_id']} | {f['label']} | {f['frames']} | {f['detail']} |")
    else:
        lines.append("Không phát hiện lỗi tự động QCV-21..24.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Kiểm tra tự động QCV-21..24 trên file CVAT Video 1.1 XML.")
    parser.add_argument("xml", help="Đường dẫn file CVAT Video 1.1 XML.")
    parser.add_argument("--jump-px", type=float, default=10.0, help="Ngưỡng giật hình học QCV-23 (px, mặc định: 10.0).")
    parser.add_argument("--gap-frames", type=int, default=5, help="Số frame tối đa để nghi ID switch giữa 2 track (mặc định: 5).")
    parser.add_argument("--json", dest="json_out", help="Lưu kết quả JSON.")
    parser.add_argument("--strict", action="store_true", help="Trả về exit code 1 nếu có cảnh báo.")
    args = parser.parse_args(argv)

    report = check_annotation_tracks(args.xml, jump_px=args.jump_px, gap_frames=args.gap_frames)
    print(format_report(report))

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.strict and report["total_findings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
