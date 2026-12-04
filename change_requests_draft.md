# Bản nháp 3 Form Đề xuất Sửa Guideline (v0 → v1)

- **Người soạn:** Nguyễn Thành Tài (`2A202603038`) — Guideline Owner
- **Nguồn tổng hợp:** [guideline_v0.md](guideline_v0.md), [edge_cases.csv](edge_cases.csv), [prelabel_report.md](prelabel_report.md) (Mục 4).
- **Trạng thái:** Bản nháp sẵn sàng — sau khi **Phạm Hữu Hưng (TV3)** chạy xong **IAA v0** ([iaa_report.md](iaa_report.md)), bổ sung số liệu bất đồng (F1/Kappa/số track lệch) và đính kèm **ảnh minh họa đã làm mờ biển số & mặt người** rồi gửi Google Form cho Coach duyệt.

---

## Form 1 (`CR-01`): Loại trừ mặt sau biển báo & Đèn tín hiệu không đúng hướng lưu thông

- **Liên kết Edge Case:** `EC-01`, `EC-06`
- **Clip & Frame minh họa:** `c01` (f00–f19, đèn hướng cắt ngang mép trái), `c03` (f00–f19, 2 mặt sau biển tròn cột trái & đèn mặt sau/mặt bên trên giá ngang).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Mục 2 chỉ nêu ngắn gọn *"chỉ gán đèn đúng hướng lưu thông của xe gắn cam"* (không có ví dụ minh họa nên vòng review pre-label vẫn giữ 2 track đèn quay lưng với `color=off`).
  - Chưa có quy định tường minh về **mặt sau biển báo**, dẫn đến mặt sau sơn xanh/xám trên cột trái `c03` bị gán nhầm thành `traffic_sign` (`mandatory`/`indication`).
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **Mặt sau biển báo:** Tuyệt đối **không gán** biển quay lưng (chỉ thấy mặt sau/khung giá đỡ, không thấy nội dung mặt trước), kể cả mặt sau có sơn màu xanh/xám.
  2. **Đèn không đúng hướng:** Tuyệt đối **không gán** đèn mặt sau hoặc đèn quay vuông góc cho làn cắt ngang (không dùng `color=off` để gán đèn quay lưng). Chỉ gán cụm đèn hướng thẳng về chiều di chuyển của xe gắn cam.
  3. Bổ sung 1 ảnh ví dụ Đúng/Sai (đã làm mờ biển số & mặt người) trong `guideline_v1.pdf`.
- **Ảnh hưởng (lớp, số track):**
  - Lớp ảnh hưởng: `traffic_light`, `traffic_sign`.
  - Số track ước tính: loại bỏ ~9 track đèn sai hướng (`c02`: 3, `c03`: 5, `c05`: 1 theo `prelabel_report.md`) và 2 track mặt sau biển ở `c03`. *[Bổ sung thêm số liệu bất đồng IAA v0 trên `c01`/`c02` sau khi có `iaa_report.md`.]*
- **Ảnh đính kèm:** `[CHỜ: chèn ảnh crop c03/c01 đã làm mờ biển số & mặt người]`

---

## Form 2 (`CR-02`): Chống flicker màu đèn LED / đồng hồ đếm ngược & Thêm nhóm biển phụ (`supplementary`)

- **Liên kết Edge Case:** `EC-03`
- **Clip & Frame minh họa:** `c03` (f12–f14 đèn LED đỏ tối tạm; biển phụ gắn dưới biển cấm rẽ), `c04` (f00–f19 đèn có đồng hồ đếm ngược & biển chỉ dẫn lớn).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Quy tắc 5 (`QCV-22`): *"Chỉ đổi thuộc tính (như `color` đèn) tại đúng frame đổi màu thật"* nhưng chưa nêu ngưỡng số frame tối khi đèn LED/đếm ngược nhấp nháy theo tần số camera (dễ bị gán nhầm `off` 1–3 frame gây lỗi flicker).
  - Chưa quy định rõ đồng hồ đếm ngược gắn cạnh đèn có gán là `traffic_light` không.
  - Thuộc tính `traffic_sign.group` trong `labels.json` chỉ có 4 giá trị (`prohibition`, `warning`, `mandatory`, `indication`), chưa có giá trị cho **biển phụ** (nhóm S theo QCVN 41).
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **Đèn LED tối tạm 1–3 frame:** Giữ nguyên giá trị `color` của frame trước đó. Chỉ đổi sang màu mới khi màu mới duy trì **≥ 3 frame liên tiếp**; chỉ chuyển sang `off` khi đèn tắt/tối liên tục **≥ 6 frame** (hoặc tắt hẳn suốt clip).
  2. **Đồng hồ đếm ngược:** Không tách thành box `traffic_light` riêng nếu đứng độc lập chỉ hiện số; nếu nằm chung trong cùng 1 vỏ hộp đèn tín hiệu thì ôm gọn theo cụm đèn chính và gán `color` theo màu đèn chính.
  3. **Biển phụ (`traffic_sign.group`):** Thêm giá trị **`supplementary`** vào `labels.json` (và CVAT Project) cho các biển phụ hình chữ nhật nền trắng/chữ đen gắn dưới biển chính (tách box riêng theo quy tắc 2 biển cùng cột).
