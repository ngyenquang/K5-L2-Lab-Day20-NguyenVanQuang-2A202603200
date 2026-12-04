# Lab Ngày 20: Xưởng nhãn video Road/SVM (`K5-L2-Lab-Day20-NguyenVanQuang-2A202603200`)

**Học viên:** Nguyễn Văn Quang · **MSSV:** `2A202603200`

Repo này chứa bộ công cụ Python (chỉ dùng thư viện chuẩn) và các biểu mẫu chuẩn bị cho buổi thực hành **Xưởng nhãn video Road/SVM**.

## 1. Mục tiêu buổi thực hành
Các nhóm 4–5 người dựng quy trình gán nhãn hoàn chỉnh trên video lái xe (clip 10 s, 5 fps = 50 frame/clip):
1. Dựng **Guideline v0** một trang từ Road v2.0 (chọn 4–5 lớp cốt lõi).
2. Dùng **pre-label model** và đo `accept / edit / delete / missed` theo từng track.
3. Gán nhãn chuỗi video nhất quán (Round 1 độc lập trên **overlap clip** và clip riêng).
4. Đo đồng thuận giữa các annotator (**IAA v0**: F1 theo IoU, độ lệch polyline, Cohen's kappa, ID switch, flicker).
5. Triage bất đồng, ghi **edge-case log**, gửi **form đề xuất cập nhật guideline** để coach duyệt và cập nhật **Guideline v1 + changelog**.
6. Đổi vai ở Round 2, adjudicate overlap clip thành **team-gold**, chạy **QA mẫu (Phiếu QC 2 mở rộng)** và ra quyết định **Release / Hold / Rework**.
7. Trình bày kết quả quy trình trong 4 phút bằng khuôn 5 slide.

## 2. Lớp nhãn Road v2.0 (chọn 4–5 lớp cốt lõi)
Nhãn là **phần tử đường**:
- `lane` (polyline)
- `road_curb` (polyline/polygon)
- `crosswalk` (polygon)
- `drivable` (polygon)
- `traffic_light` (box + thuộc tính `color`)
- `traffic_sign` (box + thuộc tính `group`)
- `stop_line` (polyline)
- `road_arrow` (polygon)
- `road_text` (polygon)

> **Lưu ý:** Không gán xe máy, ô tô, xe tải, bus, người đi bộ, người đi xe đạp.

## 3. Quy ước đặt tên file export CVAT
- Format: **CVAT for video 1.1** (`.xml`).
- Tên file trong `submission/cvat_export/`:
  - Overlap clip / clip riêng từng người: `team_clip_annotator.xml` (ví dụ: `nhom1_clip01_an.xml`).
  - Bản chuẩn nhóm sau adjudicate: `team_overlap_gold.xml`.

## 4. Quy tắc QA video (QCV-21..24) & quyết định Release / Hold / Rework
Ngoài các mã QC1-01…QC1-12 và QC2-13…QC2-20, video có thêm 4 mã kiểm tra:

| Mã | Nhóm | Kiểm tra | Mức |
| :--- | :--- | :--- | :--- |
| `QCV-21` | ID | Cùng vật thể một ID xuyên suốt clip; không gộp hai vật thể một ID | chính |
| `QCV-22` | Thuộc tính | Không flicker: đổi thuộc tính chỉ khi đổi thật | chính |
| `QCV-23` | Hình học | Polyline/polygon không giật > 10 px giữa hai frame liền kề (không do chuyển động xe) | nhẹ |
| `QCV-24` | Vòng đời track | Track bắt đầu/kết thúc đúng lúc vào/ra khung; bị che thì dùng `occluded` | chính |

**Luật quyết định:**
- Mẫu kiểm `< 60` nhãn → kiểm thêm cho đủ ≥ 60 nhãn.
- `>= 1` lỗi **nặng** → **Rework**.
- Lỗi **chính** `> 5%` số nhãn kiểm → **Rework**.
- Còn ca mơ hồ chưa được duyệt → **Hold**.
- Còn lại → **Release**.

## 5. Cách chạy các script hỗ trợ

Tất cả script chỉ dùng **Python 3 Standard Library** (riêng `make_clips.py` gọi `ffmpeg`/`ffprobe` khi chạy thật):

```powershell
# 1. Tự kiểm tra bộ công cụ trên dữ liệu tổng hợp
make selftest
# Hoặc chạy trực tiếp bằng Python trên Windows:
python -m unittest discover -s tests -v

# 2. Đo đồng thuận (IAA) từ 2+ file CVAT XML của overlap clip
python scripts/iaa_video.py submission/cvat_export/nhom1_clip01_an.xml submission/cvat_export/nhom1_clip01_binh.xml --md submission/iaa_report.md

# 3. Đánh giá pre-label theo track
python scripts/prelabel_acceptance.py --prelabel pre.xml --reviewed rev.xml --md submission/prelabel_report.md

# 4. Kiểm tra tự động QCV-21..24 trên 1 file XML
python scripts/check_tracks.py submission/cvat_export/nhom1_clip01_an.xml

# 5. So sánh annotator với team-gold và ra quyết định QA từ qc2_sheet.csv
python scripts/gold_compare.py --gold submission/cvat_export/nhom1_overlap_gold.xml --annotators submission/cvat_export/nhom1_clip01_an.xml --qc submission/qc2_sheet.csv --team "Nhóm 1" --md submission/decision.md

# 6. Cắt clip 10s @ 5fps, 1280px bằng ffmpeg (thêm --dry-run để xem trước lệnh)
python scripts/make_clips.py cut raw_video.mp4 --start 00:01:10 --output clips/clip_01.mp4 --dry-run
```

## 6. Danh mục nộp bài của nhóm (thư mục `submission/`)
1. `guideline_v0.pdf` và `guideline_v1.pdf` kèm `changelog.md` (dùng mẫu trong `templates/`).
2. `cvat_export/`: export CVAT video 1.1 của từng clip và file `team-gold`.
3. `iaa_report.md`: số liệu đồng thuận v0 và v1.
4. `prelabel_report.md`: model dùng, accept / edit / delete / missed, 3 chỗ model bỏ sót.
5. `edge_cases.csv` (≥ 5 ca) và ID các form đề xuất đã gửi (≥ 3 form).
6. `qc2_sheet.csv` (≥ 60 nhãn) + `decision.md` (memo quyết định 5 dòng).
7. `present.pdf`: slide trình bày theo khuôn 5 slide.

> **Lưu ý Git:** Không commit video thô (`.mp4`, `.avi`, `.mov`, `.mkv`) vào repo. File `.gitignore` đã chặn sẵn các định dạng này.
