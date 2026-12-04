"""Kiểm quy cách dữ liệu (QCD-25 nguồn, QCD-27 quy cách) trên sources.csv và frames/.

QCD-25: mỗi clip có dòng sources.csv, source_type hợp lệ, có URL/chủ và giấy phép/đồng ý.
QCD-27: đúng 20 frame, rộng 1280 px, tên <team>_cXX_001..020.jpg liên tục, không có frame trùng (md5).
Thêm: đủ 2 overlap clip và đủ 4 loại cảnh bắt buộc (mỗi loại >= 2).

Chạy: python code/check_dataset.py      (thoát mã 1 nếu có lỗi)
"""
import hashlib
import re
import sys

from PIL import Image

from common import ALLOWED_SOURCE_TYPES, FRAMES, SOURCE_COLUMNS, read_sources

N_FRAMES, WIDTH = 20, 1280
REQUIRED_SCENES = ["giao lộ có đèn", "vạch rõ", "hẻm–vạch mờ", "nhiều biển"]


def main():
    errors = []
    rows = read_sources()
    missing_cols = [c for c in SOURCE_COLUMNS if c not in rows[0]]
    if missing_cols:
        errors.append(f"QCD-25 sources.csv thiếu cột: {missing_cols}")

    for r in rows:
        clip = r["clip_id"]
        # --- QCD-25: nguồn ---
        if r["source_type"] not in ALLOWED_SOURCE_TYPES:
            errors.append(f"QCD-25 {clip}: source_type '{r['source_type']}' không hợp lệ")
        if not r["url_or_owner"].strip():
            errors.append(f"QCD-25 {clip}: thiếu url_or_owner")
        if not r["licence_or_consent"].strip():
            errors.append(f"QCD-25 {clip}: thiếu licence_or_consent")
        # --- QCD-27: quy cách frame ---
        files = sorted((FRAMES / clip).glob("*.jpg"))
        if len(files) != N_FRAMES:
            errors.append(f"QCD-27 {clip}: có {len(files)} frame, cần {N_FRAMES}")
        hashes = {}
        for i, f in enumerate(files, 1):
            m = re.fullmatch(rf"(.+)_{clip}_(\d{{3}})\.jpg", f.name)
            if not m or int(m.group(2)) != i:
                errors.append(f"QCD-27 {clip}: tên/thứ tự sai ở {f.name} (mong đợi số {i:03d})")
            with Image.open(f) as im:
                if im.width != WIDTH:
                    errors.append(f"QCD-27 {clip}: {f.name} rộng {im.width}px")
            h = hashlib.md5(f.read_bytes()).hexdigest()
            if h in hashes:
                errors.append(f"QCD-27 {clip}: {f.name} trùng hệt {hashes[h]}")
            hashes[h] = f.name

    overlap = [r["clip_id"] for r in rows if r["overlap"].strip().lower() == "yes"]
    if len(overlap) != 2:
        errors.append(f"Cần đúng 2 overlap clip, đang có {overlap}")
    for s in REQUIRED_SCENES:
        n = sum(r["scene"] == s for r in rows)
        if n < 2:
            errors.append(f"Loại cảnh '{s}' chỉ có {n} clip (cần >= 2)")

    print(f"{len(rows)} clip, overlap = {overlap}")
    for s in REQUIRED_SCENES:
        print(f"  {s}: {[r['clip_id'] for r in rows if r['scene'] == s]}")
    print("conditions:", {r["clip_id"]: r["conditions"] for r in rows})
    if errors:
        print(f"\n{len(errors)} LỖI:")
        print("\n".join("  " + e for e in errors))
        sys.exit(1)
    print("\nOK - không có lỗi QCD-25 / QCD-27")


if __name__ == "__main__":
    main()
