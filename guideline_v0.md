# Guideline Gán Nhãn Video — Version v0 (1 Trang)

- **Repository:** `K5-L2-Lab-Day20-NguyenVanQuang-2A202603200` (tên file/task CVAT tạm: `teamQ_*`)
- **Phiên bản:** `v0` (rút gọn từ Road v2.0 cho bộ clip `c01–c10`)
- **Dữ liệu:** **10 clip × 20 frame** (4 s × 5 fps, 1280 px = 200 frame), gán đủ mọi frame bằng chế độ **Track** trên CVAT:
  - **2 overlap clip** (`c01` giao lộ đêm gầm cầu vượt HN; `c02` giao lộ ngày đông xe máy che vạch HN) — 3 annotator gán độc lập, **không trao đổi** đến Task 5.
  - **8 clip riêng** (`c03–c10`).

## 1. Năm lớp cốt lõi đã chọn & lý do
| Lớp | Hình học | Thuộc tính bắt buộc | Lý do chọn theo bộ clip `c01–c10` |
| :--- | :--- | :--- | :--- |
| `lane` | Polyline | `style` (`solid`/`dashed`), `color` (`white`/`yellow`) | Rõ ở `c05` (Vành đai 3), `c06` (cao tốc), `c07` (Tây Hồ); bị xe máy che nhiều ở `c02` (overlap) → đo độ lệch polyline (≤ 5 px) và ID switch. |
| `drivable` | Polygon | *(không)* | Xuất hiện ở **10/10 clip**, là lớp chủ đạo ở các đoạn đường nhỏ không vạch (`c08` Nha Trang, `c09` TP.HCM đêm, `c10` Ecopark). |
| `traffic_light` | Box | `color` (`red`/`yellow`/`green`/`off`) | Trọng tâm ở **cả 2 overlap clip (`c01`, `c02`)** và `c03`, `c04` (đèn đếm ngược TP.HCM) → đo Cohen's kappa và lỗi flicker màu đèn. |
| `traffic_sign` | Box | `group` (`prohibition`/`warning`/`mandatory`/`indication`) | Dày đặc ở `c03`, `c04` (nhiều biển chỉ dẫn/cấm/hiệu lệnh), có ở `c02, c07, c08`. |
| `crosswalk` | Polygon | *(không)* | Rõ ở foreground `c01` (overlap) và giao lộ `c02` → đủ cả 3 dạng hình học (box / polyline / polygon) trên overlap clip. |

## 2. Vùng không gán nhãn (Do-Not-Label) & Quy tắc hình học
- **Tuyệt đối không gán:**
  1. **Phương tiện & người:** xe máy, ô tô, xe tải, xe buýt, người đi bộ, người đi xe đạp.
  2. **Chữ / logo camera in ở đáy khung hình:** vùng watermark `VIETMAP / clideo.com` ở đáy `c06`.
  3. **Nắp capo / mặt táp-lô xe gắn cam:** phần đầu xe ở đáy `c06`, `c08` (polygon `drivable` dừng ngay mép trên nắp capo/chữ in).
  4. **Vật thể ngoài taxonomy:** biển quảng cáo cửa hàng (`c04`), cột đèn, lan can / dải phân cách cứng (`c05–c07`), vỉa hè, xe đậu cố định sát lề (`c09`).
- **Quy tắc vẽ theo lớp:**
  - `lane`: bám đúng tâm vạch sơn (sai số mục tiêu ≤ 5 px).
  - `drivable`: bao toàn bộ mặt đường xe chạy được nhìn thấy trực tiếp phía trên mép nắp capo/logo.
  - `traffic_light`: ôm sát cụm đèn tín hiệu (không ôm cột); chỉ gán đèn đúng hướng lưu thông của xe gắn cam.
  - `traffic_sign`: ôm sát mặt biển; 2 biển gắn cùng 1 cột (`c03`) tách 2 box riêng.
  - `crosswalk`: vẽ 1 polygon bao trọn cụm vạch sọc qua đường (không tách từng sọc lẻ).

## 3. Năm quy tắc bắt buộc cho chuỗi video
1. **ID ổn định (`QCV-21`):** Giữ nguyên 1 `track_id` cho cùng một vật thể xuyên suốt 20 frame; không gộp 2 vật thể vào chung 1 ID.
2. **Xử lý khi bị che (`occluded`):** Bị xe che tạm thời **≤ 3 frame** (≤ 0,6 s) và chắc chắn là cùng vật thể → bật `occluded=1`, giữ nguyên ID. Che **> 3 frame** hoặc không chắc → kết thúc track cũ (`outside=1`), mở track mới và ghi `edge_cases.csv`.
3. **Bắt đầu track (`QCV-24`):** Tại frame đầu tiên thấy rõ đúng lớp và box đạt tối thiểu **≥ 12×12 px**.
4. **Kết thúc track (`QCV-24`):** Bật `outside=1` ngay tại frame vật thể ra khỏi khung hình hoặc quá mờ không xác định được ranh giới.
5. **Chống flicker & giật hình (`QCV-22`, `QCV-23`):** Chỉ đổi thuộc tính (như `color` đèn) tại đúng frame đổi màu thật. Sửa trên keyframe và dùng interpolation của CVAT; không để hình học giật **> 10 px** giữa 2 frame liền kề.

## 4. Ca để ngỏ, kiểm soát thay đổi & riêng tư
- Các ca mở (`EC-01`..`EC-05`) ghi tại `edge_cases.csv` (`c01` đèn đêm/hướng ngang, `c02` xe máy che vạch & `drivable`, `c03/c04` biển phụ/biển chỉ dẫn lớn/đèn đếm ngược, `c06/c08` mép cắt nắp capo & logo, `c08–c10` đường không vạch).
- **Kiểm soát thay đổi:** Giữ nguyên **v0** suốt Pilot và Round 1. Mọi thay đổi sang **v1** bắt buộc gửi qua **Google Form** để coach duyệt (`Approve`), không tự sửa miệng.
- **Riêng tư & Repo:** Ảnh minh họa đính kèm Form/Slide **phải làm mờ biển số và mặt người**; không commit `raw/`, `frames/` hoặc ảnh chưa làm mờ lên repo public.

## 5. Xác nhận thành viên nhóm
| STT | Họ và tên | MSSV | Vai trò | Trạng thái xác nhận |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Lê Việt Long | `2A202603043` | Data Lead + Annotator | Chờ xác nhận |
| 2 | Phạm Tiến Phát | `2A202603063` | AI Pre-label Engineer + Annotator | Đã áp dụng (Pre-label) |
| 3 | Phạm Hữu Hưng | `2A202603087` | IAA Engineer + Annotator | Đã áp dụng (Round 1) |
| 4 | Nguyễn Thành Tài | `2A202603038` | Guideline Owner | Đã xác nhận |
| 5 | Nguyễn Văn Quang | `2A202603200` | QC Reviewer | Chờ xác nhận |
