# Changelog Guideline (`v0 → v1`)

- **Người phụ trách:** Nguyễn Thành Tài (`2A202603038`) — Guideline Owner
- **Tài liệu liên quan:** `guideline_v0.pdf` → `guideline_v1.pdf`, `edge_cases.csv`, `change_requests_draft.md`, `prelabel_report.md`, `iaa_report.md`

---

## 1. Bảng ánh xạ thay đổi và mã Form (CR-id)

| Phiên bản | Mã đề xuất | Mã Google Form (Coach) | Edge Case liên kết | Mục bị ảnh hưởng | Tóm tắt thay đổi | Trạng thái duyệt |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `v0` | — | — | — | Toàn bộ | Phát hành Guideline v0: chốt 5 lớp (`lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`), vùng không gán nhãn và 5 quy tắc video (`QCV-21`..`QCV-24`). Đủ 5/5 thành viên xác nhận. | Đã áp dụng (Round 1) |
| `v1` (dự thảo) | `CR-01` | `[CHỜ ĐIỀN MÃ FORM]` | `EC-01`, `EC-06` | Mục 2 (Do-Not-Label, `traffic_light`, `traffic_sign`) | Cấm tường minh việc gán **mặt sau biển báo** (kể cả mặt sau sơn xanh/xám ở `c03`) và **đèn quay lưng / quay vuông góc** (không dùng `color=off` cho đèn sai hướng). Bổ sung ảnh ví dụ Đúng/Sai đã làm mờ. | Chờ gửi & Coach duyệt |
| `v1` (dự thảo) | `CR-02` | `[CHỜ ĐIỀN MÃ FORM]` | `EC-03` | Mục 1 (`traffic_sign.group`), Mục 2 (`traffic_light`), Mục 3 (Quy tắc 5 `QCV-22`) | 1) Quy định ngưỡng chống flicker đèn LED/đếm ngược: tối tạm 1–3 frame giữ màu trước; đổi màu mới cần ≥ 3 frame; chuyển `off` cần tối liên tục ≥ 6 frame.<br>2) Không tách đồng hồ đếm ngược độc lập thành `traffic_light` riêng.<br>3) Thêm giá trị `supplementary` cho biển phụ (QCVN 41 nhóm S) trong `traffic_sign.group`. | Chờ gửi & Coach duyệt |
| `v1` (dự thảo) | `CR-03` | `[CHỜ ĐIỀN MÃ FORM]` | `EC-02`, `EC-04`, `EC-05` | Mục 2 (`drivable`, `lane`, vùng không gán) | 1) `drivable`: vẽ 1 polygon liên thông duy nhất cho mặt đường thấy trực tiếp, cắt vòng theo bánh xe gần nhất, không vẽ xuyên khối xe máy và không vẽ mảnh đường vụn quá nhỏ (`c02`, `c03`).<br>2) `lane`: chỉ gán vạch sơn thật; cấm gán mép vỉa hè/bờ đường ở đường nhỏ không vạch (`c08–c10`) và lề phải `c04`.<br>3) Chuẩn hóa đường cắt đáy vùng không gán: `c06` tại `y = 530 px`, `c08` tại `y = 665 px`. | Chờ gửi & Coach duyệt |

---

## 2. Chi tiết bằng chứng phát sinh thay đổi
- **Từ Pre-label v1/v2 (`prelabel_report.md`, Mục 4):**
  - `CR-01`: Vòng 1 review `c03` gán nhầm 2 mặt sau biển báo thành `mandatory`/`indication` và giữ nhầm 2 track đèn quay lưng với `color=off`; vòng 2 loại 9 track đèn sai hướng (`c02`: 3, `c03`: 5, `c05`: 1).
  - `CR-02`: Đèn LED `c03` tối tạm ở `f12–f14` gây flicker nếu gán theo từng frame; `labels.json` bản v0 thiếu nhóm `supplementary` cho biển phụ ở `c03`/`c04`.
  - `CR-03`: Xe máy che gần kín mặt đường `c03` (0 `drivable` ở pre-label v2); mép vỉa hè lọt vào `lane` ở `c04`; đường nhỏ không vạch ở `c08–c10`; đo được mốc nắp capo/watermark ở `c06` (`y = 530 px`) và `c08` (`y = 665 px`).
- **Từ IAA v0 (`iaa_report.md`):**
  - `[CHỜ CẬP NHẬT SAU KHI CÓ IAA v0: điền Top 3 chỉ số đồng thuận thấp nhất của c01, c02 làm bằng chứng bổ sung cho CR-01..CR-03.]`

---

## 3. Ghi chú triển khai Round 2
- Sau khi Coach duyệt (`Approve`) và cấp mã Google Form chính thức:
  1. Thay `[CHỜ ĐIỀN MÃ FORM]` ở bảng trên và cột `cr_id` trong `edge_cases.csv` bằng mã form thật.
  2. Nếu `CR-02` được duyệt, cập nhật thêm `"supplementary"` vào `traffic_sign.group` trong `labels.json` và Project CVAT.
  3. Bỏ nhãn "(Dự thảo)" trên `guideline_v1.md`, xuất lại `guideline_v1.pdf` bản chính thức để cả nhóm sửa nhãn Round 2.
