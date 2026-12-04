# Báo cáo đo đồng thuận giữa người gán nhãn (IAA Report)

- **Người thực hiện:** Phạm Hữu Hưng (`2A202603087`) – IAA Engineer + Annotator
- **Overlap clip đo đồng thuận:**
  - `c01`: Giao lộ có đèn, ban đêm (Hà Nội, gầm cầu vượt) – 20 frame
  - `c02`: Giao lộ có đèn, ban ngày, xe máy che vạch nhiều (Hà Nội) – 20 frame
- **Annotator tham gia:** Lê Việt Long (`long`), Phạm Tiến Phát (`phat`), Phạm Hữu Hưng (`hung`)
- **Công cụ & cấu hình đo:** `code/iaa_video.py` (đọc định dạng `CVAT for video 1.1` `.xml`, ghép box/polygon với `IoU ≥ 0.5`, ghép polyline với khoảng cách trung bình `≤ 20 px`, chuẩn đạt độ lệch vạch `≤ 5 px` theo quy ước Day 11)

> **Trạng thái hiện tại:** Đã chạy `code/iaa_video.py pair` cho các cặp hiện có (`hung` vs `long` trên `c01`, `c02`). Vẫn còn thiếu XML overlap của **Phát** (`c01`, `c02`) và bộ `cvat_export/v1/` đầy đủ để chốt bảng `v0` 6 cặp và so sánh `v0 → v1`.

---

## 1. Kết quả IAA v0 (trước khi sửa Guideline)

### 1.1. Tổng hợp theo cặp annotator (v0)

| Clip | Cặp annotator | F1 | Độ lệch vạch (px) | Đạt ≤ 5 px | Cohen's Kappa | ID switch | Flicker (A / B) |
|---|---|---:|---:|---:|---:|---:|---:|
| c01 | long (`assisted`) vs hung | 0.429 | 7.37 | 33.3% | 1.000 | 0 | 0 / 0 |
| c01 | long vs phat | [CHỜ XML PHÁT] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c01 | phat vs hung | [CHỜ XML PHÁT] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c02 | long (`assisted`) vs hung | 0.514 | N/A | N/A | 1.000 | 1 | 0 / 0 |
| c02 | long vs phat | [CHỜ XML PHÁT] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| c02 | phat vs hung | [CHỜ XML PHÁT] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] | [CHỜ] |
| **Trung bình (2 cặp có sẵn)** | **long (`assisted`) vs hung** | **0.472** | **7.37** | **33.3%** | **1.000** | **0.5/cặp (tổng 1)** | **0** |

> **Tham chiếu thêm (`hung` vs `long_v0_visual` — XML sparse-keyframe dựng từ ảnh gốc):**
> - `c01`: F1 = `0.361`, Kappa = `1.000`, ID switch = `0`, Flicker = `0 / 0` (F1 thấp hơn do file `long_v0_visual` xuất thưa theo keyframe, không có các frame nội suy dày).
> - `c02`: F1 = `0.331`, Kappa = `1.000`, ID switch = `0`, Flicker = `0 / 0`.

### 1.2. Chi tiết F1 & độ lệch đường vạch theo lớp (cặp `hung` vs `long_assisted`)

| Lớp | F1 `c01` | F1 `c02` | Độ lệch đường vạch TB (px) | Nhận xét |
|---|---:|---:|---:|---|
| `drivable` | 1.000 | 1.000 | N/A | Khớp vùng lái chính giữa hai bản |
| `crosswalk` | 0.750 | — | N/A | Có sai khác nhẹ về phạm vi frame ở `c01` |
| `lane` | 0.522 | — (`c02` Hưng thiếu `lane`) | 7.37 | Vạch mờ/che khuất gây lệch > 5 px ở `c01` |
| `traffic_light` | 0.094 | 0.561 | N/A | Khác biệt lớn về số cụm đèn nhỏ/quay lưng được gán |
| `traffic_sign` | 0.000 | 0.000 | N/A | Hai bản chưa khớp tập biển báo được chọn gán |

### 1.3. Chi tiết Cohen's Kappa theo thuộc tính (trên các mẫu đã ghép)

| Lớp.Thuộc tính | Kappa TB (v0) | Tỉ lệ khớp (%) | Tổng mẫu ghép (`c01` + `c02`) | Đánh giá (`≥ 0.8` tốt) |
|---|---:|---:|---:|---|
| `traffic_light.color` | 1.000 | 100.0% | 19 (`3+16` assisted / `10+11` visual) | Tốt trên các đèn đã ghép |
| `lane.color` | 1.000 | 100.0% | 6 (`c01`) | Khớp (`white`) |
| `lane.style` | 1.000 | 100.0% | 6 (`c01`) | Khớp (`dashed`) |
| `traffic_sign.group` | 1.000 | 100.0% | 6 (`c01` visual) + 5 (`c02` visual) | Khớp nhóm biển khi đã ghép |

---

## 2. Bảng tổng hợp bất đồng & Top 3 chỗ đồng thuận thấp nhất (đầu vào Task 5)

