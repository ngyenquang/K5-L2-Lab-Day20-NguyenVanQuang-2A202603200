# Guideline v0 (1 trang) — Nhóm ...

- **Ngày:** YYYY-MM-DD
- **Guideline owner:** ...
- **Nguồn gốc:** Rút gọn từ Road v2.0 cho bộ clip của nhóm.

## 1. Lớp nhãn cốt lõi đã chọn (4–5 lớp) & lý do
| Lớp | Hình học | Thuộc tính bắt buộc | Lý do chọn cho bộ clip của nhóm |
| :--- | :--- | :--- | :--- |
| `lane` | polyline | `style`, `color` | ... |
| `drivable` | polygon | — | ... |
| `traffic_light` | box | `color` | ... |
| `traffic_sign` | box | `group` | ... |
| *(Tùy chọn lớp thứ 5)* | ... | ... | ... |

> **Nhắc lại:** Không gán xe máy, ô tô, xe tải, bus, người đi bộ, người đi xe đạp.

## 2. Năm quy tắc cốt lõi cho video
1. **ID ổn định:** Giữ nguyên `track_id` xuyên suốt clip khi vật thể còn trong cảnh; không gộp 2 vật thể khác nhau vào cùng 1 ID.
2. **Xử lý khi bị che (`occluded`):** Vạch/biển/đèn bị xe khác che khuất tạm thời thì bật `occluded=1` nếu chắc chắn là cùng vật thể; nếu không chắc thì kết thúc track cũ và tạo track mới + ghi vào edge-case log.
3. **Khi nào kết thúc một track:** Khi vật thể ra khỏi khung hình hoàn toàn (đánh dấu `outside=1` ở frame đầu tiên biến mất) hoặc bị che quá ... frame liên tiếp.
4. **Khi nào bắt đầu track mới:** Ngay tại frame đầu tiên vật thể xuất hiện rõ đủ để nhận dạng lớp và hình học.
5. **Thuộc tính đổi theo thời gian:** Chỉ đổi thuộc tính (như `color` của `traffic_light`) tại đúng frame đèn đổi màu thật; không để nhấp nháy giữa các frame liền kề.

## 3. Danh sách ca chưa rõ (để ngỏ cho Pilot & Task 5)
1. ...
2. ...
3. ...
