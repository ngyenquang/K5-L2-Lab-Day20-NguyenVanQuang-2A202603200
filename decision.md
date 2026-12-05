# Quyết định QA — Lab Day 20 (Đợt 3 — Tổng kết 10/10 clip)

```text
Mục tiêu: Kiểm tra chất lượng nhãn toàn bộ 9/10 clip độc lập (c01..c09; loại trừ c10 tự gán) sau khi Phát nộp đủ c05, c06 và CR-01..CR-03 đã chốt
Quy mô mẫu: 78/60 nhãn (Đạt ngưỡng mẫu) | Đạt: 70 | Lỗi: 8 (Nghiêm trọng: 0, Chính: 3 [3.8% ≤ 5%], Nhẹ: 5 | Đã sửa: 4, Còn Open: 4)
Đã hoàn thành: 10/10 clip có XML, CR-01..CR-03 đã chốt, IAA v0/v1 đã chạy, team-gold c01/c02 đã chốt, c05 & c06 đạt 0 cảnh báo check_tracks
Tồn đọng còn mở (4 mục): c04 thiếu drivable (QC1-02), c03 có 2 track ngắn 2-frame (QCV-24), c09 dao động đỉnh (QCV-23) + 9 ngày recorded_date trống trong sources.csv
Quyết định: Hold (đã vượt ngưỡng 78/60 mẫu và lỗi chính 3.8% ≤ 5%, chỉ còn 4 mục open nhỏ và 9 recorded_date cần điền nốt để chuyển sang Release)
```

---

## Bảng tổng hợp kết quả QC2 (`qc2_sheet.csv`)

| Clip | Annotator | Số mẫu QC | Pass | Fail | Nghiêm trọng | Chính | Nhẹ | Đã sửa (`fixed`) | Còn `open` | Ghi chú |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `c01` | Hưng | 6 | 5 | 1 | 0 | 1 | 0 | 1 | 0 | `t7` đã xoá ở `v1` & `team-gold` |
| `c02` | Hưng | 4 | 3 | 1 | 0 | 1 | 0 | 1 | 0 | `lane` đã bổ sung ở `v1` Phát & `team-gold` |
| `c03` | Long | 12 | 10 | 2 | 0 | 0 | 2 | 0 | 2 | `t6 f02`, `t10 f18`: `QCV-24` (track ngắn 2 keyframe) |
| `c04` | Long | 10 | 9 | 1 | 0 | 1 | 0 | 0 | 1 | `c04`: `QC1-02` (thiếu hoàn toàn lớp `drivable`) |
| `c05` | Phát | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 7 tracks, `0` cảnh báo `check_tracks` |
| `c06` | Phát | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 4 tracks, tuân thủ `y <= 530`, `0` cảnh báo |
| `c07` | Hưng | 12 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 3 tracks, sạch |
| `c08` | Hưng | 12 | 10 | 2 | 0 | 0 | 2 | 2 | 0 | `t3` đã kẹp `y <= 665` trong `v1/teamQ_c08.xml` |
| `c09` | Tài | 6 | 5 | 1 | 0 | 0 | 1 | 0 | 1 | `t0 f03`: `QCV-23` (dao động số đỉnh; `v1` chưa đổi) |
| **Tổng** | — | **78** | **70** | **8** | **0** | **3 (3.8%)** | **5** | **4** | **4** | **Hold** |

---

## Checklist ngắn để chuyển `Hold → Release`

1. **Sửa 4 mục `open` còn lại:** Long bổ sung `drivable` cho `c04` và rà 2 track ngắn `t6, t10` ở `c03`; Tài làm mượt số đỉnh `drivable` ở `c09`.
2. **Hoàn tất `sources.csv`:** Điền `recorded_date` cho 9 clip còn thiếu (`c01..c05, c07..c10`).
3. *(Tùy chọn)* Hưng đẩy bản `v1` cho `c02` để chạy nốt cặp `IAA v1` cho `c02`.
