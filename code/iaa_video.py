"""Đo mức đồng thuận giữa các annotator cho nhãn video CVAT for video 1.1 (.xml).

Hỗ trợ đầy đủ các chỉ số của Lab Day 20 (Road/SVM):
- F1-score theo lớp (box / polygon theo IoU >= 0.5; polyline theo khoảng cách trung bình <= ngưỡng khớp)
- Độ lệch đường vạch (px) cho polyline (đạt chuẩn khi <= 5 px theo quy ước Day 11)
- Cohen's kappa theo thuộc tính (màu đèn, kiểu/màu vạch, nhóm biển, occluded)
- ID switch (đổi ID giữa 2 annotator cho cùng vật thể + cảnh báo tự đổi ID trong 1 file)
- Flicker (thuộc tính nhảy quay lại giá trị cũ giữa các frame liền nhau trên cùng 1 track)
- Xuất danh sách các trường hợp bất đồng & top 3 chỗ đồng thuận thấp nhất

Chỉ dùng thư viện chuẩn Python (không cần pip install).

Cách dùng:
  1) Tự kiểm chứng công thức (unit test với các ví dụ tính tay):
     python3 code/iaa_video.py --selftest

  2) So sánh 2 file XML của 2 annotator trên 1 clip:
     python3 code/iaa_video.py pair cvat_export/v0/teamQ_c01_long.xml cvat_export/v0/teamQ_c01_hung.xml

  3) Chạy hàng loạt cho cả thư mục v0 (tự gom nhóm theo c01, c02, ...):
     python3 code/iaa_video.py batch cvat_export/v0 --out-csv cvat_export/disagreements_v0.csv

  4) So sánh v0 -> v1:
     python3 code/iaa_video.py compare cvat_export/v0 cvat_export/v1
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


Point = Tuple[float, float]


@dataclass
class Shape:
    frame: int
    track_id: str
    label: str
    shape_type: str  # "box", "polygon", "polyline", "points"
    points: List[Point]  # box: [(xtl,ytl),(xbr,ytl),(xbr,ybr),(xtl,ybr)]
    occluded: bool = False
    attrs: Dict[str, str] = field(default_factory=dict)

    def bbox(self) -> Tuple[float, float, float, float]:
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        return (min(xs), min(ys), max(xs), max(ys))


@dataclass
class AnnotationFile:
    path: Path
    annotator: str
    clip_id: str
    shapes: List[Shape]
    total_frames: int
    warnings: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 1. Đọc file CVAT for video 1.1 (.xml)
# ---------------------------------------------------------------------------

def _parse_points(points_str: str) -> List[Point]:
    pts: List[Point] = []
    for token in points_str.strip().split(";"):
        token = token.strip()
        if not token:
            continue
        x_str, y_str = token.split(",")
        pts.append((float(x_str), float(y_str)))
    return pts


def infer_clip_and_annotator(path: Path) -> Tuple[str, str]:
    """Suy ra (clip_id, annotator) từ tên file như teamQ_c01_hung.xml hoặc c01_ann2.xml."""
    stem = path.stem
    m = re.search(r"(?:^|_)(c\d{2})(?:_(.+))?$", stem, re.IGNORECASE)
    if m:
        clip_id = m.group(1).lower()
        ann = m.group(2) if m.group(2) else stem
        return clip_id, ann
    return "unknown", stem


def parse_cvat_xml(path: Path, clip_id: Optional[str] = None, annotator: Optional[str] = None) -> AnnotationFile:
    tree = ET.parse(path)
    root = tree.getroot()

    auto_clip, auto_ann = infer_clip_and_annotator(path)
    clip_id = clip_id or auto_clip
    annotator = annotator or auto_ann

    warnings: List[str] = []
    total_frames = 0
    size_el = root.find(".//meta/task/size")
    if size_el is not None and size_el.text and size_el.text.strip().isdigit():
        total_frames = int(size_el.text.strip())

    shapes: List[Shape] = []
    tracks = root.findall("track")
    if tracks:
        for tr in tracks:
            tid = tr.attrib.get("id", "")
            label = tr.attrib.get("label", "").strip()
            for child in tr:
                tag = child.tag.lower()
                if tag not in {"box", "polygon", "polyline", "points"}:
                    continue
                if child.attrib.get("outside", "0") == "1":
                    continue
                frame = int(child.attrib.get("frame", "0"))
                occluded = child.attrib.get("occluded", "0") == "1"
                if tag == "box":
                    xtl = float(child.attrib["xtl"])
                    ytl = float(child.attrib["ytl"])
                    xbr = float(child.attrib["xbr"])
                    ybr = float(child.attrib["ybr"])
                    pts = [(xtl, ytl), (xbr, ytl), (xbr, ybr), (xtl, ybr)]
                else:
                    pts = _parse_points(child.attrib.get("points", ""))
                if not pts:
                    continue
                attrs = {}
                for attr_el in child.findall("attribute"):
                    name = attr_el.attrib.get("name", "").strip()
                    val = (attr_el.text or "").strip()
                    if name:
                        attrs[name] = val
                shapes.append(Shape(
                    frame=frame,
                    track_id=tid,
                    label=label,
                    shape_type=tag,
                    points=pts,
                    occluded=occluded,
                    attrs=attrs,
                ))
                total_frames = max(total_frames, frame + 1)
    else:
        # Dự phòng nếu ai đó export nhầm CVAT for images 1.1 (<image> thay vì <track>)
        images = root.findall("image")
        if images:
            warnings.append("File dùng định dạng <image> (CVAT for images) thay vì <track> (CVAT for video 1.1): không đo được ID switch / flicker theo track.")
            auto_tid = 0
            for img in images:
                frame = int(img.attrib.get("id", "0"))
                for child in img:
                    tag = child.tag.lower()
                    if tag not in {"box", "polygon", "polyline", "points"}:
                        continue
                    label = child.attrib.get("label", "").strip()
                    occluded = child.attrib.get("occluded", "0") == "1"
                    if tag == "box":
                        xtl = float(child.attrib["xtl"])
                        ytl = float(child.attrib["ytl"])
                        xbr = float(child.attrib["xbr"])
                        ybr = float(child.attrib["ybr"])
                        pts = [(xtl, ytl), (xbr, ytl), (xbr, ybr), (xtl, ybr)]
                    else:
                        pts = _parse_points(child.attrib.get("points", ""))
                    if not pts:
                        continue
                    attrs = {
                        a.attrib.get("name", "").strip(): (a.text or "").strip()
                        for a in child.findall("attribute")
                        if a.attrib.get("name", "").strip()
                    }
                    auto_tid += 1
                    shapes.append(Shape(
                        frame=frame,
                        track_id=f"img_{auto_tid}",
                        label=label,
                        shape_type=tag,
                        points=pts,
                        occluded=occluded,
                        attrs=attrs,
                    ))
                total_frames = max(total_frames, frame + 1)

    return AnnotationFile(
        path=path,
        annotator=annotator,
        clip_id=clip_id,
        shapes=shapes,
        total_frames=total_frames,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------
# 2. Hình học: Box IoU, Polygon IoU (scanline), Polyline distance (px)
# ---------------------------------------------------------------------------

def box_iou(b1: Tuple[float, float, float, float], b2: Tuple[float, float, float, float]) -> float:
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter_w = max(0.0, x2 - x1)
    inter_h = max(0.0, y2 - y1)
    inter = inter_w * inter_h
    if inter <= 0.0:
        return 0.0
    area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0.0 else 0.0


def _scanline_intervals(poly: Sequence[Point], y: float) -> List[Tuple[float, float]]:
    """Các đoạn [x_start, x_end] nằm bên trong đa giác tại dòng ngang y (hỗ trợ cả đa giác lõm)."""
    xs: List[float] = []
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 <= y < y2) or (y2 <= y < y1):
            t = (y - y1) / (y2 - y1)
            xs.append(x1 + t * (x2 - x1))
    xs.sort()
    intervals: List[Tuple[float, float]] = []
    for i in range(0, len(xs) - 1, 2):
        if xs[i + 1] > xs[i]:
            intervals.append((xs[i], xs[i + 1]))
    return intervals


def _merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [intervals[0]]
    for s, e in intervals[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def _intervals_inter_len(a: List[Tuple[float, float]], b: List[Tuple[float, float]]) -> float:
    i = j = 0
    total = 0.0
    while i < len(a) and j < len(b):
        s = max(a[i][0], b[j][0])
        e = min(a[i][1], b[j][1])
        if e > s:
            total += e - s
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return total


def polygon_iou(poly1: Sequence[Point], poly2: Sequence[Point], samples: int = 200) -> float:
    """IoU giữa 2 đa giác bất kỳ (kể cả lõm) bằng tích phân scanline chính xác theo trục x."""
    if len(poly1) < 3 or len(poly2) < 3:
        return 0.0
    b1 = (min(p[0] for p in poly1), min(p[1] for p in poly1), max(p[0] for p in poly1), max(p[1] for p in poly1))
    b2 = (min(p[0] for p in poly2), min(p[1] for p in poly2), max(p[0] for p in poly2), max(p[1] for p in poly2))
    if b1[2] <= b2[0] or b2[2] <= b1[0] or b1[3] <= b2[1] or b2[3] <= b1[1]:
        return 0.0

    y_min = min(b1[1], b2[1])
    y_max = max(b1[3], b2[3])
    if y_max <= y_min:
        return 0.0

    step = (y_max - y_min) / samples
    inter_sum = 0.0
    union_sum = 0.0
    for k in range(samples):
        y = y_min + (k + 0.5) * step
        iv1 = _scanline_intervals(poly1, y)
        iv2 = _scanline_intervals(poly2, y)
        if not iv1 and not iv2:
            continue
        inter_len = _intervals_inter_len(iv1, iv2)
        union_iv = _merge_intervals(iv1 + iv2)
        union_len = sum(e - s for s, e in union_iv)
        inter_sum += inter_len
        union_sum += union_len
    return inter_sum / union_sum if union_sum > 0.0 else 0.0


def _point_to_segment_dist(p: Point, a: Point, b: Point) -> float:
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    if denom == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denom))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _resample_polyline(pts: Sequence[Point], num_samples: int = 50) -> List[Point]:
    if len(pts) <= 1:
        return list(pts)
    seg_lens = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total_len = sum(seg_lens)
    if total_len == 0.0:
        return [pts[0]]
    out: List[Point] = []
    targets = [total_len * k / (num_samples - 1) for k in range(num_samples)]
    seg_idx = 0
    acc = 0.0
    for target in targets:
        while seg_idx < len(seg_lens) - 1 and acc + seg_lens[seg_idx] < target:
            acc += seg_lens[seg_idx]
            seg_idx += 1
        sl = seg_lens[seg_idx]
        frac = 0.0 if sl == 0.0 else (target - acc) / sl
        x = pts[seg_idx][0] + frac * (pts[seg_idx + 1][0] - pts[seg_idx][0])
        y = pts[seg_idx][1] + frac * (pts[seg_idx + 1][1] - pts[seg_idx][1])
        out.append((x, y))
    return out


def _point_to_polyline_dist(p: Point, poly: Sequence[Point]) -> float:
    if len(poly) == 1:
        return math.hypot(p[0] - poly[0][0], p[1] - poly[0][1])
    return min(_point_to_segment_dist(p, poly[i], poly[i + 1]) for i in range(len(poly) - 1))


def polyline_mean_distance(p1: Sequence[Point], p2: Sequence[Point], num_samples: int = 50) -> float:
    """Khoảng cách trung bình đối xứng (px) giữa 2 polyline."""
    if not p1 or not p2:
        return float("inf")
    s1 = _resample_polyline(p1, num_samples)
    s2 = _resample_polyline(p2, num_samples)
    d12 = sum(_point_to_polyline_dist(p, p2) for p in s1) / len(s1)
    d21 = sum(_point_to_polyline_dist(p, p1) for p in s2) / len(s2)
    return 0.5 * (d12 + d21)


def shape_similarity(s1: Shape, s2: Shape, iou_thresh: float = 0.5, polyline_match_px: float = 20.0) -> Tuple[bool, float, str]:
    """Trả về (is_match, score_for_ranking, metric_kind).

    - box/polygon: so khớp theo IoU >= iou_thresh (score = IoU, càng cao càng tốt).
    - polyline: so khớp theo khoảng cách trung bình <= polyline_match_px (score = -dist_px, càng gần 0 càng tốt).
    """
    if s1.shape_type == "polyline" and s2.shape_type == "polyline":
        dist = polyline_mean_distance(s1.points, s2.points)
        return (dist <= polyline_match_px, -dist, "polyline_px")
    if s1.shape_type == "box" and s2.shape_type == "box":
        iou = box_iou(s1.bbox(), s2.bbox())
        return (iou >= iou_thresh, iou, "iou")
    if s1.shape_type in {"box", "polygon"} and s2.shape_type in {"box", "polygon"}:
        iou = polygon_iou(s1.points, s2.points)
        return (iou >= iou_thresh, iou, "iou")
    # Fallback nếu 2 annotator vẽ khác kiểu hình cho cùng 1 lớp (ví dụ 1 người box, 1 người polyline)
    iou = box_iou(s1.bbox(), s2.bbox())
    return (iou >= iou_thresh, iou, "bbox_fallback")


# ---------------------------------------------------------------------------
# 3. Các chỉ số IAA: F1, độ lệch vạch, Cohen's Kappa, ID switch, Flicker
# ---------------------------------------------------------------------------

def cohens_kappa(y1: Sequence[str], y2: Sequence[str]) -> Tuple[Optional[float], float, str]:
    """Tính Cohen's kappa. Trả về (kappa, observed_agreement, note)."""
    n = len(y1)
    if n == 0:
        return None, 0.0, "no_samples"
    agree = sum(1 for a, b in zip(y1, y2) if a == b)
    po = agree / n
    c1 = Counter(y1)
    c2 = Counter(y2)
    cats = set(c1.keys()) | set(c2.keys())
    pe = sum((c1[c] / n) * (c2[c] / n) for c in cats)
    if abs(1.0 - pe) < 1e-12:
        if abs(po - 1.0) < 1e-12:
            return 1.0, po, "constant_100pct"
        return 0.0, po, "degenerate"
    return (po - pe) / (1.0 - pe), po, "ok"


