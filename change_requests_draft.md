# Bản 3 Form Đề xuất Sửa Guideline (v0 → v1)

- **Người soạn:** Nguyễn Thành Tài (`2A202603038`) — Guideline Owner
- **Nguồn tổng hợp:** [guideline_v0.md](guideline_v0.md), [edge_cases.csv](edge_cases.csv), [prelabel_report.md](prelabel_report.md) (Phát), [cvat_export/long_submission.md](cvat_export/long_submission.md) & [reports/long/qc_report.md](reports/long/qc_report.md) (Long), đối chiếu sơ bộ `code/iaa_video.py` giữa Hưng (`v0`) và Long (`long_assisted`) trên `c01`/`c02`.
- **Lưu ý triển khai:** Copy trực tiếp nội dung 3 form bên dưới gửi lên **Google Form của lớp** (đính kèm ảnh crop **đã làm mờ biển số & mặt người**) để Coach duyệt (`Approve`) và lấy mã Google Form chính thức.

---

## Form 1 (`CR-01`): Loại trừ mặt sau biển báo, đèn không đúng hướng & chống box đèn lồng nhau (`NESTED_BOX`)

- **Liên kết Edge Case:** `EC-01`, `EC-06`
- **Clip & Frame minh họa:** `c01` (f00–f19, đèn hướng cắt ngang mép trái), `c02` (f00–f19), `c03` (f00–f19, 2 mặt sau biển tròn cột trái, đèn ngang và `NESTED_BOX` f12), `c04` (`NESTED_BOX` f8, f17).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Mục 2 chỉ nêu ngắn gọn *"chỉ gán đèn đúng hướng lưu thông của xe gắn cam"* (không có ví dụ minh họa và chưa cấm việc vẽ 2 box lồng nhau trên cùng cụm đèn).
  - Chưa có quy định tường minh về **mặt sau biển báo**.
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **Mặt sau biển báo:** Tuyệt đối **không gán** biển quay lưng (chỉ thấy mặt sau/khung giá đỡ, không thấy nội dung mặt trước), kể cả mặt sau sơn màu xanh/xám (`c03`).
  2. **Đèn không đúng hướng:** Tuyệt đối **không gán** đèn mặt sau hoặc đèn quay vuông góc cho làn cắt ngang (không dùng `color=off` để gán đèn quay lưng). Chỉ gán cụm đèn hướng thẳng về chiều di chuyển của xe gắn cam.
  3. **Chống `NESTED_BOX`:** Mỗi cụm đèn tín hiệu chỉ vẽ **1 box `traffic_light` duy nhất** ôm trọn cụm đèn; không vẽ thêm box nhỏ lồng bên trong cho từng bóng đơn lẻ.
  4. Bổ sung 1 ảnh ví dụ Đúng/Sai (đã làm mờ biển số & mặt người) trong `guideline_v1.pdf`.
- **Ảnh hưởng (lớp, số track & bằng chứng thực tế):**
  - Lớp ảnh hưởng: `traffic_light`, `traffic_sign`.
  - **Bằng chứng đối chiếu Hưng vs Long (`long_assisted`):** `c01` có `traffic_sign F1 = 0.000`, `traffic_light F1 = 0.094`; `c02` có `traffic_sign F1 = 0.000`, `traffic_light F1 = 0.561` và `1 ID switch`.
  - **Bằng chứng Pre-label & Long QC:** loại ~9 track đèn sai hướng (`c02`: 3, `c03`: 5, `c05`: 1), 2 track mặt sau biển ở `c03`, bỏ đèn ngang ở `c03`, và xử lý 3 cảnh báo `NESTED_BOX` (`c03` f12; `c04` f8, f17).
- **Ảnh đính kèm:** `[Đính kèm ảnh crop c03/c01 đã làm mờ biển số & mặt người khi nộp Google Form]`

---

## Form 2 (`CR-02`): Chống flicker màu đèn LED / đồng hồ đếm ngược & Thêm nhóm biển phụ (`supplementary`)

