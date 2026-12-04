# Guideline Gán Nhãn Video — Version v1 (Dự thảo chờ Coach duyệt CR-01..CR-03)

- **Repository:** `K5-L2-Lab-Day20-NguyenVanQuang-2A202603200` (tên file/task CVAT: `teamQ_*`)
- **Phiên bản:** `v1` (cập nhật từ `v0` theo các đề xuất `CR-01`, `CR-02`, `CR-03` — xem chi tiết tại `changelog.md`)
- **Trạng thái:** **Dự thảo v1** — chốt áp dụng cho **Annotation Round 2** ngay sau khi đối chiếu IAA v0 và được Coach duyệt (`Approve`) các form `CR-01`..`CR-03`.
- **Dữ liệu:** **10 clip × 20 frame** (4 s × 5 fps, 1280 px = 200 frame), gán đủ mọi frame bằng chế độ **Track** trên CVAT:
  - **2 overlap clip** (`c01`, `c02`) — 3 annotator cập nhật độc lập theo `v1` để đo IAA v1 và chốt `team-gold`.
  - **8 clip riêng** (`c03–c10`).

## 1. Năm lớp cốt lõi & thuộc tính (cập nhật `CR-02`)
| Lớp | Hình học CVAT | Thuộc tính bắt buộc | Lý do & phạm vi áp dụng |
| :--- | :--- | :--- | :--- |
| `lane` | `polyline` | `style` (`solid`/`dashed`), `color` (`white`/`yellow`) | Chỉ gán khi có **vạch sơn kẻ đường thực sự** (`c02, c05–c07, c10`); sai số tâm vạch mục tiêu ≤ 5 px. |
| `drivable` | `polygon` | *(không)* | Xuất hiện ở 9–10/10 clip; lớp chủ đạo ở đường nhỏ không vạch (`c08–c10`). |
| `traffic_light` | `rectangle` | `color` (`red`/`yellow`/`green`/`off`) | Trọng tâm ở `c01`, `c02` (overlap), `c03`, `c04`; chỉ gán đèn đúng hướng xe gắn cam (`CR-01`). |
| `traffic_sign` | `rectangle` | `group` (`prohibition`/`warning`/`mandatory`/`indication`/`supplementary`*) | Dày đặc ở `c03`, `c04`; thêm **`supplementary`** cho biển phụ nhóm S theo QCVN 41 (`CR-02`). |
| `crosswalk` | `polygon` | *(không)* | 1 polygon bao trọn cụm vạch sọc qua đường ở `c01`, `c02`, `c03`. |

*\*Lưu ý `labels.json`: bổ sung giá trị `supplementary` vào `traffic_sign.group` trên CVAT Project sau khi Coach duyệt `CR-02`.*

## 2. Vùng không gán nhãn (Do-Not-Label) & Quy tắc hình học (cập nhật `CR-01`, `CR-03`)
- **Tuyệt đối không gán:**
  1. **Phương tiện & người:** xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp.
  2. **Mặt sau biển báo (`CR-01`):** Biển quay lưng chỉ thấy mặt sau/khung giá đỡ (kể cả mặt sau sơn màu xanh/xám trên cột trái `c03`) — **tuyệt đối không gán** `traffic_sign`.
  3. **Đèn không đúng hướng (`CR-01`):** Đèn mặt sau hoặc đèn quay vuông góc cho làn cắt ngang (`c01`, `c02`, `c03`) — **không gán** (không dùng `color=off` để gán đèn quay lưng).
  4. **Chữ / logo camera & nắp capo (`CR-03`):** Cắt đáy mọi polygon/polyline phía trên mốc vùng không gán — `c06` cắt phía trên **`y = 530 px`** (nắp capo + `VIETMAP`/`clideo.com`); `c08` cắt phía trên **`y = 665 px`** (nắp capo).
  5. **Vật thể ngoài taxonomy:** biển quảng cáo cửa hàng (`c04`), cột đèn, lan can / dải phân cách cứng (`c05–c07`), vỉa hè, mép rãnh/bờ tường (`c08–c10`), xe đậu cố định sát lề (`c09`).
