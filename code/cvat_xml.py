"""Đọc file CVAT for video 1.1 thành dict track -> {frame: shape}.

Mỗi <track id label> chứa các <box>/<polyline>/<polygon>/<points> theo frame, kèm <attribute>.
Bỏ qua shape có outside="1" (vật đã ra khỏi khung). CVAT export ghi đủ mọi frame (cả frame nội suy, keyframe="0").
"""
import xml.etree.ElementTree as ET

SHAPE_TAGS = ("box", "polyline", "polygon", "points")


def _geom(el):
    if el.tag == "box":
        return tuple(float(el.get(k)) for k in ("xtl", "ytl", "xbr", "ybr"))
    return [tuple(map(float, p.split(","))) for p in el.get("points").split(";")]


def load_tracks(path):
    """-> list of {id, label, type, frames: {f: {geom, occluded, attrs}}}"""
    root = ET.parse(path).getroot()
    tracks = []
    for tr in root.iter("track"):
        t = {"id": int(tr.get("id")), "label": tr.get("label"), "type": None, "frames": {}}
        for el in tr:
            if el.tag not in SHAPE_TAGS or el.get("outside") == "1":
                continue
            t["type"] = el.tag
            t["frames"][int(el.get("frame"))] = {
                "geom": _geom(el),
                "occluded": el.get("occluded") == "1",
                "attrs": {a.get("name"): (a.text or "") for a in el.findall("attribute")},
            }
        if t["frames"]:
            tracks.append(t)
    return tracks


def box_iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def center_dist(a, b):
    """khoảng cách tâm hai box, chia cho chiều cao box lớn hơn (đơn vị: 'số lần chiều cao box')"""
    ca = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2)
    cb = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    h = max(a[3] - a[1], b[3] - b[1], 1.0)
    return ((ca[0] - cb[0]) ** 2 + (ca[1] - cb[1]) ** 2) ** 0.5 / h
