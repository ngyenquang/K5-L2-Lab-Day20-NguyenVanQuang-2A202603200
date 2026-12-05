#!/usr/bin/env python3
"""QC Track & Sheet Checker for Lab Day 20 (CVAT Video 1.1 XML + qc2_sheet.csv).

Pure Python stdlib implementation. Checks:
  - QCV-21: Frame gaps within active tracks (or outside=1 -> outside=0 re-entry in sparse-keyframe XMLs)
  - QCV-22: Large center-point teleports between consecutive frames
  - QCV-23: Abrupt vertex-count jitter on polygon/polyline tracks
  - QCV-24: Stray 1-frame visible tracks (major) & short 2-frame tracks (minor)
  - Geometry: Box smaller than 12x12 px
  - Do-Not-Label capo/dashboard boundary: c06 (y > 535), c08 (y > 670)
  - Optional --qc <csv>: Evaluates qc2_sheet.csv against Release/Hold/Rework rules.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CAPO_Y_LIMITS = {
    "c06": 535.0,
    "c08": 670.0,
}

TELEPORT_THRESHOLD_PX = 80.0
VERTEX_JITTER_THRESHOLD = 3
MIN_BOX_SIZE_PX = 12.0


@dataclass
class ShapeSample:
    frame: int
    kind: str  # box | polygon | polyline
    outside: bool
    keyframe: str
    has_keyframe: bool
    cx: float
    cy: float
    max_y: float
    width: float
    height: float
    vertex_count: int


@dataclass
class Finding:
    file_name: str
    clip_id: str
    track_id: str
    label: str
    frame: str
    code: str
    severity: str
    detail: str


def infer_clip_id(file_name: str) -> str:
    match = re.search(r"(c\d{2})", file_name.lower())
    return match.group(1) if match else "unknown"


def parse_points(points_str: str) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for pair in points_str.strip().split(";"):
        pair = pair.strip()
        if not pair:
            continue
        x_s, y_s = pair.split(",", 1)
        pts.append((float(x_s), float(y_s)))
    return pts


def parse_shape(elem: ET.Element) -> ShapeSample | None:
    kind = elem.tag
    if kind not in {"box", "polygon", "polyline"}:
        return None
    frame = int(elem.attrib["frame"])
    outside = elem.attrib.get("outside", "0") == "1"
    has_keyframe = "keyframe" in elem.attrib
    keyframe = elem.attrib.get("keyframe", "1")

    if kind == "box":
        xtl = float(elem.attrib["xtl"])
        ytl = float(elem.attrib["ytl"])
        xbr = float(elem.attrib["xbr"])
        ybr = float(elem.attrib["ybr"])
        w = max(0.0, xbr - xtl)
        h = max(0.0, ybr - ytl)
        return ShapeSample(
            frame=frame,
            kind=kind,
            outside=outside,
            keyframe=keyframe,
            has_keyframe=has_keyframe,
            cx=(xtl + xbr) / 2.0,
            cy=(ytl + ybr) / 2.0,
            max_y=ybr,
            width=w,
            height=h,
            vertex_count=4,
        )

    pts = parse_points(elem.attrib.get("points", ""))
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return ShapeSample(
        frame=frame,
        kind=kind,
        outside=outside,
        keyframe=keyframe,
        has_keyframe=has_keyframe,
        cx=sum(xs) / len(xs),
        cy=sum(ys) / len(ys),
        max_y=max(ys),
        width=max(xs) - min(xs),
        height=max(ys) - min(ys),
        vertex_count=len(pts),
    )


def check_xml_file(xml_path: Path) -> tuple[int, int, bool, list[Finding]]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    clip_id = infer_clip_id(xml_path.name)
    capo_limit = CAPO_Y_LIMITS.get(clip_id)

    tracks = root.findall("track")
    parsed_tracks: list[tuple[str, str, list[ShapeSample]]] = []
    all_samples: list[ShapeSample] = []

    for track in tracks:
        track_id = track.attrib.get("id", "?")
        label = track.attrib.get("label", "?")
        samples: list[ShapeSample] = []
        for child in track:
            parsed = parse_shape(child)
            if parsed is not None:
                samples.append(parsed)
                all_samples.append(parsed)
        samples.sort(key=lambda s: s.frame)
        parsed_tracks.append((track_id, label, samples))

    is_sparse_keyframe = any(s.has_keyframe for s in all_samples) and not any(
        s.keyframe == "0" for s in all_samples
    )

    total_shapes = len(all_samples)
    findings: list[Finding] = []

    for track_id, label, samples in parsed_tracks:
        visible = [s for s in samples if not s.outside]

        if len(visible) == 1:
            s = visible[0]
            findings.append(
                Finding(
                    file_name=xml_path.name,
                    clip_id=clip_id,
                    track_id=f"t{track_id}",
                    label=label,
                    frame=f"f{s.frame:02d}",
                    code="QCV-24",
                    severity="major",
                    detail="Stray 1-frame visible track",
                )
            )
        elif len(visible) == 2:
            findings.append(
                Finding(
                    file_name=xml_path.name,
                    clip_id=clip_id,
                    track_id=f"t{track_id}",
                    label=label,
                    frame=f"f{visible[0].frame:02d}..f{visible[1].frame:02d}",
                    code="QCV-24",
                    severity="minor",
                    detail="Short 2-frame visible track (verify on CVAT)",
                )
            )

        for s in visible:
            if s.kind == "box" and (s.width < MIN_BOX_SIZE_PX or s.height < MIN_BOX_SIZE_PX):
                findings.append(
                    Finding(
                        file_name=xml_path.name,
                        clip_id=clip_id,
                        track_id=f"t{track_id}",
                        label=label,
                        frame=f"f{s.frame:02d}",
                        code="QC1-04",
                        severity="minor",
                        detail=f"Box too small ({s.width:.1f}x{s.height:.1f} < 12x12)",
                    )
                )
            if capo_limit is not None and label == "drivable" and s.max_y > capo_limit:
                findings.append(
                    Finding(
                        file_name=xml_path.name,
                        clip_id=clip_id,
                        track_id=f"t{track_id}",
                        label=label,
                        frame=f"f{s.frame:02d}",
                        code="QC2-14",
                        severity="minor",
                        detail=f"drivable max_y={s.max_y:.1f} exceeds {clip_id} limit {capo_limit:.0f}",
                    )
                )

        if is_sparse_keyframe:
            saw_visible = False
            went_outside_after_visible = False
            outside_frame = -1
            for s in samples:
                if not s.outside:
                    if went_outside_after_visible:
                        findings.append(
                            Finding(
                                file_name=xml_path.name,
                                clip_id=clip_id,
                                track_id=f"t{track_id}",
                                label=label,
                                frame=f"f{outside_frame:02d}->f{s.frame:02d}",
                                code="QCV-21",
                                severity="major",
                                detail="Track went outside=1 and reappeared later",
                            )
                        )
                        went_outside_after_visible = False
                    saw_visible = True
                elif saw_visible:
                    went_outside_after_visible = True
                    outside_frame = s.frame

        for prev, curr in zip(visible, visible[1:]):
            frame_gap = curr.frame - prev.frame
            if not is_sparse_keyframe and frame_gap > 1:
                findings.append(
                    Finding(
                        file_name=xml_path.name,
                        clip_id=clip_id,
                        track_id=f"t{track_id}",
                        label=label,
                        frame=f"f{prev.frame:02d}->f{curr.frame:02d}",
                        code="QCV-21",
                        severity="major",
                        detail=f"Frame gap of {frame_gap - 1} frame(s) inside visible track",
                    )
                )

            shift = math.hypot(curr.cx - prev.cx, curr.cy - prev.cy)
            if frame_gap == 1 and shift > TELEPORT_THRESHOLD_PX:
                findings.append(
                    Finding(
                        file_name=xml_path.name,
                        clip_id=clip_id,
                        track_id=f"t{track_id}",
                        label=label,
                        frame=f"f{prev.frame:02d}->f{curr.frame:02d}",
                        code="QCV-22",
                        severity="major",
                        detail=f"Center jump {shift:.1f}px (> {TELEPORT_THRESHOLD_PX:.0f}px)",
                    )
                )

            if curr.kind in {"polygon", "polyline"} and prev.kind == curr.kind:
                dv = abs(curr.vertex_count - prev.vertex_count)
                if dv >= VERTEX_JITTER_THRESHOLD:
                    findings.append(
                        Finding(
                            file_name=xml_path.name,
                            clip_id=clip_id,
                            track_id=f"t{track_id}",
                            label=label,
                            frame=f"f{prev.frame:02d}->f{curr.frame:02d}",
                            code="QCV-23",
                            severity="minor",
                            detail=f"Vertex count jitter {prev.vertex_count}->{curr.vertex_count}",
                        )
                    )

    return len(tracks), total_shapes, is_sparse_keyframe, findings


def evaluate_qc_sheet(csv_path: Path) -> dict[str, object]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    total = len(rows)
    passed = 0
    failed = 0
    critical = 0
    major = 0
    minor = 0
    open_items = 0

    for row in rows:
        status = (row.get("status") or "").strip().lower()
        sev = (row.get("severity") or "").strip().lower()
        res = (row.get("resolution") or "").strip().lower()

        if status == "pass":
            passed += 1
        elif status == "fail":
            failed += 1

        if sev in {"critical", "nghiêm trọng", "nghiem trong"}:
            critical += 1
        elif sev in {"major", "chính", "chinh"}:
            major += 1
        elif sev in {"minor", "nhẹ", "nhe"}:
            minor += 1

        if res in {"open", "chờ", "cho"}:
            open_items += 1

    major_rate = (major / total) if total > 0 else 0.0
    if total < 60:
        decision = "NEED_MORE_SAMPLES / Hold" if open_items > 0 else "NEED_MORE_SAMPLES"
    elif critical >= 1 or major_rate > 0.05:
        decision = "Rework"
    elif open_items > 0:
        decision = "Hold"
    else:
        decision = "Release"

    return {
        "total": total,
        "pass": passed,
        "fail": failed,
        "critical": critical,
        "major": major,
        "minor": minor,
        "major_rate_pct": major_rate * 100.0,
        "open": open_items,
        "decision": decision,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check CVAT Video XML tracks and QC2 sheet.")
    parser.add_argument("xml_files", nargs="+", help="Paths to CVAT Video 1.1 XML files")
    parser.add_argument("--qc", type=Path, default=None, help="Optional path to qc2_sheet.csv")
    args = parser.parse_args()

    print("=== XML Track QA Summary ===")
    all_findings: list[Finding] = []
    for raw_path in args.xml_files:
        path = Path(raw_path)
        if not path.exists():
            print(f"[ERROR] File not found: {path}")
            return 1
        n_tracks, n_shapes, is_sparse, findings = check_xml_file(path)
        all_findings.extend(findings)
        mode_tag = " [sparse-keyframes]" if is_sparse else ""
        print(
            f"- {path.name}{mode_tag}: {n_tracks} tracks, {n_shapes} shapes, "
            f"{len(findings)} alert(s)"
        )
        for item in findings:
            print(
                f"    [{item.severity.upper()}] {item.code} | {item.track_id} ({item.label}) "
                f"@ {item.frame}: {item.detail}"
            )

    print(f"Total XML alerts: {len(all_findings)}")

    if args.qc is not None:
        if not args.qc.exists():
            print(f"[ERROR] QC sheet not found: {args.qc}")
            return 1
        summary = evaluate_qc_sheet(args.qc)
        print("\n=== QC2 Sheet Summary ===")
        print(
            f"Samples: {summary['total']} (Pass: {summary['pass']}, Fail: {summary['fail']}) | "
            f"Critical: {summary['critical']}, Major: {summary['major']} "
            f"({summary['major_rate_pct']:.1f}%), Minor: {summary['minor']}, Open: {summary['open']}"
        )
        print(f"Decision: {summary['decision']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
