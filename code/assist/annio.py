"""Đường dẫn chung của bộ công cụ hỗ trợ gán + đọc/ghi file CVAT for video 1.1.

Ghi: list track {label, type, frames: {f: {geom, attrs, occluded}}}. Mỗi frame có trong 'frames' là keyframe;
sau frame cuối (nếu < 19) thêm 1 shape outside=1; khoảng trống giữa hai đoạn của cùng track cũng mở outside=1.
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import FRAMES, ROOT  # noqa: E402
from cvat_xml import load_tracks  # noqa: E402,F401

CACHE = ROOT / "prelabel_cache"      # mặt nạ Mask2Former do code/prelabel.py --m2f lưu (không commit)
BASE = ROOT / "prelabel_eval"        # pre-label export từ CVAT ngay sau khi import
OUT = ROOT / "assist_out"            # file build + ảnh soát (không commit: ảnh có biển số, mặt người)
N = 20


def frame_path(clip, f):
    return FRAMES / clip / f"teamQ_{clip}_{f + 1:03d}.jpg"


def _shape(tag, f, s, outside=0):
    g = s["geom"]
    head = (f'      <{tag} frame="{f}" keyframe="1" outside="{outside}" '
            f'occluded="{int(bool(s.get("occluded")))}" z_order="0"')
    if tag == "box":
        head += ' xtl="%.2f" ytl="%.2f" xbr="%.2f" ybr="%.2f">' % tuple(g)
    else:
        head += ' points="%s">' % ";".join("%.2f,%.2f" % (x, y) for x, y in g)
    attrs = "".join(f'\n        <attribute name="{k}">{escape(v)}</attribute>' for k, v in s.get("attrs", {}).items())
    return head + attrs + f"\n      </{tag}>"


def save(tracks, path):
    out = ["<?xml version='1.0' encoding='utf-8'?>", "<annotations>", "  <version>1.1</version>",
           "  <meta><task><size>20</size></task></meta>"]
    for i, t in enumerate(tracks):
        tag = t["type"]
        out.append(f'  <track id="{i}" label="{t["label"]}" source="manual">')
        fs = sorted(t["frames"])
        for k, f in enumerate(fs):
            out.append(_shape(tag, f, t["frames"][f]))
            nxt = fs[k + 1] if k + 1 < len(fs) else None
            if (nxt is None and f < N - 1) or (nxt is not None and nxt > f + 1):
                out.append(_shape(tag, f + 1, t["frames"][f], outside=1))
        out.append("  </track>")
    out.append("</annotations>")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")
