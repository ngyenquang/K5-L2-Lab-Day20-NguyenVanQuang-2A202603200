"""Shared helpers: repo paths, ffmpeg lookup, sources.csv reader."""
import csv
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
FRAMES = ROOT / "frames"
SOURCES = ROOT / "sources.csv"

SOURCE_COLUMNS = ["clip_id", "video_file", "source_type", "url_or_owner", "licence_or_consent",
                  "recorded_date", "location", "start_time", "scene", "conditions", "overlap", "note"]
ALLOWED_SOURCE_TYPES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}


def ffmpeg_bin(name="ffmpeg"):
    """ffmpeg/ffprobe from $FFMPEG_DIR, else PATH."""
    d = os.environ.get("FFMPEG_DIR")
    if d:
        return str(Path(d) / (name + (".exe" if os.name == "nt" else "")))
    found = shutil.which(name)
    if not found:
        raise SystemExit(f"Không tìm thấy {name}. Cài ffmpeg hoặc đặt biến FFMPEG_DIR.")
    return found


def read_sources(path=SOURCES):
    # utf-8-sig: đọc được cả file có BOM (lưu từ Excel) lẫn không BOM
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def hms_to_seconds(s):
    """'00:01:23' hoặc '01:23' -> 83.0"""
    total = 0.0
    for part in s.strip().split(":"):
        total = total * 60 + float(part)
    return total
