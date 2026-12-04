"""Prepare 10s @ 5fps, 1280px video clips and contact sheets using ffmpeg/ffprobe."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import sys


def build_probe_cmd(input_path: str | Path) -> list[str]:
    """Build ffprobe command to inspect stream duration, resolution, and fps."""
    return [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=width,height,r_frame_rate",
        "-of",
        "default=noprint_wrappers=1",
        str(input_path),
    ]


def build_cut_cmd(
    input_path: str | Path,
    start: str | float,
    output_path: str | Path,
    duration: float = 10.0,
    fps: int = 5,
    width: int = 1280,
    crf: int = 20,
) -> list[str]:
    """Build ffmpeg command to cut a muted 10s clip at 5 fps, 1280 px wide."""
    return [
        "ffmpeg",
        "-y",
        "-ss",
        str(start),
        "-t",
        str(duration),
        "-i",
        str(input_path),
        "-vf",
        f"fps={fps},scale={width}:-2",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        str(crf),
        str(output_path),
    ]


def build_contact_sheet_cmd(
    input_path: str | Path,
    output_path: str | Path,
    fps: float = 1.0,
    width: int = 320,
    cols: int = 5,
    rows: int = 2,
) -> list[str]:
    """Build ffmpeg command to render a tiled contact sheet image."""
    return [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-vf",
        f"fps={fps},scale={width}:-2,tile={cols}x{rows}",
        "-frames:v",
        "1",
        str(output_path),
    ]


def _run_cmd(cmd: list[str], dry_run: bool = False) -> int:
    print("CMD:", " ".join(cmd))
    if dry_run:
        return 0
    exe = cmd[0]
    if shutil.which(exe) is None:
        raise FileNotFoundError(
            f"Không tìm thấy `{exe}` trong PATH. Hãy cài ffmpeg/ffprobe hoặc chạy với --dry-run để xem lệnh."
        )
    proc = subprocess.run(cmd, check=False)
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Công cụ cắt clip 10s @ 5fps và tạo contact sheet bằng ffmpeg.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_probe = sub.add_parser("probe", help="Xem thông tin độ dài, phân giải, fps của video.")
    p_probe.add_argument("input", help="Đường dẫn video.")
    p_probe.add_argument("--dry-run", action="store_true", help="Chỉ in lệnh, không chạy ffmpeg/ffprobe.")

    p_cut = sub.add_parser("cut", help="Cắt 1 clip 10s, 5fps, 1280px, bỏ tiếng.")
    p_cut.add_argument("input", help="Video gốc.")
    p_cut.add_argument("--start", required=True, help="Thời điểm bắt đầu (giây hoặc HH:MM:SS).")
    p_cut.add_argument("--output", required=True, help="Đường dẫn file clip đầu ra.")
    p_cut.add_argument("--duration", type=float, default=10.0, help="Độ dài clip (giây, mặc định: 10).")
    p_cut.add_argument("--fps", type=int, default=5, help="FPS đầu ra (mặc định: 5).")
    p_cut.add_argument("--width", type=int, default=1280, help="Chiều rộng px (mặc định: 1280).")
    p_cut.add_argument("--crf", type=int, default=20, help="Chất lượng x264 CRF (mặc định: 20).")
    p_cut.add_argument("--dry-run", action="store_true", help="Chỉ in lệnh, không chạy ffmpeg.")

    p_batch = sub.add_parser("batch", help="Cắt hàng loạt từ file CSV manifest (cột: input,start,output[,duration]).")
    p_batch.add_argument("--manifest", required=True, help="Đường dẫn file CSV.")
    p_batch.add_argument("--out-dir", default="clips", help="Thư mục đầu ra mặc định nếu output là tên file.")
    p_batch.add_argument("--dry-run", action="store_true", help="Chỉ in lệnh, không chạy ffmpeg.")

    p_cs = sub.add_parser("contact-sheet", help="Tạo ảnh contact sheet tổng quan cho 1 clip.")
    p_cs.add_argument("input", help="Đường dẫn clip.")
    p_cs.add_argument("--output", required=True, help="Ảnh đầu ra (ví dụ: sheet.jpg).")
    p_cs.add_argument("--fps", type=float, default=1.0, help="Số frame lấy mỗi giây (mặc định: 1.0).")
    p_cs.add_argument("--width", type=int, default=320, help="Chiều rộng mỗi ô ảnh (mặc định: 320).")
    p_cs.add_argument("--cols", type=int, default=5, help="Số cột (mặc định: 5).")
    p_cs.add_argument("--rows", type=int, default=2, help="Số hàng (mặc định: 2).")
    p_cs.add_argument("--dry-run", action="store_true", help="Chỉ in lệnh, không chạy ffmpeg.")

    args = parser.parse_args(argv)

    if args.command == "probe":
        return _run_cmd(build_probe_cmd(args.input), dry_run=args.dry_run)

    if args.command == "cut":
        out_path = Path(args.output)
        if not args.dry_run:
            out_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = build_cut_cmd(
            args.input,
            start=args.start,
            output_path=out_path,
            duration=args.duration,
            fps=args.fps,
            width=args.width,
            crf=args.crf,
        )
        return _run_cmd(cmd, dry_run=args.dry_run)

    if args.command == "batch":
        out_dir = Path(args.out_dir)
        if not args.dry_run:
            out_dir.mkdir(parents=True, exist_ok=True)
        with Path(args.manifest).open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                inp = row["input"].strip()
                start = row["start"].strip()
                raw_out = row["output"].strip()
                dur = float(row.get("duration") or 10.0)
                out_path = Path(raw_out) if Path(raw_out).is_absolute() or "/" in raw_out or "\\" in raw_out else (out_dir / raw_out)
                cmd = build_cut_cmd(inp, start=start, output_path=out_path, duration=dur)
                rc = _run_cmd(cmd, dry_run=args.dry_run)
                if rc != 0:
                    return rc
        return 0

    if args.command == "contact-sheet":
        cmd = build_contact_sheet_cmd(
            args.input,
            output_path=args.output,
            fps=args.fps,
            width=args.width,
            cols=args.cols,
            rows=args.rows,
        )
        return _run_cmd(cmd, dry_run=args.dry_run)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
