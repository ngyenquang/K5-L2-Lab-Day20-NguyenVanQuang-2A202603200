# Lab Ngày 20: Xưởng nhãn video Road/SVM

**Repository:** `K5-L2-Lab-Day20-NguyenVanQuang-2A202603200`

## Danh sách thành viên (5 người)

> **Trạng thái:** Đã phân công đều theo quy trình 5 vai trò (`TEAM_TASKS.md`).

| STT | Họ và tên | MSSV | Vai trò | Phân công Round 1 / Round 2 |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Lê Việt Long | `2A202603043` | Data Lead + Annotator | Round 1: `c01, c02` (overlap), `c03, c04` (80 frame) · Round 2: đổi vai rà soát & cập nhật theo `guideline_v1` |
| 2 | Phạm Tiến Phát | `2A202603063` | AI Pre-label Engineer + Annotator | Round 1: `c01, c02` (overlap), `c05, c06` (80 frame) · Round 2: đổi vai rà soát & cập nhật theo `guideline_v1` |
| 3 | Phạm Hữu Hưng | `2A202603087` | IAA Engineer + Annotator | Round 1: `c01, c02` (overlap), `c07, c08` (80 frame) · Round 2: đổi vai rà soát & cập nhật theo `guideline_v1` |
| 4 | Nguyễn Thành Tài | `2A202603038` | Guideline Owner + Annotator | Round 1: `c09` (20 frame) · Round 2: cập nhật `guideline_v1` & `c09` v1 |
| 5 | Nguyễn Văn Quang | `2A202603200` | QC Reviewer + Annotator | Round 1: `c10` (20 frame) · Round 2: QC ≥ 60 nhãn, chốt `team-gold`, `decision.md`, `present.pdf` |

## Sản phẩm cần nộp của nhóm
1. `guideline_v0.pdf` và `guideline_v1.pdf` kèm `changelog.md`.
2. `cvat_export/`: export **CVAT video 1.1** (`.xml`) cho các clip và file `team-gold`.
3. `iaa_report.md`: báo cáo đồng thuận v0 và v1.
4. `prelabel_report.md`: đánh giá pre-label (`accept / edit / delete / missed`).
5. `edge_cases.csv` (≥ 5 ca) và ID các form đề xuất đã gửi (≥ 3 form).
6. `qc2_sheet.csv` (≥ 60 nhãn) + `decision.md` (memo quyết định `Release / Hold / Rework`).
7. `present.pdf`: slide trình bày 5 slide.

> **Lưu ý:** Không commit video thô (`.mp4`, `.avi`, `.mov`, `.mkv`) lên GitHub.
