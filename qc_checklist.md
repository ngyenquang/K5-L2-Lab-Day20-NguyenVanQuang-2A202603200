# QC Checklist — Lab Day 20 (Road / SVM)

**Phụ trách QC:** Nguyễn Văn Quang (`2A202603200`)  
**Phạm vi:** 10 video clips (`c01`–`c10`), 20 frames/clip (`f00`–`f19`), 5 lớp chính (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`) theo `guideline_v1.md`.

---

## 1. Kiểm tra Hình học & Lớp nhãn (QC1 — Geometry & Class)

| Mã | Hạng mục | Tiêu chuẩn đạt (Pass) | Mức độ nếu lỗi |
|---|---|---|---|
| **QC1-01** | Đúng loại hình học | `lane` = `polyline`; `drivable`, `crosswalk` = `polygon`; `traffic_light`, `traffic_sign` = `box` | Chính (`major`) |
| **QC1-02** | Đủ đối tượng nhìn thấy | Không bỏ sót đối tượng rõ ràng thuộc 5 lớp trong vùng cho phép gán nhãn | Chính (`major`) |
| **QC1-03** | Độ khít biên (Tightness) | Box ôm sát viền đèn/biển; polygon `drivable` bám sát mép đường/lề; polyline `lane` đi đúng tim vạch | Nhẹ (`minor`) |
| **QC1-04** | Kích thước tối thiểu | Box `traffic_light` / `traffic_sign` đạt tối thiểu `12 x 12` px; không gán nhãn vật thể quá nhỏ/mờ không đọc được | Nhẹ (`minor`) |
| **QC1-05** | Thuộc tính (Attributes) | Đúng `type`/`color` cho `lane` (`solid`/`dashed`, `white`/`yellow`), `traffic_light` (`red`/`yellow`/`green`/`off`), `traffic_sign` (`prohibition`/`warning`/`mandatory`/`indication`) | Chính (`major`) |

---

## 2. Kiểm tra Vùng cấm gán nhãn (QC2 — Do-Not-Label & Edge Cases)

| Mã | Hạng mục | Tiêu chuẩn đạt (Pass) | Mức độ nếu lỗi |
|---|---|---|---|
| **QC2-11** | Biển báo quay lưng | Không gán nhãn biển báo chỉ thấy mặt sau (`back-facing`) | Nhẹ (`minor`) |
| **QC2-12** | Đèn giao thông khác hướng | Không gán nhãn đèn của làn vuông góc / hướng ngược lại không điều tiết xe ego | Nhẹ (`minor`) |
| **QC2-13** | Vật thể bị che khuất nặng | Không gán nhãn nếu bị che khuất > 80% diện tích và không nhận diện được lớp/thuộc tính | Nhẹ (`minor`) |
| **QC2-14** | Vùng capo / taplo xe | Không kéo polygon `drivable` đè lên phần capo/taplo xe: `c06` giới hạn `y <= 530` (ngưỡng kiểm tra `535`), `c08` giới hạn `y <= 665` (ngưỡng kiểm tra `670`) | Nhẹ (`minor`) |

---

## 3. Kiểm tra Tính liên tục Video (QCV — Video Tracking)

| Mã | Hạng mục | Tiêu chuẩn đạt (Pass) | Mức độ nếu lỗi |
|---|---|---|---|
| **QCV-21** | Liên tục ID & Gap | Track giữ nguyên `id` xuyên suốt khi đối tượng còn trong khung hình; không bị ngắt quãng (`gap`) bất thường | Chính (`major`) |
| **QCV-22** | Dịch chuyển đột ngột (Teleport) | Tâm hình không nhảy cóc quá lớn giữa 2 frame liên tiếp (ngưỡng cảnh báo `> 80` px/frame) | Chính (`major`) |
| **QCV-23** | Dao động đỉnh (Vertex Jitter) | Số đỉnh `polygon`/`polyline` ổn định qua các frame, không tăng/giảm đột ngột gây rung biên (`|Δvertices| >= 3`) | Nhẹ (`minor`) |
| **QCV-24** | Track rác 1 frame (Stray Track) | Không tồn tại track chỉ xuất hiện đúng 1 frame (`outside="0"`) rồi tắt ngay không rõ lý do | Chính (`major`) |

---

## 4. Kiểm tra Nguồn dữ liệu & Quyền riêng tư (Data Sources & Privacy)

- [ ] **Bản quyền & Nguồn (`sources.csv`):** Đủ 10 clip (`c01`–`c10`), ghi rõ `license` (CC BY 3.0), `url`, `recorded_date`. *(Hiện tại mới có `c06` điền `recorded_date = 2026-05-02`, 9/10 clip còn lại đang trống).*
- [ ] **Quyền riêng tư (Privacy):** Biển số xe và khuôn mặt người đi đường rõ nét trong vùng gần phải được làm mờ (`blur`) trước khi bàn giao hoặc đính kèm vào báo cáo/CR.

---

## 5. Quy tắc Chốt Quyết định (`Release / Hold / Rework`)

1. **Quy mô mẫu QC2:** Tối thiểu **60 nhãn** lấy mẫu ngẫu nhiên (không tính phần tự gán của QC Reviewer để đảm bảo khách quan). Nếu `< 60` nhãn → **`NEED_MORE_SAMPLES / Kiểm thêm`**.
2. **Lỗi Nghiêm trọng (`critical`):** Nếu `>= 1` lỗi nghiêm trọng (sai lệch hệ thống, rò rỉ dữ liệu riêng tư chưa xử lý, hỏng file export) → **`Rework`**.
3. **Tỷ lệ Lỗi Chính (`major`):** Nếu `major / total > 5%` → **`Rework`**.
4. **Mục tồn đọng / Tranh chấp (`open`):** Nếu `open > 0` (bao gồm các lỗi chưa sửa hoặc Change Request `CR-01..CR-03` chưa được Coach duyệt) → **`Hold`**.
5. **Đạt chuẩn (`Release`):** Khi đủ `>= 60` mẫu, `critical = 0`, `major / total <= 5%`, `open = 0`, đủ `sources.csv` và `team-gold` cho `c01`, `c02`.
