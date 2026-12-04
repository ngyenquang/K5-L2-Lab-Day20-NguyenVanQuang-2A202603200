# Changelog Guideline (`v0 → v1`)

- **Người phụ trách:** Nguyễn Thành Tài (`2A202603038`) — Guideline Owner
- **Tài liệu liên quan:** `guideline_v0.pdf` → `guideline_v1.pdf`, `edge_cases.csv`, `change_requests_draft.md`, `prelabel_report.md`, `cvat_export/long_submission.md`, `reports/long/qc_report.md`, `iaa_report.md`

---

## 1. Bảng ánh xạ thay đổi và mã Form (CR-id)

| Phiên bản | Mã đề xuất | Mã Google Form (Coach) | Edge Case liên kết | Mục bị ảnh hưởng | Tóm tắt thay đổi | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `v0` | — | — | — | Toàn bộ | Phát hành Guideline v0: chốt 5 lớp (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`), vùng không gán nhãn và 5 quy tắc video (`QCV-21`..`QCV-24`). Đủ 5/5 thành viên xác nhận. | Đã áp dụng (Round 1) |
| `v1` | `CR-01` | `[Điền mã Google Form sau khi Coach duyệt]` | `EC-01`, `EC-06` | Mục 2 (Do-Not-Label, `traffic_light`, `traffic_sign`) | Cấm tường minh gán **mặt sau biển báo** (kể cả mặt sau sơn xanh/xám ở `c03`), **đèn quay lưng / quay vuông góc** (không dùng `color=off` cho đèn sai hướng) và **chống `NESTED_BOX`** (mỗi cụm đèn chỉ vẽ 1 box duy nhất). | Đã soạn đủ bằng chứng — chờ Coach duyệt |
| `v1` | `CR-02` | `[Điền mã Google Form sau khi Coach duyệt]` | `EC-03` | Mục 1 (`traffic_sign.group`), Mục 2 (`traffic_light`), Mục 3 (Quy tắc 5 `QCV-22`) | 1) Ngưỡng chống flicker đèn LED/đếm ngược: tối tạm 1–3 frame giữ màu trước; đổi màu mới cần ≥ 3 frame; chuyển `off` cần tối liên tục ≥ 6 frame.<br>2) Không tách đồng hồ đếm ngược độc lập thành `traffic_light` riêng.<br>3) Thêm giá trị `supplementary` cho biển phụ (QCVN 41 nhóm S) trong `traffic_sign.group`. | Đã soạn đủ bằng chứng — chờ Coach duyệt |
| `v1` | `CR-03` | `[Điền mã Google Form sau khi Coach duyệt]` | `EC-02`, `EC-04`, `EC-05` | Mục 2 (`drivable`, `lane`, vùng không gán) | 1) `drivable`: vẽ 1 polygon liên thông duy nhất cho mặt đường thấy trực tiếp, cắt vòng theo bánh xe gần nhất, không vẽ xuyên khối xe máy và không vẽ mảnh đường vụn quá nhỏ (`c02`, `c03`).<br>2) `lane`: chỉ gán vạch sơn thật; cấm gán mép vỉa hè/hàng rào ở đường không vạch (`c08–c10`) và lề phải `c04`.<br>3) Chuẩn hóa đường cắt đáy vùng không gán: `c06` tại `y = 530 px`, `c08` tại `y = 665 px`. | Đã soạn đủ bằng chứng — chờ Coach duyệt |

---

## 2. Bằng chứng thực tế phát sinh thay đổi (từ dữ liệu các thành viên)
- **Từ Pre-label v1/v2 của Phát (`prelabel_report.md`, Mục 4):**
  - `CR-01`: Vòng 1 review `c03` gán nhầm 2 mặt sau biển báo thành `mandatory`/`indication` và giữ nhầm 2 track đèn quay lưng với `color=off`; vòng 2 loại 9 track đèn sai hướng (`c02`: 3, `c03`: 5, `c05`: 1).
  - `CR-02`: Đèn LED `c03` tối tạm f12–f14 gây flicker nếu gán từng frame; `labels.json` bản v0 thiếu nhóm `supplementary` cho biển phụ ở `c03`/`c04`.
  - `CR-03`: Xe máy che gần kín mặt đường `c03` (0 `drivable` ở pre-label v2); mép vỉa hè lọt vào `lane` ở `c04`; mốc cắt đáy thực tế tại `c06` (`y = 530 px`) và `c08` (`y = 665 px`).
- **Từ Round 1 & AutoQC của Long (`cvat_export/long_submission.md`, `reports/long/qc_report.md`):**
  - `CR-01`, `CR-02`: Đã bỏ nhãn đồng hồ đếm ngược và đèn ngang ở `c03`; AutoQC phát hiện 3 cảnh báo `NESTED_BOX` (`c03` f12; `c04` f8, f17) và `SHORT_TRACK` (2 frame) ở `c02`, `c03`, `c04`.
  - `CR-03`: Phải bỏ polygon nhận nhầm hàng rào và polyline bám mép vỉa hè ở `c04`.
- **Từ Round 1 của Quang (`cvat_export/v0/teamQ_c10_quang.xml`, commit `6237b9e`):**
  - `CR-02`: Phải cập nhật riêng 1 commit sửa lỗi flicker cho `c10`.
- **Từ đối chiếu sơ bộ `code/iaa_video.py pair` giữa Hưng (`v0`) và Long (`long_assisted`):**
  - `c01`: `F1 tổng = 0.429`, độ lệch vạch `7.37 px` (chỉ 33.3% đạt ≤ 5 px); Top 3 thấp nhất: `traffic_sign` (`F1 = 0.000`), `traffic_light` (`F1 = 0.094`), `lane` (`F1 = 0.522`).
  - `c02`: `F1 tổng = 0.514`, `1 ID switch`; Top 3 thấp nhất: `traffic_sign` (`F1 = 0.000`), `traffic_light` (`F1 = 0.561`).
  - *(Lưu ý: `long_assisted` là bản hỗ trợ AI, chưa phải cặp độc lập 3 người; bảng IAA v0 chính thức sẽ được Hưng chốt trong `iaa_report.md` khi có đủ 6 file overlap độc lập.)*

---

## 3. Ghi chú triển khai Round 2
- Ngay khi Coach duyệt (`Approve`) và cấp mã Google Form chính thức:
  1. Thay `[Điền mã Google Form sau khi Coach duyệt]` ở bảng trên và cột `cr_id` trong `edge_cases.csv` bằng mã form thật.
  2. Nếu `CR-02` được duyệt, bổ sung `"supplementary"` vào `traffic_sign.group` trong `labels.json` và Project CVAT.
  3. Clip riêng `c09` của Tài đã kiểm tra tuân thủ đầy đủ `guideline_v1` (1 track `drivable` duy nhất, không gán `lane` trên đường không vạch, 0 ID switch, 0 flicker) và đã xuất sẵn tại `cvat_export/v1/teamQ_c09_tai.xml`.