@dataclass
class FlickerEvent:
    annotator: str
    clip_id: str
    track_id: str
    label: str
    attr_name: str
    revisit_count: int
    total_changes: int
    sequence_summary: str


def analyze_flicker(ann: AnnotationFile) -> Tuple[int, int, List[FlickerEvent]]:
    """Đếm flicker trên từng track của 1 annotator.

    - revisit_count: số lần thuộc tính nhảy quay lại một giá trị đã từng xuất hiện trước đó
      trên cùng 1 track (ví dụ red -> green -> red = 1; red -> green -> red -> green = 2;
      đổi màu thật red -> yellow -> green = 0).
    - excess_transitions: tổng số lần đổi thuộc tính dư thừa trên các track có flicker.
    """
    by_track: Dict[Tuple[str, str], List[Shape]] = defaultdict(list)
    for s in ann.shapes:
        by_track[(s.track_id, s.label)].append(s)

    total_revisits = 0
    total_excess = 0
    events: List[FlickerEvent] = []

    for (tid, label), shapes in sorted(by_track.items()):
        shapes.sort(key=lambda s: s.frame)
        attr_names = sorted({k for s in shapes for k in s.attrs.keys()})
        for attr in attr_names:
            seq = [(s.frame, s.attrs[attr]) for s in shapes if attr in s.attrs]
            if len(seq) < 3:
                continue
            # Rút gọn chuỗi liên tiếp thành các run (start_frame, end_frame, val)
            runs: List[Tuple[int, int, str]] = []
            for fr, val in seq:
                if runs and runs[-1][2] == val:
                    runs[-1] = (runs[-1][0], fr, val)
                else:
                    runs.append((fr, fr, val))
            if len(runs) <= 1:
                continue

            seen = {runs[0][2]}
            revisits = 0
            for _, _, val in runs[1:]:
                if val in seen:
                    revisits += 1
                seen.add(val)

            if revisits > 0:
                total_changes = len(runs) - 1
                # Số chuyển đổi tối thiểu để đi từ trạng thái đầu tới trạng thái cuối không lặp
                min_changes = 0 if runs[0][2] == runs[-1][2] else 1
                excess = max(revisits, total_changes - min_changes)
                total_revisits += revisits
                total_excess += excess
                summary = " -> ".join(
                    f"f{s:02d}-f{e:02d}:{v}" if s != e else f"f{s:02d}:{v}"
                    for s, e, v in runs
                )
                events.append(FlickerEvent(
                    annotator=ann.annotator,
                    clip_id=ann.clip_id,
                    track_id=tid,
                    label=label,
                    attr_name=attr,
                    revisit_count=revisits,
                    total_changes=total_changes,
                    sequence_summary=summary,
                ))

    return total_revisits, total_excess, events


