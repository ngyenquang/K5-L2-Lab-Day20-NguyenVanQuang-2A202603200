# Quản lý phân công & tiến độ nhóm — Lab Day 20 (Xưởng nhãn video Road/SVM)

## Mục lục
1. [Tổng quan dự án](#1-tổng-quan-dự-án)
2. [Phân công thành viên](#2-phân-công-thành-viên)
3. [Phân chia clip](#3-phân-chia-clip)
4. [Quy trình phối hợp](#4-quy-trình-phối-hợp)
5. [Quản lý tiến độ](#5-quản-lý-tiến-độ)

---

## 1. Tổng quan dự án

- Thu thập **10 video** giao thông Việt Nam từ nguồn hợp lệ (CC BY 3.0 trong `sources.csv`).
- Mỗi video lấy đoạn liên tục **4 giây**, trích xuất **5 FPS**, tương đương **20 frame/clip**.
- Tổng cộng **200 frame**, chiều rộng ảnh **1280 px**.
- Sử dụng **CVAT Online** của lớp để gán nhãn (`CVAT for video 1.1`).
- Chuẩn hóa **5 class** thuộc Road Elements (`labels.json`): `lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`.
- Thực hiện đầy đủ vòng đời: pre-label, annotation Round 1, IAA v0, calibration/guideline v1, annotation Round 2, IAA v1, QC (≥ 60 nhãn), chốt `team-gold` và Dataset Release.

---

## 2. Phân công thành viên

### Thành viên 1 – Lê Việt Long (`2A202603043`) — Data Lead + Annotator
- [x] Thu thập và kiểm tra nguồn, giấy phép 10 video (`sources.csv`).
- [x] Xây dựng tool Python kết hợp FFmpeg trích xuất & kiểm tra frame (`code/fetch_sources.py`, `code/make_clips.py`, `code/check_dataset.py`).
- [ ] Bổ sung `recorded_date` cho 9 clip còn trống trong `sources.csv` và `contact_sheet.jpg`.
- [x] Tạo Project/Task trên CVAT Online và gán nhãn `c03`, `c04` (`cvat_export/v0/teamQ_c03_long.xml`, `teamQ_c04_long.xml`).
- [ ] Nộp bản overlap độc lập `c01`, `c02` (nếu tính IAA 3 người) và sửa `c04` thiếu `drivable` / `c03` track ngắn.

**Đầu ra:** `sources.csv`, `contact_sheet.jpg`, `code/fetch_sources.py`, `code/make_clips.py`, `code/check_dataset.py`, XML `c01–c04`.

### Thành viên 2 – Phạm Tiến Phát (`2A202603063`) — AI Pre-label Engineer + Annotator
- [x] Lựa chọn model (`YOLO26m`, `YOLOP`, `Mask2Former`) và chuẩn bị pipeline inference (`code/prelabel.py`, `road_seg.py`, `m2f_seg.py`, `attr_guess.py`).
- [x] Chạy pre-label 2 vòng trên toàn bộ 10 clip (`prelabel/teamQ_c01..c10_prelabel.xml`).
- [x] Đánh giá accept/edit/delete/missed bằng `code/prelabel_acceptance.py` và lập `prelabel_report.md`.
- [ ] Xuất XML CVAT cho clip được phân công (`c05`, `c06` và bản overlap `c01`, `c02`).

**Đầu ra:** `prelabel/`, `code/prelabel*.py`, `prelabel_report.md`, XML `c01`, `c02`, `c05`, `c06`.

### Thành viên 3 – Phạm Hữu Hưng (`2A202603087`) — IAA Engineer + Annotator
- [x] Chuẩn bị công cụ đo đồng thuận `code/iaa_video.py` (`--selftest` PASS).
- [x] Gán nhãn và xuất XML Round 1 cho `c01`, `c02` (overlap) và `c07`, `c08` (`cvat_export/v0/`).
- [ ] Thu thập đủ file export overlap v0 & v1 để chốt đầy đủ `iaa_report.md` (so sánh v0 → v1).
- [ ] Sửa lỗi bản `v1` cho `c02` (bổ sung `lane`) và hoàn thiện `c01`, `c08`.

**Đầu ra:** `code/iaa_video.py`, `iaa_report.md`, XML `c01`, `c02`, `c07`, `c08`.

### Thành viên 4 – Nguyễn Thành Tài (`2A202603038`) — Guideline Owner + Annotator
- [x] Thống nhất 5 class (`labels.json`) và xây dựng `guideline_v0.md` / `guideline_v0.pdf`.
- [x] Quy định thuộc tính, occlusion, tracking (`QCV-21..24`) và vùng Do-Not-Label.
- [x] Tổng hợp 6 edge case (`edge_cases.csv`) và soạn 3 đề xuất `CR-01..CR-03` (`change_requests_draft.md`).
- [x] Dự thảo `guideline_v1.md` / `guideline_v1.pdf` và `changelog.md`.
- [ ] Gửi form và điền mã Google Form Coach duyệt `CR-01..CR-03` vào `changelog.md` & `edge_cases.csv`.
- [x] Gán nhãn clip riêng `c09` (`cvat_export/v0/teamQ_c09_tai.xml`, `v1/teamQ_c09_tai.xml`).

**Đầu ra:** `guideline_v0.pdf`, `guideline_v1.pdf`, `edge_cases.csv`, `changelog.md`, XML `c09`.

### Thành viên 5 – Nguyễn Văn Quang (`2A202603200`) — QC Reviewer + Annotator
- [x] Xây dựng checklist QC (`qc_checklist.md`) và script kiểm tra track/QC2 (`code/check_tracks.py`).
- [x] Kiểm tra ≥ 60 nhãn theo Phiếu QC 2 (`qc2_sheet.csv` — 62 mẫu từ 7 clip, loại trừ `c10`).
- [x] Tổng hợp tỷ lệ lỗi và lập memo quyết định `decision.md`.
- [x] Gán nhãn clip riêng `c10` (`cvat_export/v0/teamQ_c10_quang.xml`).
- [x] Tạo bản nháp `team-gold` cho `c01`, `c02` (`cvat_export/team_gold/`) chờ chốt cuối cùng.
- [ ] Chốt `decision.md` bản cuối và tạo slide trình bày `present.pdf` (làm bước cuối).

**Đầu ra:** `qc_checklist.md`, `code/check_tracks.py`, `qc2_sheet.csv`, `decision.md`, `cvat_export/team_gold/`, `present.pdf`.

---

## 3. Phân chia clip

| Thành viên | Overlap clip | Clip riêng | Tổng frame |
| :--- | :--- | :--- | ---: |
| Lê Việt Long (`2A202603043`) | `c01`, `c02` | `c03`, `c04` | 80 |
| Phạm Tiến Phát (`2A202603063`) | `c01`, `c02` | `c05`, `c06` | 80 |
| Phạm Hữu Hưng (`2A202603087`) | `c01`, `c02` | `c07`, `c08` | 80 |
| Nguyễn Thành Tài (`2A202603038`) | Không | `c09` | 20 |
| Nguyễn Văn Quang (`2A202603200`) | Không | `c10` | 20 |

---

## 4. Quy trình phối hợp

```mermaid
flowchart LR
    A["Data Collection (Long)"] --> B["Data Preprocessing (Long)"]
    B --> C["Guideline v0 (Tài)"]
    C --> D["AI Pre-label (Phát)"]
    D --> E["Annotation Round 1 (Cả nhóm)"]
    E --> F["IAA v0 (Hưng)"]
    F --> G["Edge Case Review (Tài & Nhóm)"]
    G --> H["Guideline v1 (Tài)"]
    H --> I["Annotation Round 2 (Cả nhóm)"]
    I --> J["IAA v1 (Hưng)"]
    J --> K["QC & Team-Gold (Quang)"]
    K --> L["Release / Hold / Rework (Quang)"]
```

---

## 5. Quản lý tiến độ

| Task ID | Tên nhiệm vụ | Người phụ trách | Phụ thuộc | Trạng thái | Sản phẩm đầu ra | Ghi chú |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| `T01` | Thu thập & chuẩn hóa 10 clip | Lê Việt Long | — | IN PROGRESS | `sources.csv`, `code/*` | Thiếu 9 `recorded_date` & `contact_sheet.jpg` |
| `T02` | Guideline v0 & `labels.json` | Nguyễn Thành Tài | `T01` | DONE | `guideline_v0.pdf`, `labels.json` | Đủ 5/5 thành viên xác nhận |
| `T03` | AI Pre-label v1 & v2 (10 clip) | Phạm Tiến Phát | `T02` | DONE | `prelabel/`, `prelabel_report.md` | Đã điền bảng eval v2 `c03` |
| `T04` | Annotation Round 1 (`c01–c10`) | Cả nhóm | `T03` | IN PROGRESS | `cvat_export/v0/*.xml` | Đã có 8/10 clip; thiếu `c05, c06` (Phát) |
| `T05` | Đo IAA v0 | Phạm Hữu Hưng | `T04` | IN PROGRESS | `iaa_report.md` | Đã có cặp `hung vs long`; chờ `phat` |
| `T06` | Edge Cases & CR Forms (`CR-01..03`) | Nguyễn Thành Tài | `T05` | REVIEW | `edge_cases.csv`, `changelog.md` | Chờ mã Google Form Coach duyệt |
| `T07` | Guideline v1 | Nguyễn Thành Tài | `T06` | REVIEW | `guideline_v1.pdf` | Đã dự thảo đủ, chờ duyệt CR |
| `T08` | Annotation Round 2 (`v1`) | Cả nhóm | `T07` | IN PROGRESS | `cvat_export/v1/*.xml` | Đã có `c01`, `c08`, `c09` |
| `T09` | Đo IAA v1 & so sánh `v0 → v1` | Phạm Hữu Hưng | `T08` | BLOCKED | `iaa_report.md` | Chờ đủ 6 file overlap `v1` |
| `T10` | QC2 (≥ 60 nhãn) & `team-gold` | Nguyễn Văn Quang | `T04`, `T08` | IN PROGRESS | `qc2_sheet.csv`, `team_gold/` | Đã kiểm 62 mẫu & tạo nháp `team-gold` |
| `T11` | Chốt `decision.md` | Nguyễn Văn Quang | `T09`, `T10` | IN PROGRESS | `decision.md` | Đợt 2: `Hold` (8 mục open) |
| `T12` | Slide trình bày `present.pdf` | Nguyễn Văn Quang | `T11` | TODO | `present.pdf` | Thực hiện bước cuối |