- **Liên kết Edge Case:** `EC-03`
- **Clip & Frame minh họa:** `c03` (f12–f14 đèn LED đỏ tối tạm; biển phụ gắn dưới biển cấm rẽ), `c04` (f00–f19 đèn có đồng hồ đếm ngược & biển chỉ dẫn lớn), `c10` (Quang phải sửa lỗi flicker ở commit `6237b9e`).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Quy tắc 5 (`QCV-22`): *"Chỉ đổi thuộc tính (như `color` đèn) tại đúng frame đổi màu thật"* nhưng chưa nêu ngưỡng số frame tối khi đèn LED/đếm ngược nhấp nháy theo tần số camera.
  - Chưa quy định rõ đồng hồ đếm ngược gắn cạnh đèn có gán là `traffic_light` không.
  - Thuộc tính `traffic_sign.group` trong `labels.json` chỉ có 4 giá trị (`prohibition`, `warning`, `mandatory`, `indication`), chưa có giá trị cho **biển phụ** (QCVN 41 nhóm S).
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **Đèn LED tối tạm 1–3 frame:** Giữ nguyên giá trị `color` của frame trước đó. Chỉ đổi sang màu mới khi màu mới duy trì **≥ 3 frame liên tiếp**; chỉ chuyển sang `off` khi đèn tối liên tục **≥ 6 frame** (hoặc tắt suốt clip).
  2. **Đồng hồ đếm ngược:** Không tách thành box `traffic_light` riêng nếu đứng độc lập chỉ hiện số (thống nhất theo cách Long đã bỏ nhãn đếm ngược ở `c03`); nếu nằm chung vỏ hộp đèn tín hiệu thì ôm gọn theo cụm đèn chính và gán `color` theo màu đèn chính.
  3. **Biển phụ (`traffic_sign.group`):** Thêm giá trị **`supplementary`** vào `labels.json` (và CVAT Project) cho biển phụ hình chữ nhật nền trắng/chữ đen gắn dưới biển chính (tách box riêng theo quy tắc 2 biển cùng cột).
- **Ảnh hưởng (lớp, số track & bằng chứng thực tế):**
  - Lớp ảnh hưởng: `traffic_light` (`color`), `traffic_sign` (`group`).
  - **Bằng chứng thực tế:** Đèn LED `c03` tối tạm f12–f14 (`prelabel_report.md`), Long bỏ nhãn đồng hồ đếm ngược ở `c03` (`long_submission.md`), Quang sửa lỗi flicker ở `c10` (commit `6237b9e`), và 7/8 track đèn vòng 1 phải sửa thuộc tính màu.
- **Ảnh đính kèm:** `[Đính kèm ảnh crop c03 (f12–f14) và c04 đã làm mờ biển số & mặt người khi nộp Google Form]`

---

## Form 3 (`CR-03`): Quy tắc `drivable` khi xe máy che dày đặc, cấm gán mép vỉa hè thành `lane` & chốt mốc cắt đáy

- **Liên kết Edge Case:** `EC-02`, `EC-04`, `EC-05`
- **Clip & Frame minh họa:** `c01` (độ lệch `lane` = 7,37 px > 5 px), `c02` (overlap, xe máy che vạch nhiều), `c03` (xe máy che gần kín mặt đường), `c04` (mép vỉa hè & hàng rào), `c06`/`c08` (nắp capo & watermark), `c08`–`c10` (đường nhỏ không vạch).
- **Quy tắc đang dùng (`guideline_v0`):**
  - Mục 2 nêu `drivable` bao mặt đường nhìn thấy trực tiếp nhưng chưa nói rõ cách xử lý khi xe máy xếp dày đặc (`c02`, `c03`).
  - Chưa cấm tường minh việc gán **mép vỉa hè / chân hàng rào** thành `lane` hay `drivable`, và chưa chốt tọa độ `y` cắt đáy cho `c06`, `c08`.
- **Quy tắc đề xuất (`guideline_v1`):**
  1. **`drivable` khi có xe che chắn:** Vẽ **1 polygon `drivable` liên thông duy nhất** cho mặt đường nhìn thấy trực tiếp ngay phía trước xe gắn cam (cắt vòng theo chân bánh xe gần nhất), không vẽ trùm qua khối xe máy dày đặc và **không** vẽ các mảnh đường vụn quá nhỏ kẹt giữa các xe ở xa (`c03`).
  2. **Đường không vạch & mép vỉa hè:** Chỉ gán `lane` khi có **vạch sơn kẻ đường thực sự** (trắng/vàng). Tuyệt đối **không gán** mép vỉa hè, rãnh thoát nước, chân hàng rào (`c04`) hoặc mép đường ở các clip hẻm/nội khu không vạch (`c08`, `c09`, `c10`) thành `lane` — các clip này chỉ gán `drivable` (và `traffic_sign` nếu có).
  3. **Mốc cắt đáy vùng không gán:** Thống nhất đường cắt phía trên nắp capo/watermark tại **`y = 530 px` (`c06`)** và **`y = 665 px` (`c08`)**.
- **Ảnh hưởng (lớp, số track & bằng chứng thực tế):**
  - Lớp ảnh hưởng: `drivable`, `lane` trên toàn bộ 10 clip.
  - **Bằng chứng thực tế:** Đối chiếu Hưng vs Long (`c01`) cho thấy `lane F1 = 0.522` với **độ lệch trung bình 7.37 px** (chỉ 33.3% đạt chuẩn ≤ 5 px); Long phải xóa polygon nhận nhầm hàng rào và polyline bám mép vỉa hè ở `c04` (`long_submission.md`); `c03` có 0 `drivable` ở pre-label v2 do xe máy che kín.
- **Ảnh đính kèm:** `[Đính kèm ảnh crop c02/c03 và c04/c08 đã làm mờ biển số & mặt người khi nộp Google Form]`