def detect_self_id_switches(ann: AnnotationFile, iou_thresh: float = 0.5, polyline_match_px: float = 20.0, max_gap: int = 3) -> List[Dict[str, str]]:
    """Phát hiện nghi ngờ tự đổi ID (QCV-21) trong 1 file: track cũ kết thúc rồi track mới cùng lớp xuất hiện ngay tại vị trí đó."""
    by_track: Dict[Tuple[str, str], List[Shape]] = defaultdict(list)
    for s in ann.shapes:
        by_track[(s.track_id, s.label)].append(s)

    spans = []
    for (tid, label), shapes in by_track.items():
        shapes.sort(key=lambda s: s.frame)
        spans.append((tid, label, shapes[0], shapes[-1]))

    suspects: List[Dict[str, str]] = []
    for tid1, lbl1, _, last1 in spans:
        for tid2, lbl2, first2, _ in spans:
            if tid1 == tid2 or lbl1 != lbl2:
                continue
            gap = first2.frame - last1.frame
            if 1 <= gap <= max_gap:
                matched, score, kind = shape_similarity(last1, first2, iou_thresh=iou_thresh, polyline_match_px=polyline_match_px)
                if matched:
                    metric_str = f"dist={-score:.1f}px" if kind == "polyline_px" else f"IoU={score:.2f}"
                    suspects.append({
                        "clip": ann.clip_id,
                        "annotator": ann.annotator,
                        "label": lbl1,
                        "frame": f"f{last1.frame:02d}->f{first2.frame:02d}",
                        "detail": f"track {tid1} kết thúc, track {tid2} mở mới cùng vị trí ({metric_str})",
                    })
    return suspects


@dataclass
class Disagreement:
    clip_id: str
    frame: int
    pair: str
    label: str
    kind: str  # "missing_in_B", "missing_in_A", "attr_mismatch", "polyline_dev>5px", "id_switch", "shape_type_mismatch"
    ann_a_val: str
    ann_b_val: str
    detail: str


@dataclass
class PairwiseResult:
    clip_id: str
    ann_a: str
    ann_b: str
    per_class: Dict[str, Dict[str, float]]
    overall_tp: int
    overall_fp: int
    overall_fn: int
    overall_precision: float
    overall_recall: float
    overall_f1: float
    polyline_mean_px: Optional[float]
    polyline_pass_5px_rate: Optional[float]
    polyline_count: int
    kappa_by_attr: Dict[str, Tuple[Optional[float], float, int, str]]
    kappa_overall: Optional[float]
    kappa_occluded: Tuple[Optional[float], float, int, str]
    id_switches: int
    flicker_a: int
    flicker_b: int
    flicker_events: List[FlickerEvent]
    disagreements: List[Disagreement]