- **Quy tắc vẽ cập nhật theo lớp:**
  - `lane` (`CR-03`): chỉ bám đúng tâm **vạch sơn thật** (≤ 5 px); **tuyệt đối không gán** mép vỉa hè, chân hàng rào hay mép nhựa đường ở các đoạn hẻm/nội khu không vạch (`c08–c10`) hoặc lề phải `c04`.
  - `drivable` (`CR-03`): vẽ **1 polygon liên thông duy nhất** cho mặt đường nhìn thấy trực tiếp ngay phía trước xe, cắt vòng theo chân bánh xe gần nhất; **không vẽ xuyên qua** khối xe máy dày đặc và **không vẽ** các mảnh mặt đường vụn quá nhỏ bị che kín giữa các xe ở xa (`c02`, `c03`).
  - `traffic_light` (`CR-01`, `CR-02`): ôm sát cụm đèn hướng thẳng về xe mình (không ôm cột); mỗi cụm đèn chỉ vẽ **1 box duy nhất** (không vẽ box nhỏ lồng bên trong gây `NESTED_BOX` như `c03` f12, `c04` f8/f17); **không tách** đồng hồ đếm ngược độc lập thành `traffic_light` riêng (nếu chung vỏ hộp đèn thì ôm gọn theo cụm đèn chính và gán màu theo đèn chính).
  - `traffic_sign` (`CR-01`, `CR-02`): ôm sát mặt trước biển; 2 biển gắn cùng 1 cột (`c03`) tách 2 box riêng; biển phụ nền trắng chữ đen dưới biển chính gán `group=supplementary`.
  - `crosswalk`: vẽ 1 polygon bao trọn cụm vạch sọc qua đường (không tách từng sọc lẻ).

## 3. Năm quy tắc bắt buộc cho chuỗi video (cập nhật `CR-02`)
1. **ID ổn định (`QCV-21`):** Giữ nguyên **1 `track_id` duy nhất** cho cùng một vật thể xuyên suốt 20 frame (vẽ ở chế độ **Track**, không vẽ rời từng frame bằng Shape); không gộp 2 vật thể vào chung 1 ID.
2. **Xử lý khi bị che (`occluded`):** Bị xe che tạm thời **≤ 3 frame** (≤ 0,6 s) và chắc chắn là cùng vật thể → bật `occluded=1`, giữ nguyên ID. Che **> 3 frame** hoặc không chắc → kết thúc track cũ (`outside=1`), mở track mới và ghi `edge_cases.csv`.
3. **Bắt đầu track (`QCV-24`):** Tại frame đầu tiên thấy rõ đúng lớp và box đạt tối thiểu **≥ 12×12 px**.
4. **Kết thúc track (`QCV-24`):** Bật `outside=1` ngay tại frame vật thể ra khỏi khung hình hoặc quá mờ không xác định được ranh giới.
5. **Chống flicker & giật hình (`QCV-22`, `QCV-23`, cập nhật `CR-02`):**
   - Đèn LED / đồng hồ đếm ngược bị tối tạm **1–3 frame** do tần số camera (như `c03` f12–f14) → **giữ nguyên `color` của frame trước**, không đổi sang `off`.
   - Chỉ đổi sang màu mới khi màu mới duy trì **≥ 3 frame liên tiếp**; chỉ chuyển sang `off` khi đèn tối liên tục **≥ 6 frame** (hoặc tắt suốt clip).
   - Đặt keyframe hợp lý và dùng interpolation của CVAT; không để hình học giật **> 10 px** giữa 2 frame liền kề.

## 4. Kiểm soát thay đổi, riêng tư & xác nhận áp dụng Round 2
- **Lịch sử thay đổi:** Ghi đầy đủ tại `changelog.md`, ánh xạ từng mục sửa `v0 → v1` với mã form (`CR-01`, `CR-02`, `CR-03`) và mã Google Form do Coach cấp.
- **Riêng tư & Repo:** Mọi ảnh minh họa đính kèm Form/Slide **phải làm mờ biển số và mặt người**; tuyệt đối không commit `raw/`, `frames/`, video thô hay ảnh chưa làm mờ lên repo public.
- **Thành viên áp dụng Round 2:** Lê Việt Long (`2A202603043`), Phạm Tiến Phát (`2A202603063`), Phạm Hữu Hưng (`2A202603087`), Nguyễn Thành Tài (`2A202603038` — Guideline Owner), Nguyễn Văn Quang (`2A202603200`).
