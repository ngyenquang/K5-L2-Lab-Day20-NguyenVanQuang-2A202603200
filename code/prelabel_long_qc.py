"""Structural checks and a timeline for CVAT 1.1 pre-label tracks."""

import math
from collections import Counter, defaultdict
from itertools import combinations
from xml.etree import ElementTree as ET

from cvat_xml import _geom, box_iou, center_dist

GEOMETRY = {"rectangle": "box", "polygon": "polygon", "polyline": "polyline"}


def interpolate(a, b, weight, kind):
    def mix(x, y):
        return x + weight * (y - x)

    if kind == "box":
        return tuple(mix(x, y) for x, y in zip(a, b))
    if len(a) != len(b):
        return a if weight < 0.5 else b
    return [(mix(x, xx), mix(y, yy)) for (x, y), (xx, yy) in zip(a, b)]


def visible_frames(shapes, kind, count):
    """Approximate CVAT interpolation for previews and QC diagnostics."""
    attrs = {}
    for i, (frame, geom, outside, changes) in enumerate(shapes):
        attrs.update(changes)
        if outside:
            continue
        stop, target = shapes[i + 1][:2] if i + 1 < len(shapes) else (count, geom)
        for f in range(frame, stop):
            yield f, interpolate(geom, target, (f - frame) / (stop - frame), kind), dict(attrs)