def evaluate_pair(
    ann_a: AnnotationFile,
    ann_b: AnnotationFile,
    iou_thresh: float = 0.5,
    polyline_match_px: float = 20.0,
    polyline_pass_px: float = 5.0,
) -> PairwiseResult:
    pair_name = f"{ann_a.annotator} vs {ann_b.annotator}"
    clip_id = ann_a.clip_id if ann_a.clip_id != "unknown" else ann_b.clip_id

    frames = sorted({s.frame for s in ann_a.shapes} | {s.frame for s in ann_b.shapes})
    labels = sorted({s.label for s in ann_a.shapes} | {s.label for s in ann_b.shapes})

    by_fl_a: Dict[Tuple[int, str], List[Shape]] = defaultdict(list)
    by_fl_b: Dict[Tuple[int, str], List[Shape]] = defaultdict(list)
    for s in ann_a.shapes:
        by_fl_a[(s.frame, s.label)].append(s)
    for s in ann_b.shapes:
        by_fl_b[(s.frame, s.label)].append(s)

    cls_counts: Dict[str, Dict[str, float]] = {
        lbl: {"tp": 0, "fp": 0, "fn": 0, "poly_dists": []} for lbl in labels
    }

    attr_pairs: Dict[str, Tuple[List[str], List[str]]] = defaultdict(lambda: ([], []))
    all_attr_a: List[str] = []
    all_attr_b: List[str] = []
    occ_a: List[str] = []
    occ_b: List[str] = []

    disagreements: List[Disagreement] = []

    # Theo dõi ánh xạ track_id giữa A và B qua các frame để đếm cross-annotator ID switch
    last_b_for_a: Dict[Tuple[str, str], Tuple[int, str]] = {}
    last_a_for_b: Dict[Tuple[str, str], Tuple[int, str]] = {}
    id_switches = 0

    for frame in frames:
        for lbl in labels:
            sa_list = by_fl_a.get((frame, lbl), [])
            sb_list = by_fl_b.get((frame, lbl), [])

            # Xây bảng cặp ứng viên hợp lệ rồi ghép 1-1 theo điểm cao nhất
            candidates: List[Tuple[float, int, int, str]] = []
            for i, sa in enumerate(sa_list):
                for j, sb in enumerate(sb_list):
                    ok, score, kind = shape_similarity(
                        sa, sb, iou_thresh=iou_thresh, polyline_match_px=polyline_match_px
                    )
                    if ok:
                        candidates.append((score, i, j, kind))
            candidates.sort(key=lambda x: x[0], reverse=True)

            used_a = set()
            used_b = set()
            matched_pairs: List[Tuple[Shape, Shape, float, str]] = []
            for score, i, j, kind in candidates:
                if i in used_a or j in used_b:
                    continue
                used_a.add(i)
                used_b.add(j)
                matched_pairs.append((sa_list[i], sb_list[j], score, kind))

            cls_counts[lbl]["tp"] += len(matched_pairs)
            cls_counts[lbl]["fn"] += len(sa_list) - len(used_a)
            cls_counts[lbl]["fp"] += len(sb_list) - len(used_b)

            # Ghi bất đồng thiếu nhãn
            for i, sa in enumerate(sa_list):
                if i not in used_a:
                    disagreements.append(Disagreement(
                        clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                        kind="missing_in_B",
                        ann_a_val=f"track#{sa.track_id} ({sa.shape_type})",
                        ann_b_val="không gán",
                        detail=f"{ann_a.annotator} có nhãn, {ann_b.annotator} không có hoặc lệch dưới ngưỡng",
                    ))
            for j, sb in enumerate(sb_list):
                if j not in used_b:
                    disagreements.append(Disagreement(
                        clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                        kind="missing_in_A",
                        ann_a_val="không gán",
                        ann_b_val=f"track#{sb.track_id} ({sb.shape_type})",
                        detail=f"{ann_b.annotator} có nhãn, {ann_a.annotator} không có hoặc lệch dưới ngưỡng",
                    ))

            # Kiểm tra các cặp đã khớp: độ lệch polyline, thuộc tính, occluded, ID switch
            for sa, sb, score, kind in matched_pairs:
                if sa.shape_type != sb.shape_type:
                    disagreements.append(Disagreement(
                        clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                        kind="shape_type_mismatch",
                        ann_a_val=sa.shape_type, ann_b_val=sb.shape_type,
                        detail="Khác loại hình vẽ cho cùng một đối tượng",
                    ))

                if kind == "polyline_px":
                    dist = -score
                    cls_counts[lbl]["poly_dists"].append(dist)
                    if dist > polyline_pass_px:
                        disagreements.append(Disagreement(
                            clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                            kind="polyline_dev>5px",
                            ann_a_val=f"track#{sa.track_id}", ann_b_val=f"track#{sb.track_id}",
                            detail=f"Độ lệch đường vạch {dist:.1f} px (> {polyline_pass_px:.0f} px)",
                        ))

                # Occluded
                occ_a.append("1" if sa.occluded else "0")
                occ_b.append("1" if sb.occluded else "0")

                # Thuộc tính
                shared_attrs = sorted(set(sa.attrs.keys()) | set(sb.attrs.keys()))
                for attr in shared_attrs:
                    va = sa.attrs.get(attr, "<missing>")
                    vb = sb.attrs.get(attr, "<missing>")
                    key = f"{lbl}.{attr}"
                    attr_pairs[key][0].append(va)
                    attr_pairs[key][1].append(vb)
                    all_attr_a.append(f"{key}={va}")
                    all_attr_b.append(f"{key}={vb}")
                    if va != vb:
                        disagreements.append(Disagreement(
                            clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                            kind="attr_mismatch",
                            ann_a_val=f"{attr}={va}", ann_b_val=f"{attr}={vb}",
                            detail=f"Khác thuộc tính '{attr}' (track {sa.track_id} vs {sb.track_id})",
                        ))

                # Cross-annotator ID switch
                key_a = (lbl, sa.track_id)
                key_b = (lbl, sb.track_id)
                sw_a = key_a in last_b_for_a and last_b_for_a[key_a][1] != sb.track_id
                sw_b = key_b in last_a_for_b and last_a_for_b[key_b][1] != sa.track_id
                if sw_a or sw_b:
                    id_switches += 1
                    prev_desc = []
                    if sw_a:
                        pf, pt = last_b_for_a[key_a]
                        prev_desc.append(f"A#{sa.track_id}: B#{pt}(f{pf:02d})->B#{sb.track_id}(f{frame:02d})")
                    if sw_b:
                        pf, pt = last_a_for_b[key_b]
                        prev_desc.append(f"B#{sb.track_id}: A#{pt}(f{pf:02d})->A#{sa.track_id}(f{frame:02d})")
                    disagreements.append(Disagreement(
                        clip_id=clip_id, frame=frame, pair=pair_name, label=lbl,
                        kind="id_switch",
                        ann_a_val=f"track#{sa.track_id}", ann_b_val=f"track#{sb.track_id}",
                        detail="Đổi ánh xạ ID: " + "; ".join(prev_desc),
                    ))
                last_b_for_a[key_a] = (frame, sb.track_id)
                last_a_for_b[key_b] = (frame, sa.track_id)

    # Tổng hợp F1 & polyline
    per_class: Dict[str, Dict[str, float]] = {}
    all_poly_dists: List[float] = []
    tot_tp = tot_fp = tot_fn = 0

    for lbl in labels:
        tp = int(cls_counts[lbl]["tp"])
        fp = int(cls_counts[lbl]["fp"])
        fn = int(cls_counts[lbl]["fn"])
        tot_tp += tp
        tot_fp += fp
        tot_fn += fn
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
        pd = cls_counts[lbl]["poly_dists"]
        all_poly_dists.extend(pd)
        per_class[lbl] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": prec,
            "recall": rec,
            "f1": f1,
            "poly_mean_px": (sum(pd) / len(pd)) if pd else float("nan"),
            "poly_count": len(pd),
        }

    ov_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    ov_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    ov_f1 = (2 * tot_tp) / (2 * tot_tp + tot_fp + tot_fn) if (2 * tot_tp + tot_fp + tot_fn) > 0 else 0.0

    poly_mean = (sum(all_poly_dists) / len(all_poly_dists)) if all_poly_dists else None
    poly_pass_rate = (
        sum(1 for d in all_poly_dists if d <= polyline_pass_px) / len(all_poly_dists)
        if all_poly_dists else None
    )

    kappa_by_attr: Dict[str, Tuple[Optional[float], float, int, str]] = {}
    valid_kappas: List[float] = []
    for attr_key, (ya, yb) in sorted(attr_pairs.items()):
        k, po, note = cohens_kappa(ya, yb)
        kappa_by_attr[attr_key] = (k, po, len(ya), note)
        if k is not None:
            valid_kappas.append(k)

    # Overall kappa: tính trung bình các thuộc tính (macro) nếu có thuộc tính
    kappa_overall = (sum(valid_kappas) / len(valid_kappas)) if valid_kappas else None
    occ_k, occ_po, occ_note = cohens_kappa(occ_a, occ_b)

    fl_a, _, ev_a = analyze_flicker(ann_a)
    fl_b, _, ev_b = analyze_flicker(ann_b)

    return PairwiseResult(
        clip_id=clip_id,
        ann_a=ann_a.annotator,
        ann_b=ann_b.annotator,
        per_class=per_class,
        overall_tp=tot_tp,
        overall_fp=tot_fp,
        overall_fn=tot_fn,
        overall_precision=ov_prec,
        overall_recall=ov_rec,
        overall_f1=ov_f1,
        polyline_mean_px=poly_mean,
        polyline_pass_5px_rate=poly_pass_rate,
        polyline_count=len(all_poly_dists),
        kappa_by_attr=kappa_by_attr,
        kappa_overall=kappa_overall,
        kappa_occluded=(occ_k, occ_po, len(occ_a), occ_note),
        id_switches=id_switches,
        flicker_a=fl_a,
        flicker_b=fl_b,
        flicker_events=ev_a + ev_b,
        disagreements=disagreements,
    )


