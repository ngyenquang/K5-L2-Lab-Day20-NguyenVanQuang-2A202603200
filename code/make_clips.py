"""Cắt mỗi video trong sources.csv thành 20 frame (4 s x 5 fps, rộng 1280 px) và tạo contact sheet.

frames/cXX/<team>_cXX_001.jpg ... _020.jpg
frames/contact/cXX.jpg      lưới 5x4 của từng clip
contact_sheet.jpg           mỗi clip một hàng (5 frame: 1, 5, 10, 15, 20) để cả nhóm xem nhanh

Chạy: python code/make_clips.py --team nhomQ
"""
import argparse
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont

from common import FRAMES, RAW, ROOT, ffmpeg_bin, hms_to_seconds, read_sources

N_FRAMES, FPS, WIDTH = 20, 5, 1280


def duration(path):
    out = subprocess.run([ffmpeg_bin("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)["format"]["duration"])


def cut(row, team):
    clip = row["clip_id"]
    src = RAW / row["video_file"]
    start = hms_to_seconds(row["start_time"])
    # raw/ do fetch_sources.py tải chỉ là đoạn đã cắt sẵn từ start_time -> cắt từ giây 0.
    # Video tự quay để nguyên file -> cắt từ start_time.
    offset = start if duration(src) > start + N_FRAMES / FPS else 0
    out_dir = FRAMES / clip
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()
    subprocess.run([ffmpeg_bin(), "-v", "error", "-y", "-ss", str(offset), "-i", str(src),
                    "-vf", f"fps={FPS},scale={WIDTH}:-2", "-frames:v", str(N_FRAMES), "-q:v", "2",
                    str(out_dir / f"{team}_{clip}_%03d.jpg")], check=True)
    files = sorted(out_dir.glob("*.jpg"))
    print(f"{clip}: {len(files)} frame (offset {offset:.0f}s)")
    return files


def grid(images, cols, thumb_w, label=None):
    w, h = images[0].size
    th = int(h * thumb_w / w)
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, rows * th))
    for i, im in enumerate(images):
        sheet.paste(im.resize((thumb_w, th)), ((i % cols) * thumb_w, (i // cols) * th))
    if label:
        try:  # font có dấu tiếng Việt; không có thì dùng font mặc định
            font = ImageFont.truetype("arial.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
        ImageDraw.Draw(sheet).text((6, 4), label, fill=(255, 255, 0), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    return sheet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", required=True, help="tên nhóm dùng trong tên file frame")
    args = ap.parse_args()
    (FRAMES / "contact").mkdir(parents=True, exist_ok=True)
    rows_img = []
    for row in read_sources():
        if not (RAW / row["video_file"]).exists():
            print(f"{row['clip_id']}: THIẾU raw/{row['video_file']}")
            continue
        files = cut(row, args.team)
        ims = [Image.open(f).convert("RGB") for f in files]
        grid(ims, 5, 320).save(FRAMES / "contact" / f"{row['clip_id']}.jpg", quality=85)
        pick = [ims[i] for i in (0, 4, 9, 14, 19) if i < len(ims)]
        rows_img.append(grid(pick, 5, 256, f"{row['clip_id']} | {row['scene']} | {row['conditions']}"
                             + (" | OVERLAP" if row["overlap"] == "yes" else "")))
    if rows_img:
        w = max(r.width for r in rows_img)
        sheet = Image.new("RGB", (w, sum(r.height for r in rows_img)))
        y = 0
        for r in rows_img:
            sheet.paste(r, (0, y))
            y += r.height
        sheet.save(ROOT / "contact_sheet.jpg", quality=85)
        print("-> contact_sheet.jpg")


if __name__ == "__main__":
    main()
