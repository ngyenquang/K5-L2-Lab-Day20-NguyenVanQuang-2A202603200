# Quyết định QA — Lab Day 20 (Đợt 2)

```text
Mục tiêu: Kiểm tra chất lượng nhãn Đợt 2 (7 clip: c07, c08, c09, c01, c02, c03, c04; loại trừ c10 tự gán)
Quy mô mẫu: 62/60 nhãn (Đạt ngưỡng mẫu) | Đạt: 54 | Lỗi: 8 (Nghiêm trọng: 0, Chính: 3 [4.8%], Nhẹ: 5, Open: 8)
Tồn đọng chính: c01 t7 1-frame (QCV-24), c02 thiếu lane (QC1-02), c04 thiếu drivable (QC1-02), c03 có 2 track ngắn 2-frame (QCV-24), c08 vượt capo (QC2-14), c09 dao động đỉnh (QCV-23)
Thiếu đầu vào: XML của Phát (c01, c02, c05, c06), bản overlap độc lập c01/c02 của Long để tính IAA & chốt team-gold, IAA v0/v1, mã Coach duyệt CR-01..CR-03, 9/10 clip thiếu recorded_date
Quyết định: Hold (đã đủ 62 mẫu >= 60 và tỷ lệ lỗi chính 4.8% <= 5%, nhưng còn 8 mục open, thiếu XML của Phát và chưa có IAA/CR duyệt)
```

---

## Bảng tổng hợp kết quả Đợt 2 (`qc2_sheet.csv`)

| Clip | Annotator | Số mẫu QC | Pass | Fail | Nghiêm trọng | Chính | Nhẹ | Open | Lỗi ghi nhận |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `c07` | Hưng | 12 | 12 | 0 | 0 | 0 | 0 | 0 | — |
| `c08` | Hưng | 12 | 10 | 2 | 0 | 0 | 2 | 2 | `t3 f00`, `f04`: `QC2-14` (`max_y=700 > 665`) |
| `c09` | Tài | 6 | 5 | 1 | 0 | 0 | 1 | 1 | `t0 f03`: `QCV-23` (dao động số đỉnh `7->11->10->14->9`; `v1` giống hệt `v0`) |
| `c01` | Hưng | 6 | 5 | 1 | 0 | 1 | 0 | 1 | `t7 f06`: `QCV-24` (track rác 1 frame) |
| `c02` | Hưng | 4 | 3 | 1 | 0 | 1 | 0 | 1 | `c02`: `QC1-02` (thiếu hoàn toàn lớp `lane`) |
| `c03` | Long | 12 | 10 | 2 | 0 | 0 | 2 | 2 | `t6 f02`, `t10 f18`: `QCV-24` (track ngắn 2 keyframe) |
| `c04` | Long | 10 | 9 | 1 | 0 | 1 | 0 | 1 | `c04`: `QC1-02` (thiếu hoàn toàn lớp `drivable`) |
| **Tổng Đợt 2** | — | **62** | **54** | **8** | **0** | **3 (4.8%)** | **5** | **8** | **Hold** |

---

## Ghi nhận cập nhật mới từ nhóm (`1b4bedc`, `3848d56`) & bản sửa/nháp đã tạo
- **Tài (`1b4bedc`):** Đã đẩy `cvat_export/v1/teamQ_c09_tai.xml` (nội dung byte-identical với bản `v0`, cảnh báo `QCV-23` vẫn còn mở) và cập nhật bằng chứng cho `changelog.md`, `change_requests_draft.md`, `edge_cases.csv`, `guideline_v1.md/.pdf` (vẫn đang chờ mã Google Form Coach duyệt cho `CR-01..CR-03`).
- **Long (`627cf4d`, `3848d56`):** Đã nộp `cvat_export/v0/teamQ_c03_long.xml`, `cvat_export/v0/teamQ_c04_long.xml` cùng `long_overlap_review/teamQ_c01_long_assisted.xml`, `teamQ_c02_long_assisted.xml` và `teamQ_c01_long_v0_visual.xml`, `teamQ_c02_long_v0_visual.xml`.
- **Đã chuẩn bị sẵn cho vòng chốt:** Đã tạo `cvat_export/v1/teamQ_c01_hung.xml` (xoá track rác `t7`), `cvat_export/v1/teamQ_c08.xml` (kẹp `drivable <= 665 px`) và bản nháp `cvat_export/team_gold/teamQ_c01_gold.xml`, `teamQ_c02_gold.xml` (ghép thêm `lane` cho `c02`). Quyết định hiện tại vẫn là **`Hold`**.

---

## Checklist để chốt `Release` cuối cùng

1. **Đủ file XML còn thiếu:** Nhận XML của **Phát** (`c01, c02, c05, c06`) và bản gán độc lập `c01, c02` của **Long** để Hưng chốt `iaa_report.md` (v0 & v1) và mình chốt `team-gold` cho `c01, c02`.
2. **Sửa 8 lỗi `open` hiện tại:**
   - **Hưng:** xóa track rác `c01 t7`, bổ sung `lane` ở `c02`, hạ biên dưới `drivable` xuống `y <= 665` ở `c08`.
   - **Long:** rà và xử lý 2 track ngắn 2-frame (`t6`, `t10`) ở `c03`, bổ sung `drivable` cho `c04`.
   - **Tài:** làm mượt số đỉnh `drivable` ở `c09` (`v1` hiện chưa đổi so với `v0`).
3. **Duyệt Change Request & IAA:** Điền mã form Coach duyệt cho `CR-01..CR-03` vào `changelog.md` và cập nhật số liệu thực tế trong `iaa_report.md`.
4. **Hoàn tất `sources.csv` & Privacy:** Điền `recorded_date` cho 9 clip còn thiếu (`c01..c05, c07..c10`) và xác nhận làm mờ biển số/khuôn mặt rõ nét.