- **Ảnh hưởng (lớp, số track):**
  - Lớp ảnh hưởng: `traffic_light` (`color`), `traffic_sign` (`group`).
  - Số track ước tính: giảm lỗi flicker `color` trên `c01`, `c02`, `c03`, `c04`; chuẩn hóa nhóm biển phụ ở `c03`, `c04`. *[Bổ sung Kappa `traffic_light.color` & `traffic_sign.group` từ IAA v0.]*
- **Ảnh đính kèm:** `[CHỜ: chèn ảnh crop c03 (f12–f14) và c04 đã làm mờ biển số & mặt người]`

---

## Form 3 (`CR-03`): Quy tắc `drivable` khi bị xe máy che dày đặc & Đường nhỏ không vạch (`lane` vs mép vỉa hè)

- **Liên kết Edge Case:** `EC-02`, `EC-05`
- **Clip & Frame minh họa:** `c02` (overlap, xe máy che vạch nhiều), `c03` (xe máy che gần kín mặt đường phía trước), `c04` (mép vỉa hè bên phải), `c08`–`c10` (đường nhỏ/hẻm không vạch sơn).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Mục 2 nêu: *"`drivable`: bao toàn bộ mặt đường xe chạy được nhìn thấy trực tiếp phía trên mép nắp capo/logo"*, nhưng chưa nói rõ khi xe máy xếp dày đặc (`c02`, `c03`) có vẽ xuyên qua khối xe hay cắt vòng tránh, và các khe hở mặt đường quá nhỏ giữa các xe có cần vẽ thành polygon riêng không.
  - Chưa cấm rõ việc gán **mép vỉa hè / chân hàng rào** thành `lane` trên các đoạn đường không có vạch sơn (`c08`–`c10`) hoặc lề đường (`c04`).
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **`drivable` khi có xe che chắn:** Vẽ **1 polygon `drivable` liên thông duy nhất** cho phần mặt đường nhìn thấy trực tiếp ngay phía trước xe gắn cam (cắt vòng theo chân bánh xe gần nhất, không vẽ trùm qua cụm xe máy dày đặc và **không** vẽ các mảnh đường vụn rời rạc diện tích quá nhỏ bị kẹt giữa các xe ở xa như `c03`).
  2. **Đường không vạch & mép vỉa hè:** Chỉ gán `lane` khi có **vạch sơn kẻ đường thực sự** (dải sơn trắng/vàng trên mặt đường). Tuyệt đối **không gán** mép vỉa hè, rãnh thoát nước, chân tường hoặc mép nhựa đường ở các clip hẻm/nội khu không vạch (`c08`, `c09`, `c10`) thành `lane` — các clip này chỉ gán `drivable` (và `traffic_sign` nếu có).
  3. **Mốc cắt vùng không gán (`c06`, `c08`):** Thống nhất đường cắt đáy trên nắp capo/watermark (`y ≈ 530 px` ở `c06`, `y ≈ 665 px` ở `c08`) để polygon `drivable` và polyline `lane` không chạm chữ in/nắp capo.
- **Ảnh hưởng (lớp, số track):**
  - Lớp ảnh hưởng: `drivable`, `lane`.
  - Số track ước tính: toàn bộ 10 clip (đặc biệt overlap `c02`, `c03`, `c04`, `c08`–`c10`). *[Bổ sung F1 `drivable` và độ lệch polyline `lane` từ IAA v0.]*
- **Ảnh đính kèm:** `[CHỜ: chèn ảnh crop c02/c03 và c08/c09 đã làm mờ biển số & mặt người]`