# ---------------------------------------------------------------------------
# 4. Tổng hợp Batch & Định dạng Markdown / CSV
# ---------------------------------------------------------------------------

def _fmt_opt(val: Optional[float], fmt: str = ".3f", suffix: str = "") -> str:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return "N/A"
    return f"{val:{fmt}}{suffix}"


def run_batch(
    folder: Path,
    iou_thresh: float = 0.5,
    polyline_match_px: float = 20.0,
    polyline_pass_px: float = 5.0,
) -> Dict[str, object]:
    xml_files = sorted(folder.glob("*.xml"))
    if not xml_files:
        raise SystemExit(f"Không tìm thấy file .xml nào trong: {folder}")

    by_clip: Dict[str, List[AnnotationFile]] = defaultdict(list)
    for xf in xml_files:
        # Bỏ qua file team-gold khi đo IAA giữa các annotator
        if "gold" in xf.stem.lower():
            continue
        ann = parse_cvat_xml(xf)
        by_clip[ann.clip_id].append(ann)

    pair_results: List[PairwiseResult] = []
    self_switches: List[Dict[str, str]] = []
    flicker_by_ann: Dict[Tuple[str, str], Tuple[int, List[FlickerEvent]]] = {}

    for clip_id, anns in sorted(by_clip.items()):
        anns.sort(key=lambda a: a.annotator)
        for ann in anns:
            fl_cnt, _, fl_evs = analyze_flicker(ann)
            flicker_by_ann[(clip_id, ann.annotator)] = (fl_cnt, fl_evs)
            self_switches.extend(detect_self_id_switches(ann, iou_thresh, polyline_match_px))
        if len(anns) < 2:
            continue
        for a, b in itertools.combinations(anns, 2):
            pair_results.append(evaluate_pair(
                a, b,
                iou_thresh=iou_thresh,
                polyline_match_px=polyline_match_px,
                polyline_pass_px=polyline_pass_px,
            ))

    if not pair_results:
        raise SystemExit(f"Không có cặp annotator nào cùng clip_id trong {folder}. Kiểm tra lại tên file (ví dụ teamQ_c01_hung.xml).")

    # Tổng hợp toàn bộ
    avg_f1 = sum(r.overall_f1 for r in pair_results) / len(pair_results)
    poly_vals = [r.polyline_mean_px for r in pair_results if r.polyline_mean_px is not None]
    avg_poly = (sum(poly_vals) / len(poly_vals)) if poly_vals else None
    kappa_vals = [r.kappa_overall for r in pair_results if r.kappa_overall is not None]
    avg_kappa = (sum(kappa_vals) / len(kappa_vals)) if kappa_vals else None
    total_id_sw = sum(r.id_switches for r in pair_results)
    avg_id_sw = total_id_sw / len(pair_results)
    total_flicker = sum(cnt for cnt, _ in flicker_by_ann.values())

    # Tìm top 3 chỗ đồng thuận thấp nhất (lớp có F1 thấp nhất hoặc thuộc tính có Kappa thấp nhất)
    weak_spots: List[Tuple[float, str]] = []
    cls_f1_agg: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    attr_k_agg: Dict[Tuple[str, str], List[float]] = defaultdict(list)
    for r in pair_results:
        for lbl, stats in r.per_class.items():
            cls_f1_agg[(r.clip_id, lbl)].append(stats["f1"])
        for attr_k, (k, po, n, _) in r.kappa_by_attr.items():
            if k is not None:
                attr_k_agg[(r.clip_id, attr_k)].append(k)

    for (cid, lbl), vals in cls_f1_agg.items():
        m = sum(vals) / len(vals)
        weak_spots.append((m, f"[{cid}] Lớp `{lbl}`: F1 trung bình = {m:.3f}"))
    for (cid, ak), vals in attr_k_agg.items():
        m = sum(vals) / len(vals)
        weak_spots.append((m, f"[{cid}] Thuộc tính `{ak}`: Cohen's kappa = {m:.3f}"))
    weak_spots.sort(key=lambda x: x[0])

    all_disagreements = [d for r in pair_results for d in r.disagreements]

    return {
        "folder": str(folder),
        "pairs": pair_results,
        "avg_f1": avg_f1,
        "avg_poly_px": avg_poly,
        "avg_kappa": avg_kappa,
        "total_id_switches": total_id_sw,
        "avg_id_switches": avg_id_sw,
        "total_flicker": total_flicker,
        "flicker_by_ann": flicker_by_ann,
        "self_switches": self_switches,
        "weak_spots": weak_spots,
        "disagreements": all_disagreements,
    }


