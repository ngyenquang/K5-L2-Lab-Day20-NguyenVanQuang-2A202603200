# Báo cáo đo đồng thuận giữa người gán nhãn (IAA Report)

- **Người thực hiện:** Phạm Hữu Hưng (`2A202603087`) – IAA Engineer + Annotator
- **Overlap clip đo đồng thuận:**
  - `c01`: Giao lộ có đèn, ban đêm (Hà Nội, gầm cầu vượt) – 20 frame
  - `c02`: Giao lộ có đèn, ban ngày, xe máy che vạch nhiều (Hà Nội) – 20 frame
- **Annotator tham gia:** Lê Việt Long (`long`), Phạm Tiến Phát (`phat`), Phạm Hữu Hưng (`hung`)
- **Công cụ & cấu hình đo:** `code/iaa_video.py` (đọc định dạng `CVAT for video 1.1` `.xml`, ghép box/polygon với `IoU ≥ 0.5`, ghép polyline với khoảng cách trung bình `≤ 20 px`, chuẩn đạt độ lệch vạch `≤ 5 px` theo quy ước Day 11)

> **Trạng thái hiện tại:** Đã hoàn thiện và kiểm chứng công cụ `code/iaa_video.py` (`--selftest` PASS). Chờ file export `.xml` Round 1 (v0) và Round 2 (v1) để điền số liệu thực tế.

---

## 1. Kết quả IAA v0 (trước khi sửa Guideline)

> Chạy lệnh khi đủ 6 file XML v0 trong `cvat_export/v0/`:
> ```bash
> python3 code/iaa_video.py batch cvat_export/v0 --title "Kết quả IAA v0" --out-csv cvat_export/disagreements_v0.csv
> ```

### 1.1. Tổng hợp theo cặp annotator (v0)

| Clip | Cặp annotator | F1 | Độ lệch vạch (px) | Đạt ≤ 5 px | Cohen's Kappa | ID switch | Flicker (A / B) |
|---|---|---:|---:|---:|---:|---:|---:|
| c01 | long vs phat | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c01 | long vs hung | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c01 | phat vs hung | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c02 | long vs phat | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c02 | long vs hung | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c02 | phat vs hung | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| **Trung bình / Tổng** | **6 cặp** | **[CHỜ]** | **[CHỜ]** | **[CHỜ]** | **[CHỜ]** | **[CHỜ]** | **[CHỜ]** |

### 1.2. Chi tiết F1 & độ lệch đường vạch theo lớp (v0)

| Lớp | F1 trung bình (v0) | Độ lệch đường vạch TB (px) | Nhận xét |
|---|---:|---:|---|
| [CHỜ: tên lớp 1] | [CHỜ] | [CHỜ] | |
| [CHỜ: tên lớp 2] | [CHỜ] | [CHỜ] | |
| [CHỜ: tên lớp 3] | [CHỜ] | [CHỜ] | |
| [CHỜ: tên lớp 4] | [CHỜ] | [CHỜ] | |

### 1.3. Chi tiết Cohen's Kappa theo thuộc tính (v0)

| Lớp.Thuộc tính | Kappa TB (v0) | Tỉ lệ khớp (%) | Tổng mẫu ghép | Đánh giá (`≥ 0.8` tốt, `< 0.6` cần sửa) |
|---|---:|---:|---:|---|
| [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | |

---

## 2. Bảng tổng hợp bất đồng & Top 3 chỗ đồng thuận thấp nhất (đầu vào Task 5)

### 2.1. Top 3 chỗ đồng thuận thấp nhất
1. [CHỜ: `[clip]` Lớp/thuộc tính — giá trị chỉ số — nguyên nhân dự kiến]
2. [CHỜ]
3. [CHỜ]

### 2.2. Bảng tổng hợp các ca bất đồng tiêu biểu (phân loại A–D)

> Loại: **(A)** một người gán sai · **(B)** quy tắc chưa rõ · **(C)** hình quá mờ/khó · **(D)** lỗi dữ liệu.

| STT | Clip | Frame | Lớp / Thuộc tính | Cách gán của từng người | Loại (A–D) | Hướng xử lý / Mã Form (CR-id) |
|---:|---|---|---|---|---|---|
| 1 | [CHỜ] | | | | | |
| 2 | [CHỜ] | | | | | |
| 3 | [CHỜ] | | | | | |
| 4 | [CHỜ] | | | | | |
| 5 | [CHỜ] | | | | | |

---

## 3. Kết quả IAA v1 (sau khi cập nhật Guideline v1) & So sánh `v0 → v1`

> Chạy lệnh khi đủ 6 file XML v1 trong `cvat_export/v1/`:
> ```bash
> python3 code/iaa_video.py compare cvat_export/v0 cvat_export/v1 --out-csv-v1 cvat_export/disagreements_v1.csv
> ```

### 3.1. Bảng so sánh `v0 → v1`

| Chỉ số | v0 | v1 | Thay đổi (`v1 - v0`) | Ngưỡng mục tiêu |
|---|---:|---:|---:|---|
| F1 trung bình | [CHỜ] | [CHỜ] | [CHỜ] | ≥ 0.85 |
| Độ lệch đường vạch TB (px) | [CHỜ] | [CHỜ] | [CHỜ] | ≤ 5.00 px |
| Cohen's Kappa (thuộc tính) | [CHỜ] | [CHỜ] | [CHỜ] | ≥ 0.80 |
| ID switch TB / cặp | [CHỜ] | [CHỜ] | [CHỜ] | Giảm về 0 |
| Tổng Flicker | [CHỜ] | [CHỜ] | [CHỜ] | Giảm về 0 |

### 3.2. Chi tiết theo cặp annotator (v1)

| Clip | Cặp annotator | F1 | Độ lệch vạch (px) | Đạt ≤ 5 px | Cohen's Kappa | ID switch | Flicker (A / B) |
|---|---|---:|---:|---:|---:|---:|---:|
| [CHỜ] | | | | | | | |

---

## 4. Phân tích & Kết luận (kèm số liệu)

- **Chỉ số cải thiện rõ nhất từ v0 → v1:** [CHỜ: ghi rõ con số tăng/giảm và gắn với mã CR-id đã duyệt]
- **Điểm còn tồn đọng / rủi ro:** [CHỜ: lớp hoặc cảnh vẫn còn bất đồng cao, ví dụ ban đêm ở `c01` hay xe máy che kín vạch ở `c02`]
- **Kiểm tra dữ liệu nguồn & quyền riêng tư:** [CHỜ: xác nhận không có ảnh chưa làm mờ biển số/mặt người đưa ra ngoài nhóm]
