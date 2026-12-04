"""Tải đoạn video Creative Commons theo sources.csv vào raw/.

Chỉ tải dòng có source_type = creative_commons VÀ đã ghi licence_or_consent (ghi giấy phép trước, tải sau).
Chỉ tải đoạn [start_time, start_time + 6 s] để khỏi kéo cả video dài; raw/vXX.mp4 khi đó bắt đầu đúng tại start_time.

Chạy: python code/fetch_sources.py            (cần yt-dlp: pip install yt-dlp)
"""
import re
import subprocess
import sys
from pathlib import Path

from common import RAW, ffmpeg_bin, hms_to_seconds, read_sources

SECTION_SECONDS = 6  # cần 4 s, lấy dư 2 s


def main():
    RAW.mkdir(exist_ok=True)
    ffdir = str(Path(ffmpeg_bin()).parent)
    for row in read_sources():
        out = RAW / row["video_file"]
        if row["source_type"] != "creative_commons":
            continue
        if not row["licence_or_consent"].strip():
            print(f"{row['clip_id']}: BỎ QUA - chưa ghi giấy phép")
            continue
        if out.exists():
            print(f"{row['clip_id']}: đã có {out.name}")
            continue
        url = re.search(r"https?://\S+", row["url_or_owner"]).group(0)
        start = hms_to_seconds(row["start_time"])
        cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings", "--quiet",
               "-f", "bv*[height<=1080][vcodec^=avc1]/bv*[height<=1080]",
               "--download-sections", f"*{start}-{start + SECTION_SECONDS}",
               "--force-keyframes-at-cuts",  # cắt đúng giây, không lệch về keyframe trước
               "--ffmpeg-location", ffdir,
               "-o", str(out), url]
        print(f"{row['clip_id']}: tải {url} từ {row['start_time']}")
        if subprocess.run(cmd).returncode != 0:
            print(f"{row['clip_id']}: LỖI tải - kiểm tra lại URL/định dạng")


if __name__ == "__main__":
    main()