def format_batch_markdown(res: Dict[str, object], title: str = "Kết quả IAA") -> str:
    pairs: List[PairwiseResult] = res["pairs"]  # type: ignore[assignment]
    lines = [f"## {title}", ""]
    lines.append("### Tổng hợp theo cặp annotator")
    lines.append("| Clip | Cặp annotator | F1 | Độ lệch vạch (px) | Đạt ≤5px | Kappa (thuộc tính) | ID switch | Flicker (A / B) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in pairs:
        pass_rate = f"{r.polyline_pass_5px_rate * 100:.1f}%" if r.polyline_pass_5px_rate is not None else "N/A"
        lines.append(
            f"| {r.clip_id} | {r.ann_a} vs {r.ann_b} | {r.overall_f1:.3f} "
            f"| {_fmt_opt(r.polyline_mean_px, '.2f')} | {pass_rate} "
            f"| {_fmt_opt(r.kappa_overall, '.3f')} | {r.id_switches} | {r.flicker_a} / {r.flicker_b} |"
        )
    lines.append(
        f"| **Trung bình / Tổng** | **{len(pairs)} cặp** | **{res['avg_f1']:.3f}** "
        f"| **{_fmt_opt(res['avg_poly_px'], '.2f')}** | — "
        f"| **{_fmt_opt(res['avg_kappa'], '.3f')}** | **{res['avg_id_switches']:.1f}/cặp (tổng {res['total_id_switches']})** "
        f"| **Tổng {res['total_flicker']}** |"
    )
    lines.append("")

    # Bảng theo lớp
    cls_agg: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: {"f1": [], "poly": []})
    for r in pairs:
        for lbl, st in r.per_class.items():
            cls_agg[lbl]["f1"].append(st["f1"])
            if not math.isnan(st["poly_mean_px"]):
                cls_agg[lbl]["poly"].append(st["poly_mean_px"])
    lines.append("### Chi tiết F1 & độ lệch vạch theo lớp")
    lines.append("| Lớp | F1 trung bình | Độ lệch đường vạch TB (px) |")
    lines.append("|---|---:|---:|")
    for lbl in sorted(cls_agg.keys()):
        f1s = cls_agg[lbl]["f1"]
        pls = cls_agg[lbl]["poly"]
        f1_m = sum(f1s) / len(f1s)
        pl_str = f"{sum(pls) / len(pls):.2f}" if pls else "N/A"
        lines.append(f"| `{lbl}` | {f1_m:.3f} | {pl_str} |")
    lines.append("")

    # Chi tiết Kappa theo thuộc tính
    attr_agg: Dict[str, List[Tuple[Optional[float], float, int, str]]] = defaultdict(list)
    for r in pairs:
        for ak, tup in r.kappa_by_attr.items():
            attr_agg[ak].append(tup)
    if attr_agg:
        lines.append("### Chi tiết Cohen's Kappa theo thuộc tính")
        lines.append("| Lớp.Thuộc tính | Kappa TB | Tỉ lệ khớp (%) | Tổng mẫu ghép |")
        lines.append("|---|---:|---:|---:|")
        for ak in sorted(attr_agg.keys()):
            items = attr_agg[ak]
            ks = [x[0] for x in items if x[0] is not None]
            pos = [x[1] for x in items]
            ns = sum(x[2] for x in items)
            k_str = f"{sum(ks) / len(ks):.3f}" if ks else "N/A"
            lines.append(f"| `{ak}` | {k_str} | {100.0 * sum(pos) / len(pos):.1f}% | {ns} |")
        lines.append("")

    # Top 3 chỗ đồng thuận thấp nhất
    weak_spots: List[Tuple[float, str]] = res["weak_spots"]  # type: ignore[assignment]
    if weak_spots:
        lines.append("### Top 3 chỗ đồng thuận thấp nhất (ưu tiên xử lý Task 5)")
        for idx, (_, desc) in enumerate(weak_spots[:3], 1):
            lines.append(f"{idx}. {desc}")
        lines.append("")

    # Chi tiết Flicker
    flicker_by_ann: Dict[Tuple[str, str], Tuple[int, List[FlickerEvent]]] = res["flicker_by_ann"]  # type: ignore[assignment]
    all_fl_evs = [ev for _, evs in flicker_by_ann.values() for ev in evs]
    if all_fl_evs:
        lines.append("### Chi tiết Flicker phát hiện")
        for ev in all_fl_evs:
            lines.append(
                f"- `{ev.clip_id}` / `{ev.annotator}` / track #{ev.track_id} (`{ev.label}.{ev.attr_name}`): "
                f"**{ev.revisit_count} flicker** ({ev.sequence_summary})"
            )
        lines.append("")

    # Nghi ngờ self ID switch
    self_sw: List[Dict[str, str]] = res["self_switches"]  # type: ignore[assignment]
    if self_sw:
        lines.append("### Cảnh báo nghi ngờ tự đổi ID trong cùng 1 file (QCV-21)")
        for sw in self_sw[:15]:
            lines.append(f"- `{sw['clip']}` / `{sw['annotator']}` / `{sw['label']}` ({sw['frame']}): {sw['detail']}")
        lines.append("")

    return "\n".join(lines)


def write_disagreements_csv(disagreements: List[Disagreement], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "frame", "pair", "label", "disagreement_type", "ann_a", "ann_b", "detail", "triage_ABCD"])
        for d in sorted(disagreements, key=lambda x: (x.clip_id, x.frame, x.label, x.kind)):
            w.writerow([d.clip_id, f"f{d.frame:02d}", d.pair, d.label, d.kind, d.ann_a_val, d.ann_b_val, d.detail, ""])


