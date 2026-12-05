# Báo cáo đo đồng thuận giữa người gán nhãn (IAA Report)

- **Người thực hiện:** Phạm Hữu Hưng (`2A202603087`) – IAA Engineer + Annotator
- **Overlap clip đo đồng thuận:**
  - `c01`: Giao lộ có đèn, ban đêm (Hà Nội, gầm cầu vượt) – 20 frame
  - `c02`: Giao lộ có đèn, ban ngày, xe máy che vạch nhiều (Hà Nội) – 20 frame
- **Annotator tham gia:** Lê Việt Long (`long`), Phạm Tiến Phát (`phat`), Phạm Hữu Hưng (`hung`)
- **Công cụ & cấu hình đo:** `code/iaa_video.py` (đọc định dạng `CVAT for video 1.1` `.xml`, ghép box/polygon với `IoU ≥ 0.5`, ghép polyline với khoảng cách trung bình `≤ 20 px`, chuẩn đạt độ lệch vạch `≤ 5 px` theo quy ước Day 11)

> **Trạng thái hiện tại:** Đã chạy `code/iaa_video.py` cho **đủ cả 6 cặp `v0`** (`hung`, `phat`, `long_assisted` trên `c01`, `c02`), chạy `v1` cho cặp `hung vs phat` trên `c01`, và đã chốt `team-gold` cho `c01`, `c02`.

---

## 1. Kết quả IAA v0 (trước khi sửa Guideline)

### 1.1. Tổng hợp theo cặp annotator (v0)

| Clip | Cặp annotator | F1 | Độ lệch vạch (px) | Đạt ≤ 5 px | Cohen's Kappa | ID switch | Flicker (A / B) |
|---|---|---:|---:|---:|---:|---:|---:|
| c01 | hung vs phat (độc lập) | 0.678 | 11.02 | 0.0% | 1.000 | 1 | 0 / 0 |
| c01 | long (`assisted`) vs hung | 0.429 | 7.37 | 33.3% | 1.000 | 0 | 0 / 0 |
| c01 | long (`assisted`) vs phat | 0.396 | 5.03 | 75.0% | 1.000 | 0 | 0 / 0 |
| c02 | hung vs phat (độc lập) | 0.747 | N/A | N/A | 1.000 | 0 | 0 / 0 |
| c02 | long (`assisted`) vs hung | 0.514 | N/A | N/A | 1.000 | 1 | 0 / 0 |
| c02 | long (`assisted`) vs phat | 0.500 | N/A | N/A | 1.000 | 1 | 0 / 0 |
| **TB cặp độc lập** | **hung vs phat (2 cặp)** | **0.713** | **11.02** | **0.0%** | **1.000** | **0.5/cặp (tổng 1)** | **0** |
| **TB toàn bộ 6 cặp** | **6 cặp (`v0` + `long_assisted`)** | **0.544** | **7.81** | **36.1%** | **1.000** | **0.5/cặp (tổng 3)** | **0** |

> **Tham chiếu thêm (`hung` vs `long_v0_visual` — XML sparse-keyframe dựng từ ảnh gốc):**
> - `c01`: F1 = `0.361`, Kappa = `1.000`, ID switch = `0`, Flicker = `0 / 0` (F1 thấp hơn do file `long_v0_visual` xuất thưa theo keyframe, không có các frame nội suy dày).
> - `c02`: F1 = `0.331`, Kappa = `1.000`, ID switch = `0`, Flicker = `0 / 0`.

### 1.2. Chi tiết F1 & độ lệch đường vạch theo lớp (cặp độc lập `hung` vs `phat`, `iaa_video.py batch`)

| Lớp | F1 trung bình (`v0`) | Độ lệch đường vạch TB (px) | Nhận xét |
|---|---:|---:|---|
| `drivable` | 1.000 | N/A | Đồng thuận tuyệt đối ở vùng lái chính |
| `crosswalk` | 0.947 | N/A | Khớp tốt cụm vạch qua đường ở `c01` |
| `traffic_light` | 0.742 | N/A | `c01` còn lệch số cụm đèn nhỏ/ở xa (`0.510`) |
| `traffic_sign` | 0.696 | N/A | `c02` lệch box biển `indication` do ngoại suy (`0.492`) |
| `lane` | 0.333 | 11.02 | `c02` Hưng thiếu `lane` (`0.000`); `c01` lệch tim vạch > 5 px |

### 1.3. Chi tiết Cohen's Kappa theo thuộc tính (`hung` vs `phat`, `v0`)

| Lớp.Thuộc tính | Kappa TB (v0) | Tỉ lệ khớp (%) | Tổng mẫu ghép | Đánh giá (`≥ 0.8` tốt) |
|---|---:|---:|---:|---|
| `traffic_light.color` | 1.000 | 100.0% | 79 | Tuyệt đối trên các đèn đã ghép |
| `traffic_sign.group` | 1.000 | 100.0% | 33 | Tuyệt đối trên các biển đã ghép |
| `lane.color` | 1.000 | 100.0% | 9 | Khớp (`white`) |
| `lane.style` | 1.000 | 100.0% | 9 | Khớp (`dashed`) |

---

## 2. Bảng tổng hợp bất đồng & Top 3 chỗ đồng thuận thấp nhất (đầu vào Task 5)

