"""Pure-stdlib CVAT Video 1.1 XML parser, geometry, Hungarian matching, and IAA helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import xml.etree.ElementTree as ET


@dataclass
class Shape:
    """Single shape instance on one frame belonging to a track."""

    frame: int
    shape_type: str  # "box", "polygon", "polyline", "points"
    label: str
    track_id: str
    coords: list[tuple[float, float]]
    attrs: dict[str, str] = field(default_factory=dict)
    occluded: bool = False
    outside: bool = False
    keyframe: bool = False


@dataclass
class Track:
    """A labeled object track across frames."""

    track_id: str
    label: str
    shapes: list[Shape] = field(default_factory=list)

    @property
    def active_shapes(self) -> list[Shape]:
        """Return shapes where outside is False, ordered by frame."""
        return [s for s in self.shapes if not s.outside]


@dataclass
class AnnotationFile:
    """Parsed CVAT for video 1.1 XML annotation file."""

    path: str
    tracks: dict[str, Track]
    frames_by_track: dict[str, dict[int, Shape]]
    shapes_by_frame: dict[int, list[Shape]]
    all_shapes_by_frame: dict[int, list[Shape]]

    @property
    def active_frames(self) -> list[int]:
        """Return sorted list of all frame indices that have at least one active shape."""
        return sorted(self.shapes_by_frame.keys())

    @property
    def all_frames(self) -> list[int]:
        """Return sorted list of all frame indices present in the file."""
        return sorted(self.all_shapes_by_frame.keys())


def _parse_points(points_str: str) -> list[tuple[float, float]]:
    coords: list[tuple[float, float]] = []
    for token in points_str.strip().split(";"):
        token = token.strip()
        if not token:
            continue
        parts = token.split(",")
        if len(parts) >= 2:
            coords.append((float(parts[0]), float(parts[1])))
    return coords


def parse_cvat_video_xml(path: str | Path) -> AnnotationFile:
    """Parse a CVAT for video 1.1 XML file into structured tracks and frame indices."""
    path_str = str(path)
    tree = ET.parse(path_str)
    root = tree.getroot()

    tracks: dict[str, Track] = {}
    frames_by_track: dict[str, dict[int, Shape]] = {}
    shapes_by_frame: dict[int, list[Shape]] = {}
    all_shapes_by_frame: dict[int, list[Shape]] = {}

    shape_tags = {"box", "polygon", "polyline", "points"}

    for track_el in root.findall("track"):
        track_id = track_el.attrib.get("id", "")
        label = track_el.attrib.get("label", "")
        track_shapes: list[Shape] = []
        track_frame_map: dict[int, Shape] = {}

        for child in track_el:
            tag = child.tag
            if tag not in shape_tags:
                continue
            frame = int(child.attrib.get("frame", "0"))
            occluded = child.attrib.get("occluded", "0") == "1"
            outside = child.attrib.get("outside", "0") == "1"
            keyframe = child.attrib.get("keyframe", "0") == "1"

            if tag == "box":
                xtl = float(child.attrib.get("xtl", "0"))
                ytl = float(child.attrib.get("ytl", "0"))
                xbr = float(child.attrib.get("xbr", "0"))
                ybr = float(child.attrib.get("ybr", "0"))
                coords = [(min(xtl, xbr), min(ytl, ybr)), (max(xtl, xbr), max(ytl, ybr))]
            else:
                coords = _parse_points(child.attrib.get("points", ""))

            attrs: dict[str, str] = {}
            for attr_el in child.findall("attribute"):
                attr_name = attr_el.attrib.get("name", "").strip()
                if attr_name:
                    attrs[attr_name] = (attr_el.text or "").strip()

            shape = Shape(
                frame=frame,
                shape_type=tag,
                label=label,
                track_id=track_id,
                coords=coords,
                attrs=attrs,
                occluded=occluded,
                outside=outside,
                keyframe=keyframe,
            )
            track_shapes.append(shape)
            track_frame_map[frame] = shape
            all_shapes_by_frame.setdefault(frame, []).append(shape)
            if not outside:
                shapes_by_frame.setdefault(frame, []).append(shape)

        track_shapes.sort(key=lambda s: s.frame)
        tracks[track_id] = Track(track_id=track_id, label=label, shapes=track_shapes)
        frames_by_track[track_id] = track_frame_map

    return AnnotationFile(
        path=path_str,
        tracks=tracks,
        frames_by_track=frames_by_track,
        shapes_by_frame=shapes_by_frame,
        all_shapes_by_frame=all_shapes_by_frame,
    )


def box_iou(coords_a: list[tuple[float, float]], coords_b: list[tuple[float, float]]) -> float:
    """Compute IoU between two axis-aligned boxes [(xtl, ytl), (xbr, ybr)]."""
    if len(coords_a) < 2 or len(coords_b) < 2:
        return 0.0
    ax1, ay1 = coords_a[0]
    ax2, ay2 = coords_a[1]
    bx1, by1 = coords_b[0]
    bx2, by2 = coords_b[1]

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0

    inter = (ix2 - ix1) * (iy2 - iy1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    if union <= 0.0:
        return 0.0
    return inter / union


def _bbox_of_points(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _scanline_intervals(poly: list[tuple[float, float]], y: float) -> list[tuple[float, float]]:
    """Compute sorted x-intervals where horizontal line y intersects polygon (even-odd rule)."""
    xs: list[float] = []
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 <= y < y2) or (y2 <= y < y1):
            x_int = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            xs.append(x_int)
    xs.sort()
    intervals: list[tuple[float, float]] = []
    for i in range(0, len(xs) - 1, 2):
        if xs[i + 1] > xs[i]:
            intervals.append((xs[i], xs[i + 1]))
    return intervals


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    sorted_iv = sorted(intervals)
    merged = [sorted_iv[0]]
    for start, end in sorted_iv[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _intervals_intersection_len(
    iv_a: list[tuple[float, float]], iv_b: list[tuple[float, float]]
) -> float:
    total = 0.0
    i = j = 0
    while i < len(iv_a) and j < len(iv_b):
        start = max(iv_a[i][0], iv_b[j][0])
        end = min(iv_a[i][1], iv_b[j][1])
        if end > start:
            total += end - start
        if iv_a[i][1] < iv_b[j][1]:
            i += 1
        else:
            j += 1
    return total


def polygon_iou(
    poly_a: list[tuple[float, float]],
    poly_b: list[tuple[float, float]],
    num_rows: int = 100,
) -> float:
    """Compute IoU between two polygons using horizontal scanline integration."""
    if len(poly_a) < 3 or len(poly_b) < 3:
        return 0.0

    ax1, ay1, ax2, ay2 = _bbox_of_points(poly_a)
    bx1, by1, bx2, by2 = _bbox_of_points(poly_b)

    if ax2 <= bx1 or bx2 <= ax1 or ay2 <= by1 or by2 <= ay1:
        return 0.0

    ymin = min(ay1, by1)
    ymax = max(ay2, by2)
    if ymax <= ymin:
        return 0.0

    dy = (ymax - ymin) / num_rows
    inter_area = 0.0
    union_area = 0.0

    for k in range(num_rows):
        y = ymin + (k + 0.5) * dy
        iv_a = _scanline_intervals(poly_a, y)
        iv_b = _scanline_intervals(poly_b, y)
        if not iv_a and not iv_b:
            continue
        inter_len = _intervals_intersection_len(iv_a, iv_b)
        merged_union = _merge_intervals(iv_a + iv_b)
        union_len = sum(end - start for start, end in merged_union)
        inter_area += inter_len * dy
        union_area += union_len * dy

    if union_area <= 0.0:
        return 0.0
    return inter_area / union_area


def _interp_polyline_at_axis(
    line: list[tuple[float, float]], target: float, axis: int
) -> list[float]:
    """Find interpolated coordinate along the other axis where line crosses target on `axis` (0=x, 1=y)."""
    values: list[float] = []
    other = 1 - axis
    for i in range(len(line) - 1):
        p1 = line[i]
        p2 = line[i + 1]
        c1, c2 = p1[axis], p2[axis]
        if (c1 <= target <= c2) or (c2 <= target <= c1):
            if abs(c2 - c1) < 1e-9:
                values.append(0.5 * (p1[other] + p2[other]))
            else:
                t = (target - c1) / (c2 - c1)
                values.append(p1[other] + t * (p2[other] - p1[other]))
    return values


def _point_to_segment_dist(
    p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    px, py = p
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    len_sq = dx * dx + dy * dy
    if len_sq < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / len_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _mean_point_to_polyline_dist(
    pts: list[tuple[float, float]], line: list[tuple[float, float]]
) -> float:
    if not pts or not line:
        return float("inf")
    if len(line) == 1:
        return sum(math.hypot(p[0] - line[0][0], p[1] - line[0][1]) for p in pts) / len(pts)
    total = 0.0
    for p in pts:
        best = min(_point_to_segment_dist(p, line[i], line[i + 1]) for i in range(len(line) - 1))
        total += best
    return total / len(pts)


def polyline_row_deviation(
    line_a: list[tuple[float, float]],
    line_b: list[tuple[float, float]],
    num_samples: int = 50,
) -> float | None:
    """Compute mean image-row (or column if horizontal) deviation in pixels between two polylines."""
    if len(line_a) < 2 or len(line_b) < 2:
        return None

    ax1, ay1, ax2, ay2 = _bbox_of_points(line_a)
    bx1, by1, bx2, by2 = _bbox_of_points(line_b)

    dx = max(ax2 - ax1, bx2 - bx1)
    dy = max(ay2 - ay1, by2 - by1)

    if dx > 2.0 * dy:
        # Mostly horizontal polyline (e.g., stop_line): sample along overlapping x-columns
        omin = max(ax1, bx1)
        omax = min(ax2, bx2)
        axis = 0
    else:
        # Vertical/perspective lane line: sample along overlapping y-rows
        omin = max(ay1, by1)
        omax = min(ay2, by2)
        axis = 1

    if omax > omin:
        devs: list[float] = []
        for k in range(num_samples):
            coord = omin + (k + 0.5) * (omax - omin) / num_samples
            va = _interp_polyline_at_axis(line_a, coord, axis)
            vb = _interp_polyline_at_axis(line_b, coord, axis)
            if va and vb:
                devs.append(min(abs(a - b) for a in va for b in vb))
        if devs:
            return sum(devs) / len(devs)

    # Fallback: bidirectional point-to-segment distance
    d_ab = _mean_point_to_polyline_dist(line_a, line_b)
    d_ba = _mean_point_to_polyline_dist(line_b, line_a)
    return 0.5 * (d_ab + d_ba)


def shape_centroid(shape: Shape) -> tuple[float, float]:
    """Return centroid of a shape."""
    if not shape.coords:
        return (0.0, 0.0)
    if shape.shape_type == "box" and len(shape.coords) >= 2:
        return (
            0.5 * (shape.coords[0][0] + shape.coords[1][0]),
            0.5 * (shape.coords[0][1] + shape.coords[1][1]),
        )
    xs = [p[0] for p in shape.coords]
    ys = [p[1] for p in shape.coords]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def _resample_points(pts: list[tuple[float, float]], n: int) -> list[tuple[float, float]]:
    if not pts or n <= 0:
        return []
    if len(pts) == 1 or n == 1:
        return [pts[0]] * n
    dists = [0.0]
    for i in range(1, len(pts)):
        dists.append(dists[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = dists[-1]
    if total < 1e-9:
        return [pts[0]] * n
    out: list[tuple[float, float]] = []
    idx = 0
    for k in range(n):
        target = total * k / (n - 1)
        while idx < len(dists) - 2 and dists[idx + 1] < target:
            idx += 1
        seg_len = dists[idx + 1] - dists[idx]
        t = 0.0 if seg_len < 1e-9 else (target - dists[idx]) / seg_len
        x = pts[idx][0] + t * (pts[idx + 1][0] - pts[idx][0])
        y = pts[idx][1] + t * (pts[idx + 1][1] - pts[idx][1])
        out.append((x, y))
    return out


def polyline_or_polygon_jump(s1: Shape, s2: Shape) -> float:
    """Measure frame-to-frame geometric jump (px) between two consecutive shapes."""
    if not s1.coords or not s2.coords:
        return 0.0
    if len(s1.coords) == len(s2.coords):
        dists = [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(s1.coords, s2.coords)]
        return max(dists)
    n = max(len(s1.coords), len(s2.coords), 8)
    r1 = _resample_points(s1.coords, n)
    r2 = _resample_points(s2.coords, n)
    dists = [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(r1, r2)]
    return max(dists)


def hungarian_min_cost(cost_matrix: list[list[float]]) -> list[tuple[int, int]]:
    """Solve rectangular linear sum assignment (min cost) in O(n^3) pure Python."""
    if not cost_matrix or not cost_matrix[0]:
        return []
    n_rows = len(cost_matrix)
    n_cols = len(cost_matrix[0])
    n = max(n_rows, n_cols)

    max_abs = max(abs(val) for row in cost_matrix for val in row)
    pad_val = max_abs + 1.0
    mat = [[pad_val] * n for _ in range(n)]
    for r in range(n_rows):
        for c in range(n_cols):
            mat[r][c] = cost_matrix[r][c]

    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = mat[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    assignment: list[tuple[int, int]] = []
    for j in range(1, n + 1):
        r = p[j] - 1
        c = j - 1
        if 0 <= r < n_rows and 0 <= c < n_cols:
            assignment.append((r, c))
    assignment.sort()
    return assignment


def shape_similarity(
    s_a: Shape,
    s_b: Shape,
    iou_thresh: float = 0.5,
    polyline_match_px: float = 15.0,
) -> tuple[bool, float]:
    """Return (is_match, score) where score is IoU for box/polygon or pixel deviation for polyline."""
    if s_a.shape_type == "box" and s_b.shape_type == "box":
        iou = box_iou(s_a.coords, s_b.coords)
        return (iou >= iou_thresh, iou)
    if s_a.shape_type == "polygon" and s_b.shape_type == "polygon":
        iou = polygon_iou(s_a.coords, s_b.coords)
        return (iou >= iou_thresh, iou)
    if s_a.shape_type == "polyline" and s_b.shape_type == "polyline":
        dev = polyline_row_deviation(s_a.coords, s_b.coords)
        if dev is None:
            return (False, float("inf"))
        return (dev <= polyline_match_px, dev)
    if s_a.shape_type == "points" and s_b.shape_type == "points" and s_a.coords and s_b.coords:
        dist = math.hypot(s_a.coords[0][0] - s_b.coords[0][0], s_a.coords[0][1] - s_b.coords[0][1])
        return (dist <= polyline_match_px, dist)
    return (False, 0.0)


def match_shapes(
    shapes_a: list[Shape],
    shapes_b: list[Shape],
    iou_thresh: float = 0.5,
    polyline_match_px: float = 15.0,
) -> tuple[list[tuple[Shape, Shape, float]], list[Shape], list[Shape]]:
    """Match shapes per (label, shape_type) using Hungarian assignment."""
    groups_a: dict[tuple[str, str], list[Shape]] = {}
    groups_b: dict[tuple[str, str], list[Shape]] = {}
    for s in shapes_a:
        groups_a.setdefault((s.label, s.shape_type), []).append(s)
    for s in shapes_b:
        groups_b.setdefault((s.label, s.shape_type), []).append(s)

    matches: list[tuple[Shape, Shape, float]] = []
    unmatched_a: list[Shape] = []
    unmatched_b: list[Shape] = []

    all_keys = sorted(set(groups_a.keys()) | set(groups_b.keys()))
    for key in all_keys:
        la = groups_a.get(key, [])
        lb = groups_b.get(key, [])
        if not la:
            unmatched_b.extend(lb)
            continue
        if not lb:
            unmatched_a.extend(la)
            continue

        _, stype = key
        is_distance = stype in {"polyline", "points"}
        big_cost = 1e6
        cost_matrix = [[big_cost] * len(lb) for _ in range(len(la))]
        raw_scores: dict[tuple[int, int], float] = {}
        valid_pairs: set[tuple[int, int]] = set()

        for i, sa in enumerate(la):
            for j, sb in enumerate(lb):
                ok, score = shape_similarity(sa, sb, iou_thresh=iou_thresh, polyline_match_px=polyline_match_px)
                raw_scores[(i, j)] = score
                if ok:
                    valid_pairs.add((i, j))
                    cost_matrix[i][j] = score if is_distance else (1.0 - score)

        pairs = hungarian_min_cost(cost_matrix)
        matched_i: set[int] = set()
        matched_j: set[int] = set()
        for i, j in pairs:
            if (i, j) in valid_pairs:
                matches.append((la[i], lb[j], raw_scores[(i, j)]))
                matched_i.add(i)
                matched_j.add(j)

        for i, sa in enumerate(la):
            if i not in matched_i:
                unmatched_a.append(sa)
        for j, sb in enumerate(lb):
            if j not in matched_j:
                unmatched_b.append(sb)

    return matches, unmatched_a, unmatched_b


def cohens_kappa(seq_a: list[str], seq_b: list[str]) -> float | None:
    """Compute Cohen's kappa for two aligned categorical sequences."""
    n = len(seq_a)
    if n == 0 or n != len(seq_b):
        return None
    categories = sorted(set(seq_a) | set(seq_b))
    agree = sum(1 for a, b in zip(seq_a, seq_b) if a == b)
    p_o = agree / n
    p_e = sum((seq_a.count(c) / n) * (seq_b.count(c) / n) for c in categories)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(1.0 - p_o) < 1e-12 else 0.0
    return (p_o - p_e) / (1.0 - p_e)


def count_attribute_flickers(values: list[str]) -> tuple[int, int]:
    """Count (flickers, total_transitions) in an ordered sequence of attribute values.

    Allows at most one transition per newly introduced distinct state; extra transitions
    (e.g., oscillating back to a previous value) count as flickers.
    """
    if len(values) < 2:
        return (0, 0)
    total_transitions = sum(1 for i in range(1, len(values)) if values[i] != values[i - 1])
    min_expected_transitions = max(0, len(set(values)) - 1)
    flickers = max(0, total_transitions - min_expected_transitions)
    return (flickers, total_transitions)