def validate(path, schema, sizes):
    issues, visible, counts = [], defaultdict(list), Counter()

    def flag(level, code, message):
        issues.append(dict(level=level, code=code, message=message))

    def result():
        levels = {issue['level'] for issue in issues}
        status = next((level for level in ('ERROR', 'WARNING') if level in levels), 'PASS')
        return dict(status=status, issues=issues, tracks={label: counts[label] for label in schema},
                    frame_labels={label: sum(item[1] == label for items in visible.values() for item in items)
                                  for label in schema})

    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError) as exc:
        flag('ERROR', 'XML', str(exc))
        return result(), visible
    if (root.tag != 'annotations' or root.findtext('version') != '1.1'
            or root.findtext('meta/task/size') != str(len(sizes))
            or root.find('image') is not None):
        flag('ERROR', 'FORMAT', 'Expected CVAT video XML 1.1 and a matching frame count.')
    ids, tracks = set(), []
    for track in root.findall('track'):
        tid, label = track.get('id', ''), track.get('label')
        prefix = f'track {tid} ({label})'
        try:
            ident = int(tid)
            if ident < 0 or ident in ids:
                raise ValueError('track ID duplicated or negative')
            ids.add(ident)
            spec = schema[label]
            kind = GEOMETRY[spec['type']]
            allowed = {attr['name']: attr for attr in spec['attributes']}
            shapes, attrs = [], {}
            previous = -1
            for el in track:
                frame = int(el.get('frame', ''))
                if not previous < frame < len(sizes) or el.tag != kind:
                    raise ValueError(f'frame {frame}: frame index/order or geometry invalid')
                previous = frame
                if any(el.get(key) not in ('0', '1') for key in ('keyframe', 'outside', 'occluded')):
                    raise ValueError(f'frame {frame}: invalid CVAT flags')
                outside = el.get('outside') == '1'
                if (not shapes or outside or shapes[-1][2]) and el.get('keyframe') != '1':
                    raise ValueError(f'frame {frame}: expected keyframe at track transition')
                geom = _geom(el)
                w, h = sizes[frame]
                points = [geom[:2], geom[2:]] if kind == 'box' else geom
                if any(not (math.isfinite(x) and math.isfinite(y) and 0 <= x <= w and 0 <= y <= h)
                       for x, y in points):
                    raise ValueError(f'frame {frame}: coordinate outside {w}x{h}')
                if kind == 'box' and (geom[0] >= geom[2] or geom[1] >= geom[3]):
                    raise ValueError(f'frame {frame}: box has no positive area')
                if kind == 'polygon':
                    area = sum(x * yy - xx * y for (x, y), (xx, yy) in zip(points, points[1:] + points[:1]))
                    if len(set(points)) < 3 or abs(area) < 1e-6:
                        raise ValueError(f'frame {frame}: degenerate polygon')
                if kind == 'polyline' and len(set(points)) < 2:
                    raise ValueError(f'frame {frame}: degenerate polyline')
                changes = {}
                for node in el:
                    name, value = node.get('name'), node.text
                    if (node.tag != 'attribute' or name not in allowed or name in changes
                            or value not in allowed[name]['values']):
                        raise ValueError(f'frame {frame}: invalid attribute {name}={value}')
                    if name in attrs and not allowed[name]['mutable'] and attrs[name] != value:
                        raise ValueError(f'frame {frame}: immutable attribute {name} changed')
                    changes[name] = value
                attrs.update(changes)
                shapes.append((frame, geom, outside, changes))
            if not shapes or shapes[0][2] or all(shape[2] for shape in shapes):
                raise ValueError('track must start with a visible shape')
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            flag('ERROR', 'TRACK', f'{prefix}: {exc}')
            continue
        counts[label] += 1
        timeline = list(visible_frames(shapes, kind, len(sizes)))
        for frame, geom, attrs in timeline:
            visible[frame].append((ident, label, kind, geom, attrs))
        tracks.append((ident, label, kind, timeline))
        if (set(allowed) - timeline[0][2].keys()):
            flag('WARNING', 'ATTRIBUTE_MISSING', f'{prefix}: review attributes at first visible frame.')
        if len(timeline) < 3:
            flag('WARNING', 'SHORT_TRACK', f'{prefix}: only {len(timeline)} visible frame(s).')
        if kind == 'box' and any(min(g[2] - g[0], g[3] - g[1]) < 12 for _, g, _ in timeline):
            flag('WARNING', 'SMALL_BOX', f'{prefix}: box falls below 12 px on a visible frame.')
        if kind == 'box' and any(f == p + 1 and center_dist(a, b) > 1.5
                                 for (p, a, _), (f, b, _) in zip(timeline, timeline[1:])):
            flag('WARNING', 'BOX_JUMP', f'{prefix}: review abrupt motion or an ID switch.')
        if label == 'traffic_light':
            colors = [(f, a.get('color')) for f, _, a in timeline]
            if any(k == i + 2 and x and x == z and x != y
                   for (i, x), (_, y), (k, z) in zip(colors, colors[1:], colors[2:])):
                flag('WARNING', 'FLICKER', f'{prefix}: color changes and immediately reverts.')
    duplicates, nested_boxes = defaultdict(list), defaultdict(list)
    for frame, items in visible.items():
        for a, b in combinations(items, 2):
            if a[1] != b[1]:
                continue
            pair = (a[1], *sorted((a[0], b[0])))
            if a[3] == b[3] or (a[2] == 'box' and box_iou(a[3], b[3]) >= 0.85):
                duplicates[pair].append(frame)
            elif a[2] == 'box':
                x1, y1, x2, y2 = a[3]
                xx1, yy1, xx2, yy2 = b[3]
                areas = (x2 - x1) * (y2 - y1), (xx2 - xx1) * (yy2 - yy1)
                intersection = max(0, min(x2, xx2) - max(x1, xx1)) * max(0, min(y2, yy2) - max(y1, yy1))
                if intersection >= 0.9 * min(areas):
                    nested_boxes[pair].append(frame)
    for (label, a, b), frames in duplicates.items():
        flag('WARNING', 'DUPLICATE', f'{label} tracks {a}, {b}: near-identical at frames {sorted(frames)}.')
    for (label, a, b), frames in nested_boxes.items():
        flag('WARNING', 'NESTED_BOX', f'{label} tracks {a}, {b}: one box nearly contains the other at frames {sorted(frames)}.')
    for a, b in combinations(tracks, 2):
        if a[1] != b[1] or a[2] != 'box':
            continue
        a, b = sorted((a, b), key=lambda t: t[3][0][0])
        last, rect, _ = a[3][-1]
        start, next_rect, _ = b[3][0]
        if 0 < start - last <= 3 and box_iou(rect, next_rect) >= 0.45:
            flag('WARNING', 'FRAGMENT', f'{a[1]} tracks {a[0]}, {b[0]}: review possible fragmented ID.')
    if not counts:
        flag('WARNING', 'EMPTY', 'No pre-label tracks in this clip.')
    return result(), visible