### 2.1. Top 3 chỗ đồng thuận thấp nhất (`iaa_video.py batch cvat_export/v0`)
1. `[c02]` Lớp `lane` (`F1 = 0.000`): bản `v0` của Hưng chưa gán `lane`, trong khi Phát và Long có gán (`EC-04`, `CR-03`).
2. `[c02]` Lớp `traffic_sign` (`F1 = 0.492`): box biển chỉ dẫn của Phát ở `v0` bị trôi ở đầu/cuối clip (`CR-01` / soát từng frame).
3. `[c01]` Lớp `traffic_light` (`F1 = 0.510`): khác biệt gộp/tách cụm đèn & đồng hồ đếm ngược, đèn ở xa (`EC-01`, `EC-03`, `CR-01`, `CR-02`).

### 2.2. Bảng tổng hợp các ca bất đồng tiêu biểu (phân loại A–D)

| STT | Clip | Frame | Lớp / Thuộc tính | Cách gán của từng người | Loại (A–D) | Hướng xử lý / Mã Form (CR-id) |
|---:|---|---|---|---|---|---|
| 1 | `c01` | `f06` | `traffic_light` | Hưng có track rác 1 frame `t7`; Phát & Long không có | D | Xoá track rác `t7` (`QCV-24`, đã sửa ở `v1`) |
| 2 | `c02` | `f00–f19` | `lane` | Hưng `v0` thiếu `lane`; Phát `v1` gán `f03–f19` | A / C | Chốt lấy `lane` trong `teamQ_c02_gold.xml` (`CR-03`) |
| 3 | `c01`, `c02` | `f00–f19` | `traffic_light` | Khác số track đèn (cụm đèn vs bóng/đồng hồ) | B | Cấm `NESTED_BOX` & tách đồng hồ (`CR-01`, `CR-02`) |
| 4 | `c02` | `f00–f17` | `traffic_sign` | Phát `v0` trôi box ở đầu/cuối; `v1` sửa khớp biển | A / B | Rà soát từng frame (`CR-01`) |
| 5 | `c01`, `c02` | `f00–f19` | `drivable` | Cắt vòng chân bánh xe máy thay vì vẽ trùm qua xe | B | Cắt vòng bánh xe gần nhất (`EC-02`, `CR-03`) |

---

## 3. Kết quả IAA v1 (sau khi cập nhật Guideline v1) & So sánh `v0 → v1`

- Trên **`c01` (`hung vs phat`)**, sau khi xoá track rác `t7` (`v1/teamQ_c01_hung.xml`) và cập nhật box biển + `drivable` (`v1/teamQ_c01_phat.xml`):
  - **F1 tổng:** tăng từ `0.678 → 0.688` (`+0.010`).
  - **F1 `traffic_sign`:** tăng mạnh từ `0.870 → 1.000`.
  - **Cohen's Kappa:** giữ vững `1.000` (`100%` trên `78` mẫu thuộc tính ghép).
- Trên **`c02` (`v1`)**: mới có `v1/teamQ_c02_phat.xml` (Hưng chưa đẩy `v1` cho `c02`). Đối chiếu `v1/teamQ_c02_phat.xml` với bản nháp `team-gold` trước đó cho thấy `traffic_light` đạt `F1 = 0.975`, `drivable` đạt `1.000`.
- **Chốt `team-gold`:** Đã chốt [teamQ_c01_gold.xml](file:///d:/vin/lab/phase2/lab20/cvat_export/team_gold/teamQ_c01_gold.xml) (`10` tracks, đủ 5 lớp) và [teamQ_c02_gold.xml](file:///d:/vin/lab/phase2/lab20/cvat_export/team_gold/teamQ_c02_gold.xml) (`5` tracks, đủ `drivable`, `lane`, `traffic_light`, `traffic_sign`).

| Chỉ số | v0 (`hung vs phat`, `c01/c02`) | v1 (`c01`: `hung vs phat`) | Thay đổi (`c01`) | Ngưỡng mục tiêu |
|---|---:|---:|---:|---|
| F1 trung bình | 0.678 (`c01`) / 0.747 (`c02`) | 0.688 (`c01`) | +0.010 | ≥ 0.85 |
| Độ lệch đường vạch TB (px) | 11.02 | 11.02 | 0.00 | ≤ 5.00 px |
| Cohen's Kappa (thuộc tính) | 1.000 | 1.000 | 0.000 | ≥ 0.80 |
| ID switch TB / cặp | 0.50 | 1.00 (`c01`) | 0 | Giảm về 0 |
| Tổng Flicker | 0 | 0 | 0 | Giảm về 0 |

---

## 4. Phân tích & Kết luận (kèm số liệu)

- **Điểm mạnh:** Cohen's Kappa thuộc tính đạt tuyệt đối **`1.000`** ở cả `v0` và `v1`, **`0` flicker** trên mọi bản độc lập, và `F1 traffic_sign` ở `c01` đạt **`1.000`** sau khi sửa theo `guideline_v1`.
- **Điểm còn lệch:** `c01` vẫn còn chênh số lượng track đèn nhỏ/ở xa và độ lệch đường vạch `11.02 px` (> `5 px`) do cảnh ban đêm; `c02` bản `v1` của Hưng chưa nộp để đo `v1` đầy đủ.
- **Kiểm tra dữ liệu nguồn & quyền riêng tư:** Không phát hiện ảnh thô chưa làm mờ đưa ra ngoài repo; còn 9 `recorded_date` trống trong `sources.csv`.
