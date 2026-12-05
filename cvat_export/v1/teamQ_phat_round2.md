# Round 2: Phạm Tiến Phát (2A202603063)

- **Clip:** c01, c02 (overlap, gán độc lập, không xem bản của người khác).
- **Guideline:** `guideline_v1.md` (CR-01, CR-02, CR-03).
- **Điểm xuất phát:** bản Round 1 của mình (`cvat_export/v0/teamQ_c0{1,2}_phat.xml`). Bản trong CVAT (task 87, 88) trùng khớp từng byte với bản này trước khi sửa.
- **File export (CVAT for video 1.1):** `teamQ_c01_phat.xml`, `teamQ_c02_phat.xml`. Import vào CVAT rồi export lại: lệch 0 px so với file dựng.
- **Tạo lại:** `python code/assist/build_v1.py`. Script đọc bản v0, chỉ thay các track ở mục 1 và giữ nguyên các track còn lại.

## 1. Track đã sửa

| Clip | Track | Lý do | Thay đổi so với v0 |
|---|---|---|---|
| c01 | `drivable` f0–19 | **CR-03**: chỉ vẽ mặt đường nhìn thấy trực tiếp, cắt theo chân bánh xe gần nhất | Diện tích còn 80–85% so với v0 (IoU v0–v1 trung bình 0,83). Bỏ phần dưới taxi f8–19, dưới xe máy và ô tô phía trước. |
| c02 | `drivable` f0–19 | **CR-03**, như trên; không vẽ xuyên qua khối xe máy | Diện tích còn 65–73% (IoU trung bình 0,70). Bỏ phần dưới ô tô trắng bên trái, xe bán tải, các xe máy. |
| c01 | `traffic_sign` biển 4,75 m, f0–19 | Soát lại box khi làm Round 2: box v0 lệch khỏi biển | IoU v0–v1 thấp nhất 0,29 (f19), lệch cạnh tối đa 23,7 px. 7 frame có IoU < 0,7: f0, f4–7, f18–19. |
| c02 | `traffic_sign` bảng `indication`, f0–17 | Như trên | IoU thấp nhất 0,44 (f17), lệch cạnh tối đa 23,5 px. 11 frame có IoU < 0,7: f0, f4–7, f11–14, f16–17. |

### Chi tiết

- **Cách vẽ `drivable` v1** (`drivable.visible_profiles`):
  - Mỗi cột ảnh đi từ đáy lên qua mặt đường (mặt nạ Mask2Former) và dừng ở xe hoặc người đầu tiên gặp. Khe không phải đường ≤ 16 px ngay dưới xe (bóng, gầm) được tính là chân xe.
  - Khe hẹp < 41 px giữa 2 xe bị lấp lại. Đây là các "mảnh đường vụn" lọt qua khe mà CR-03 bảo không vẽ.
  - Kết quả vẫn là 1 polygon liên thông và không vượt qua vỉa hè hay bó vỉa.
  - Làm mượt theo thời gian 1-2-1, nhưng không vẽ đè lên xe ở chính frame đó.
- **Lỗi box biển ở Round 1:**
  - Box v0 được làm mượt bằng đa thức bậc 2 theo thời gian. Biển tăng tốc trên ảnh khi xe tới gần, nên đa thức kéo box lệch, nặng nhất ở đầu và cuối đoạn.
  - v1 lấy vùng màu của biển ở từng frame (vành đỏ cho biển 4,75 m, nền xanh cho bảng chỉ dẫn) quanh vị trí dự đoán, rồi trung bình 1-2-1.
  - Đã soát từng frame trên ảnh phóng to.
  - Ở c01 f19, biển bị cắt ở mép trên ảnh, nên box cũng dừng ở y = 0.

## 2. Đã kiểm, không phải sửa
- **Đèn (CR-01, CR-02)**, 6 track ở c01 và 2 track ở c02:
  - Mọi bảng đếm ngược đều chung vỏ hộp với cụm đèn, nên box ôm cả cụm là đúng v1. Không có bảng đếm nào bị tách thành đèn riêng.
  - Không có box lồng nhau (`NESTED_BOX`): không cặp box nào giao nhau ở bất kỳ frame nào.
  - Không gán đèn quay lưng hay quay ngang.
  - Màu không đổi trong 4 s, nên không phát sinh flicker.
- **Box đèn:** đã soát từng frame trên ảnh phóng to; ôm cụm, lệch ≤ 3 px.
- **`lane`, `crosswalk`:** v1 không đổi quy tắc ở 2 clip này (vạch sơn thật; `crosswalk` là 1 polygon bao cả cụm vạch). Giữ nguyên.
- **Biển phụ (`supplementary`):** c01 và c02 không có biển phụ.

## 3. Tự kiểm (`selfqc.py`)
- Không có flicker. Không có box < 12 px.
- `drivable` v1 và 2 track biển mới không bị cờ "giật > 10 px".
- Các cờ còn lại giống hệt Round 1 và đều là chuyển động thật:
  - `crosswalk` c01 trôi xuống rồi bị cắt ở đáy ảnh;
  - đèn cột trái c01 ra khỏi khung;
  - đèn phải c02 tăng tốc khi lại gần camera.
