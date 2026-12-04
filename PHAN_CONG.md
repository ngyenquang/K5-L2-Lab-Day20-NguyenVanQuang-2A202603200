# Phân công Lab Day 20

## Trạng thái
- [x] **Task 0 · Dữ liệu (xong):** 10 clip × 20 frame (4 s × 5 fps, 1280 px), 10 video YouTube Creative Commons CC BY, `check_dataset` không có lỗi QCD-25 / QCD-27.
- [ ] Upload `frames/` + `contact_sheet.jpg` lên Drive nhóm (**Phát**)
- [ ] Tạo 14 task CVAT (**Phát**, xem bảng dưới)
- [ ] Chốt tên nhóm cho tên file. Đang dùng tạm `teamQ`; đổi thì chạy lại `make_clips.py --team <tên>`

## Clip và người gán

| Clip | Cảnh | Điều kiện | Người gán | Task CVAT |
|---|---|---|---|---|
| **c01** | giao lộ có đèn (Hà Nội, gầm cầu vượt) | đêm | **overlap**: Phát, Hưng, Long | `teamQ_c01_ann1`, `_ann2`, `_ann3` |
| **c02** | giao lộ có đèn, xe máy che vạch nhiều (Hà Nội) | ngày | **overlap**: Phát, Hưng, Long | `teamQ_c02_ann1`, `_ann2`, `_ann3` |
| c03 | nhiều biển + đèn (Hà Nội) | ngày | Phát | `teamQ_c03` |
| c04 | nhiều biển + đèn đếm ngược (TP.HCM) | âm u | Phát | `teamQ_c04` |
| c05 | vạch rõ + mũi tên (Vành đai 3) | ngày | Hưng | `teamQ_c05` |
| c06 | vạch rõ, cao tốc, chữ camera in ở đáy hình | âm u | Hưng | `teamQ_c06` |
| c07 | vạch rõ (Tây Hồ) | ngày | Long | `teamQ_c07` |
| c08 | đường nhỏ không vạch (Nha Trang) | ngày | Long | `teamQ_c08` |
| c09 | đường nhỏ không vạch (TP.HCM) | đêm | Tài | `teamQ_c09` |
| c10 | đường nội khu không vạch (Ecopark) | ngày | Quang | `teamQ_c10` |

Khi làm overlap clip, mỗi annotator dùng task CVAT riêng và **không trao đổi** với nhau cho đến Task 5.

## Vai Round 1

| Người | MSHV | Vai |
|---|---|---|
| Phạm Tiến Phát | 03063 | Data lead + Annotator 1 (`ann1`) + giữ `code/` |
| Phạm Hữu Hưng | 03087 | Annotator 2 (`ann2`) |
| Lê Việt Long | 03043 | Annotator 3 (`ann3`) |
| Nguyễn Thành Tài | 03038 | Reviewer |
| Nguyễn Văn Quang | 03200 | Guideline owner (giữ repo, Sheet, form) |

## Code tự viết (`code/`, lớp không phát script)

| Script | Dùng ở | Trạng thái | Người giải thích khi coach hỏi |
|---|---|---|---|
| `fetch_sources.py` | Task 0 | xong | Phát |
| `make_clips.py` | Task 0 | xong | Phát |
| `check_dataset.py` | Task 0, 6 | xong | Phát |
| `prelabel.py` (YOLO trên CPU → CVAT video 1.1) | Task 2 | đang làm | Phát |
| `prelabel_acceptance.py` (giữ / sửa / xoá / bỏ sót) | Task 2 | đang làm | Phát + Quang |
| `iaa_video.py` (F1, kappa, ID switch, flicker) | Task 4, 6 | đang làm | Phát + Tài |

Trước khi dùng `iaa_video.py`, kiểm bằng 2 ví dụ tính tay của exit ticket: F1 = 0,67 và flicker = 2.

## Việc theo từng task

| Task | Phát | Hưng | Long | Tài | Quang |
|---|---|---|---|---|---|
| **0 · Dữ liệu** ✅ | Đã xong; upload Drive, tạo 14 task CVAT | Đọc `sources.csv`, nắm lý do loại 5 video | Đọc `sources.csv`, nắm lý do loại 5 video | Xem `contact_sheet.jpg`, sẵn sàng trả lời coach | Xem `contact_sheet.jpg`, sẵn sàng trả lời coach |
| **1 · Guideline v0** | Gán thử 1 frame | Gán thử 1 frame | Gán thử 1 frame | Ghi edge-case log (≥ 3 dòng) | Viết guideline v0: 4–5 lớp + lý do, 5 quy tắc video, vùng không gán (chữ/logo ở đáy c06, nắp capo c06/c08) |
| **2 · Pre-label** | Chạy `prelabel.py` trên c03 (giao lộ), import CVAT | Đếm giữ/sửa/xoá/bỏ sót 5 track | Đếm giữ/sửa/xoá/bỏ sót 5 track | Ghi 3 chỗ model bỏ sót vào log | Viết `prelabel_report.md` |
| **3 · Round 1** | c01, c02 rồi c03, c04 | c01, c02 rồi c05, c06 | c01, c02 rồi c07, c08 | Gán c09, rồi kiểm chéo clip riêng, ghi mã QC | Gán c10, giữ tên file export |
| **4 · IAA v0** | Chạy `iaa_video`, điền Sheet lớp | Tìm 3 chỗ thấp nhất | Tìm 3 chỗ thấp nhất | Đối chiếu số liệu | Viết `iaa_report.md` (phần v0) |
| **5 · Triage + form** | Gửi 1 form | Gửi 1 form | Gửi 1 form | Chốt `edge_cases.csv` (≥ 5 ca, loại A–D) | Guideline v1 + `changelog.md` (mỗi dòng ghi CR-id) |

Mỗi form phải có: clip + frame, quy tắc đang dùng, quy tắc đề xuất, ảnh hưởng (lớp, số track). Ảnh đính kèm phải làm mờ biển số và mặt người.

## Round 2 (Task 6): đổi vai

| Người | Vai Round 2 | Việc |
|---|---|---|
| Quang | Guideline owner → **Reviewer** | Chốt team-gold cho c01, c02 |
| Tài | Reviewer → **Guideline owner** | Viết `decision.md` (memo 5 dòng) và `qc2_sheet.csv` |
| Hưng, Long | Annotator → **QA** | 8′ sửa overlap của mình theo v1, rồi mỗi người kiểm ≥ 30 nhãn trên clip riêng **của người khác** (tổng ≥ 60) |
| Phát | Data lead | 8′ sửa overlap theo v1; chạy IAA v1, so với team-gold, kiểm QCD-25…27 |

Quy tắc quyết định: ≥ 1 lỗi nặng → Rework (QCD-25 thiếu nguồn → Hold); lỗi chính > 5% → Rework; còn ca chờ duyệt → Hold; còn lại → Release.

## Task 7 và nộp bài
- Quang + Tài làm 5 slide (Quang trình bày). Phát, Hưng, Long cấp số liệu và 2 ảnh edge case đã làm mờ.
- Mỗi người tự làm exit ticket lúc 12:50.
- **Không commit** `raw/`, `frames/` và ảnh chưa làm mờ lên repo, vì repo đang public. Dữ liệu chỉ để trên Drive của nhóm.