### 2.1. Top 3 chỗ đồng thuận thấp nhất
1. `[c01 / c02]` Lớp `traffic_sign` (`F1 = 0.000` trên cặp `hung vs long_assisted`): khác biệt quy ước gán biển nhỏ/mặt sau/biển phụ (`EC-01`, `EC-06`).
2. `[c01]` Lớp `traffic_light` (`F1 = 0.094`): gộp/tách cụm đèn & đồng hồ đếm ngược, đèn sai hướng (`EC-03`, `EC-06`).
3. `[c01 / c02]` Lớp `lane` (`c01`: `F1 = 0.522`, lệch `7.37 px`; `c02`: Hưng chưa có `lane`): vạch mờ và bị xe máy che ở `c02` (`EC-04`).

### 2.2. Bảng tổng hợp các ca bất đồng tiêu biểu (phân loại A–D)

| STT | Clip | Frame | Lớp / Thuộc tính | Cách gán của từng người | Loại (A–D) | Hướng xử lý / Mã Form (CR-id) |
|---:|---|---|---|---|---|---|
| 1 | `c01` | `f06` | `traffic_light` | Hưng có track rác 1 frame `t7`; Long không có | D | Xoá track rác `t7` (`QCV-24`, `CR-02`) |
| 2 | `c02` | `f00–f19` | `lane` | Hưng chưa gán `lane`; Long (`v0_visual`) gán `lane` dashed white `f06–f16` | A / C | Bổ sung `lane` vào `teamQ_c02_gold.xml` (`EC-04`, `CR-03`) |
| 3 | `c01`, `c02` | `f00–f19` | `traffic_light` | Khác số track đèn (cụm đèn vs bóng đèn/đồng hồ đếm ngược) | B | Cấm `NESTED_BOX` & tách đồng hồ (`EC-03`, `EC-06`, `CR-01`, `CR-02`) |
| 4 | `c01`, `c02` | `f00–f19` | `traffic_sign` | Một bản gán biển nhỏ/mờ, bản kia bỏ qua | B / C | Chuẩn hóa kích thước ≥ 12×12 px & không gán mặt sau (`EC-01`, `CR-01`) |
| 5 | `c02` | `f00–f19` | `drivable` | Sai khác nhẹ khi cắt vòng qua xe máy ở phần giữa clip | B | Cắt vòng bánh xe gần nhất, không vẽ xuyên xe (`EC-02`, `CR-03`) |

---

## 3. Kết quả IAA v1 (sau khi cập nhật Guideline v1) & So sánh `v0 → v1`

> **Chờ đủ 6 file overlap `cvat_export/v1/`** (hiện mới có `v1/teamQ_c01_hung.xml`, `v1/teamQ_c08.xml`, `v1/teamQ_c09_tai.xml` và bản nháp `cvat_export/team_gold/teamQ_c01_gold.xml`, `teamQ_c02_gold.xml`). Khi có đủ `c01`, `c02` v1 của cả Hưng, Long, Phát sẽ chạy:
> ```bash
> python3 code/iaa_video.py compare cvat_export/v0 cvat_export/v1 --out-csv-v1 cvat_export/disagreements_v1.csv
> ```

| Chỉ số | v0 (2 cặp có sẵn) | v1 | Thay đổi (`v1 - v0`) | Ngưỡng mục tiêu |
|---|---:|---:|---:|---|
| F1 trung bình | 0.472 | [CHỜ đủ XML v1] | [CHỜ] | ≥ 0.85 |
| Độ lệch đường vạch TB (px) | 7.37 | [CHỜ đủ XML v1] | [CHỜ] | ≤ 5.00 px |
| Cohen's Kappa (thuộc tính) | 1.000 | [CHỜ đủ XML v1] | [CHỜ] | ≥ 0.80 |
| ID switch TB / cặp | 0.50 | [CHỜ đủ XML v1] | [CHỜ] | Giảm về 0 |
| Tổng Flicker | 0 | [CHỜ đủ XML v1] | [CHỜ] | Giảm về 0 |

---

## 4. Phân tích & Kết luận (kèm số liệu)

- **Kết quả sơ bộ `v0`:** Kappa thuộc tính đạt `1.000` trên các đối tượng đã ghép, nhưng `F1` tổng còn thấp (`0.429` ở `c01`, `0.514` ở `c02`) chủ yếu do bất đồng phạm vi gán `traffic_sign`, `traffic_light` và thiếu `lane` ở `c02`.
- **Đã chuẩn bị sẵn đầu vào calibration:** Đã tạo bản sửa `v1/teamQ_c01_hung.xml` (xoá track rác `t7`), `v1/teamQ_c08.xml` (kẹp `drivable <= 665 px`) và bản nháp `cvat_export/team_gold/teamQ_c01_gold.xml`, `teamQ_c02_gold.xml`.
- **Kiểm tra dữ liệu nguồn & quyền riêng tư:** Không phát hiện ảnh thô chưa làm mờ được đưa ra ngoài phạm vi repo; cần bổ sung 9 `recorded_date` còn thiếu trong `sources.csv`.