def format_compare_markdown(v0: Dict[str, object], v1: Dict[str, object]) -> str:
    def delta(a: Optional[float], b: Optional[float], fmt: str = "+.3f") -> str:
        if a is None or b is None:
            return "N/A"
        return f"{(b - a):{fmt}}"

    lines = [
        "## So sánh đồng thuận IAA: v0 -> v1",
        "",
        "| Chỉ số | v0 | v1 | Thay đổi (v1 - v0) | Mục tiêu |",
        "|---|---:|---:|---:|---|",
        f"| F1 trung bình | {v0['avg_f1']:.3f} | {v1['avg_f1']:.3f} | {delta(v0['avg_f1'], v1['avg_f1'])} | Càng gần 1 càng tốt (≥ 0.85) |",
        f"| Độ lệch đường vạch TB (px) | {_fmt_opt(v0['avg_poly_px'], '.2f')} | {_fmt_opt(v1['avg_poly_px'], '.2f')} | {delta(v0['avg_poly_px'], v1['avg_poly_px'], '+.2f')} | ≤ 5.00 px |",
        f"| Cohen's kappa (thuộc tính) | {_fmt_opt(v0['avg_kappa'], '.3f')} | {_fmt_opt(v1['avg_kappa'], '.3f')} | {delta(v0['avg_kappa'], v1['avg_kappa'])} | ≥ 0.80 |",
        f"| ID switch TB / cặp | {v0['avg_id_switches']:.1f} | {v1['avg_id_switches']:.1f} | {delta(v0['avg_id_switches'], v1['avg_id_switches'], '+.1f')} | Giảm về 0 |",
        f"| Tổng Flicker | {v0['total_flicker']} | {v1['total_flicker']} | {int(v1['total_flicker']) - int(v0['total_flicker']):+d} | Giảm về 0 |",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. Tự kiểm chứng (Self-test với các ví dụ tính tay)
# ---------------------------------------------------------------------------

def run_selftest() -> None:
    """Kiểm chứng bằng dữ liệu XML giả lập khớp với 2 ví dụ tính tay (F1 = 0.67, flicker = 2),
    độ lệch polyline = 4.0 px, Cohen's kappa và ID switch = 1.
    """
    # File A (3 khung traffic_light + 1 track 4 frame có flicker=2 + 1 polyline)
    # Để test F1 = 0.67 riêng cho lớp box: TP=2, FN=1 (A có, B không), FP=1 (B có, A không) => F1 = 4/6 = 0.6667
    xml_a = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <meta><task><size>4</size></task></meta>
  <track id="0" label="traffic_light">
    <box frame="0" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">red</attribute></box>
    <box frame="1" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">green</attribute></box>
    <box frame="2" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">red</attribute></box>
    <box frame="3" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">green</attribute></box>
  </track>
  <track id="1" label="traffic_sign">
    <box frame="0" outside="0" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">prohibition</attribute></box>
    <box frame="1" outside="0" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">prohibition</attribute></box>
    <box frame="2" outside="0" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">warning</attribute></box>
    <box frame="3" outside="1" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">warning</attribute></box>
  </track>
  <track id="2" label="lane">
    <polyline frame="0" outside="0" occluded="0" points="100,400;100,600"><attribute name="style">solid</attribute></polyline>
    <polyline frame="1" outside="0" occluded="0" points="100,400;100,600"><attribute name="style">solid</attribute></polyline>
  </track>
  <track id="3" label="drivable">
    <polygon frame="0" outside="0" occluded="0" points="0,500;400,500;400,700;200,600;0,700"/>
  </track>
</annotations>
"""
    # File B:
    # - traffic_light: tách thành 2 track (id 10 ở f0-f1, id 11 ở f2-f3) -> gây 1 ID switch; màu giống ở f0,f2,f3, khác ở f1
    # - traffic_sign: khớp f0, f1 (TP=2), bỏ sót f2 (FN=1), thêm 1 biển sai ở f3 (FP=1) -> F1(traffic_sign) = 2*2/(4+1+1) = 0.6667!
    # - lane: dịch sang phải đúng 4.0 px -> độ lệch đường vạch = 4.00 px (đạt <= 5 px)
    # - drivable: đa giác lõm giống hệt -> IoU = 1.0
    xml_b = """<?xml version="1.0" encoding="utf-8"?>
<annotations>
  <meta><task><size>4</size></task></meta>
  <track id="10" label="traffic_light">
    <box frame="0" outside="0" occluded="0" xtl="102" ytl="100" xbr="142" ybr="200"><attribute name="color">red</attribute></box>
    <box frame="1" outside="0" occluded="0" xtl="102" ytl="100" xbr="142" ybr="200"><attribute name="color">red</attribute></box>
  </track>
  <track id="11" label="traffic_light">
    <box frame="2" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">red</attribute></box>
    <box frame="3" outside="0" occluded="0" xtl="100" ytl="100" xbr="140" ybr="200"><attribute name="color">green</attribute></box>
  </track>
  <track id="12" label="traffic_sign">
    <box frame="0" outside="0" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">prohibition</attribute></box>
    <box frame="1" outside="0" occluded="0" xtl="300" ytl="100" xbr="350" ybr="150"><attribute name="group">prohibition</attribute></box>
    <box frame="3" outside="0" occluded="0" xtl="500" ytl="100" xbr="550" ybr="150"><attribute name="group">warning</attribute></box>
  </track>
  <track id="13" label="lane">
    <polyline frame="0" outside="0" occluded="0" points="104,400;104,600"><attribute name="style">solid</attribute></polyline>
    <polyline frame="1" outside="0" occluded="0" points="104,400;104,600"><attribute name="style">solid</attribute></polyline>
  </track>
  <track id="14" label="drivable">
    <polygon frame="0" outside="0" occluded="0" points="0,500;400,500;400,700;200,600;0,700"/>
  </track>
</annotations>
"""
    with tempfile.TemporaryDirectory() as tmp:
        pa = Path(tmp) / "teamQ_c01_annA.xml"
        pb = Path(tmp) / "teamQ_c01_annB.xml"
        pa.write_text(xml_a, encoding="utf-8")
        pb.write_text(xml_b, encoding="utf-8")

        ann_a = parse_cvat_xml(pa)
        ann_b = parse_cvat_xml(pb)
        res = evaluate_pair(ann_a, ann_b)

        # Kiểm chứng các khẳng định toán học
        sign_f1 = res.per_class["traffic_sign"]["f1"]
        assert abs(sign_f1 - (2 / 3)) < 1e-6, f"Expected F1=0.6667, got {sign_f1}"
        assert res.per_class["drivable"]["f1"] == 1.0, "Concave polygon IoU failed"
        assert res.polyline_mean_px is not None and abs(res.polyline_mean_px - 4.0) < 1e-6, (
            f"Expected polyline deviation 4.0 px, got {res.polyline_mean_px}"
        )
        assert res.id_switches == 1, f"Expected 1 ID switch, got {res.id_switches}"
        assert res.flicker_a == 2, f"Expected flicker_a=2 (red->green->red->green), got {res.flicker_a}"
        assert res.flicker_b == 0, f"Expected flicker_b=0 (red->red->red->green), got {res.flicker_b}"

        # Kappa của traffic_light.color: A=[red,green,red,green], B=[red,red,red,green]
        # po = 3/4 = 0.75; pe = (2/4)*(3/4) + (2/4)*(1/4) = 0.5 -> kappa = (0.75-0.5)/(1-0.5) = 0.5
        tl_k = res.kappa_by_attr["traffic_light.color"][0]
        assert tl_k is not None and abs(tl_k - 0.5) < 1e-6, f"Expected kappa=0.5, got {tl_k}"

        print("SELFTEST PASS (tất cả công thức khớp 100% tính tay):")
        print(f"  - F1 (traffic_sign, TP=2, FP=1, FN=1) : {sign_f1:.4f} (chuẩn 0.6667)")
        print(f"  - Polygon lõm (drivable) F1           : {res.per_class['drivable']['f1']:.4f} (chuẩn 1.0000)")
        print(f"  - Độ lệch đường vạch (lane)           : {res.polyline_mean_px:.2f} px (chuẩn 4.00 px, đạt <= 5 px)")
        print(f"  - Cohen's kappa (traffic_light.color) : {tl_k:.4f} (chuẩn 0.5000)")
        print(f"  - ID switch (cross-annotator)         : {res.id_switches} (chuẩn 1)")
        print(f"  - Flicker (A / B)                     : {res.flicker_a} / {res.flicker_b} (chuẩn 2 / 0)")
        print(f"  - Tổng bất đồng ghi nhận              : {len(res.disagreements)} dòng")


# ---------------------------------------------------------------------------
# 6. CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Đo IAA cho nhãn video CVAT for video 1.1 (.xml)")
    parser.add_argument("--selftest", action="store_true", help="Chạy kiểm chứng công thức với ví dụ tính tay")
    parser.add_argument("--iou", type=float, default=0.5, help="Ngưỡng IoU ghép box/polygon (mặc định: 0.5)")
    parser.add_argument("--polyline-match-px", type=float, default=20.0, help="Ngưỡng px để ghép 2 polyline cùng vạch (mặc định: 20)")
    parser.add_argument("--polyline-pass-px", type=float, default=5.0, help="Ngưỡng px đạt chuẩn độ lệch vạch Day 11 (mặc định: 5)")

    sub = parser.add_subparsers(dest="cmd")

    p_pair = sub.add_parser("pair", help="So sánh 2 file XML của 2 annotator")
    p_pair.add_argument("file_a", type=Path)
    p_pair.add_argument("file_b", type=Path)
    p_pair.add_argument("--out-csv", type=Path, default=None, help="Xuất bảng bất đồng ra CSV")

    p_batch = sub.add_parser("batch", help="Chạy IAA hàng loạt cho 1 thư mục chứa các file .xml")
    p_batch.add_argument("folder", type=Path)
    p_batch.add_argument("--title", type=str, default="Kết quả đo đồng thuận IAA")
    p_batch.add_argument("--out-md", type=Path, default=None, help="Lưu bảng Markdown ra file")
    p_batch.add_argument("--out-csv", type=Path, default=None, help="Xuất bảng bất đồng ra CSV")

    p_cmp = sub.add_parser("compare", help="So sánh IAA giữa 2 thư mục v0 và v1")
    p_cmp.add_argument("v0_folder", type=Path)
    p_cmp.add_argument("v1_folder", type=Path)
    p_cmp.add_argument("--out-md", type=Path, default=None, help="Lưu báo cáo so sánh Markdown ra file")
    p_cmp.add_argument("--out-csv-v0", type=Path, default=None, help="Xuất bảng bất đồng v0 ra CSV")
    p_cmp.add_argument("--out-csv-v1", type=Path, default=None, help="Xuất bảng bất đồng v1 ra CSV")

    args = parser.parse_args()

    if args.selftest:
        run_selftest()
        return

    if args.cmd == "pair":
        a = parse_cvat_xml(args.file_a)
        b = parse_cvat_xml(args.file_b)
        for w in a.warnings + b.warnings:
            print(f"[CẢNH BÁO] {w}", file=sys.stderr)
        res = evaluate_pair(a, b, iou_thresh=args.iou, polyline_match_px=args.polyline_match_px, polyline_pass_px=args.polyline_pass_px)
        fake_batch = {
            "pairs": [res],
            "avg_f1": res.overall_f1,
            "avg_poly_px": res.polyline_mean_px,
            "avg_kappa": res.kappa_overall,
            "total_id_switches": res.id_switches,
            "avg_id_switches": float(res.id_switches),
            "total_flicker": res.flicker_a + res.flicker_b,
            "flicker_by_ann": {
                (res.clip_id, res.ann_a): (res.flicker_a, [e for e in res.flicker_events if e.annotator == res.ann_a]),
                (res.clip_id, res.ann_b): (res.flicker_b, [e for e in res.flicker_events if e.annotator == res.ann_b]),
            },
            "self_switches": detect_self_id_switches(a, args.iou, args.polyline_match_px) + detect_self_id_switches(b, args.iou, args.polyline_match_px),
            "weak_spots": sorted(
                [(st["f1"], f"[{res.clip_id}] Lớp `{lbl}`: F1 = {st['f1']:.3f}") for lbl, st in res.per_class.items()]
                + [(k, f"[{res.clip_id}] Thuộc tính `{ak}`: Kappa = {k:.3f}") for ak, (k, _, _, _) in res.kappa_by_attr.items() if k is not None],
                key=lambda x: x[0],
            ),
            "disagreements": res.disagreements,
        }
        print(format_batch_markdown(fake_batch, title=f"IAA {res.clip_id}: {res.ann_a} vs {res.ann_b}"))
        if args.out_csv:
            write_disagreements_csv(res.disagreements, args.out_csv)
            print(f"Đã xuất {len(res.disagreements)} dòng bất đồng -> {args.out_csv}")
        return

    if args.cmd == "batch":
        batch_res = run_batch(args.folder, iou_thresh=args.iou, polyline_match_px=args.polyline_match_px, polyline_pass_px=args.polyline_pass_px)
        md = format_batch_markdown(batch_res, title=args.title)
        print(md)
        if args.out_md:
            args.out_md.write_text(md, encoding="utf-8")
            print(f"Đã lưu báo cáo -> {args.out_md}")
        if args.out_csv:
            write_disagreements_csv(batch_res["disagreements"], args.out_csv)  # type: ignore[arg-type]
            print(f"Đã xuất {len(batch_res['disagreements'])} dòng bất đồng -> {args.out_csv}")  # type: ignore[arg-type]
        return

    if args.cmd == "compare":
        v0 = run_batch(args.v0_folder, iou_thresh=args.iou, polyline_match_px=args.polyline_match_px, polyline_pass_px=args.polyline_pass_px)
        v1 = run_batch(args.v1_folder, iou_thresh=args.iou, polyline_match_px=args.polyline_match_px, polyline_pass_px=args.polyline_pass_px)
        md = "\n".join([
            format_compare_markdown(v0, v1),
            format_batch_markdown(v0, title="Chi tiết IAA v0 (trước khi sửa guideline)"),
            format_batch_markdown(v1, title="Chi tiết IAA v1 (sau khi sửa guideline)"),
        ])
        print(md)
        if args.out_md:
            args.out_md.write_text(md, encoding="utf-8")
            print(f"Đã lưu báo cáo so sánh -> {args.out_md}")
        if args.out_csv_v0:
            write_disagreements_csv(v0["disagreements"], args.out_csv_v0)  # type: ignore[arg-type]
        if args.out_csv_v1:
            write_disagreements_csv(v1["disagreements"], args.out_csv_v1)  # type: ignore[arg-type]
        return

    parser.print_help()


if __name__ == "__main__":
    main()
