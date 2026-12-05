# Round 1: Phạm Tiến Phát (2A202603063)

- **Clip:** c01, c02 (overlap, gán độc lập, không xem bản của người khác); c05, c06 (clip riêng).
- **Guideline:** `guideline_v0.md`; nhãn: `labels.json`.
- **File export (CVAT for video 1.1):** `teamQ_c01_phat.xml`, `teamQ_c02_phat.xml`, `teamQ_c05_phat.xml`, `teamQ_c06_phat.xml`.
- **Điểm xuất phát:**
  - c01, c02: pre-label **vòng 1** (chỉ đèn), giống Hưng: `prelabel_eval/teamQ_c0{1,2}_prelabel_v1.xml`.
  - c05, c06: pre-label **vòng 2**: `prelabel_eval/teamQ_c0{5,6}_phat_base.xml`.
- **Cách gán:**
  - Vẽ keyframe theo số đo trên ảnh lưới (`code/assist/fgrid.py`).
  - Bám vạch sơn, bám cụm đèn theo màu, polygon `drivable` từ mặt nạ Mask2Former (`code/assist/`).
  - Soát từng frame bằng `code/assist/render.py`.
  - Kiểm QCV-22/23 và quy tắc 3 bằng `code/assist/selfqc.py`.
  - `code/assist/build_cXX.py` tạo lại đúng từng px các file export ở trên.

## 1. Tóm tắt

| Clip | `drivable` | `lane` | `crosswalk` | `traffic_light` | `traffic_sign` | Pre-label: giữ / sửa / xoá / bỏ sót |
|---|---:|---:|---:|---:|---:|---|
| c01 | 1 | 1 | 1 (f0–8) | 6 | 1 | 0 / 8 / 1 / 4 (vòng 1) |
| c02 | 1 | 1 | 0 | 2 | 1 | 0 / 2 / 7 / 3 (vòng 1) |
| c05 | 1 | 5 | 0 | 0 | 1 | 0 / 5 / 3 / 3 (vòng 2) |
| c06 | 1 | 3 | 0 | 0 | 0 | 0 / 4 / 0 / 0 (vòng 2) |

Chi tiết từng track: `prelabel_eval/acceptance_c01_v1.md`, `_c02_v1.md`, `_c05_v2.md`, `_c06_v2.md`.

## 2. Danh sách track đã sửa

### c01: giao lộ đêm dưới gầm cầu vượt
- **Đèn** (box = cả cụm: thân đèn + bảng đếm ngược gắn liền; màu không đổi trong 4 s):
  - đèn cột trái `red`, f0–2: box nới lên để gồm bảng đếm ngược (model chỉ ôm thân đèn ở f0).
  - cụm đỏ giữa `red`, f0–19: model đứt ID ở f11 → f15, gộp lại thành 1 track; box gồm cả số đếm (52 → 51).
  - cụm xanh giữa `green`, f0–19: model chỉ bắt ở f6 và f16–19; nối thành 1 track.
  - 2 cụm đỏ xa bên trái `red`, f0–19: model bắt từ f7; box gồm bóng đèn + số đếm.
  - đèn xanh góc phải `green`, f0–12 (ra khỏi khung ở f13): model chỉ bắt ở f6.
  - xoá: 1 box ở f2 (đèn quay ngang trên cột trái, không thấy mặt đèn).
- **Vẽ thêm (vòng 1 không có):**
  - `drivable` f0–19;
  - `crosswalk` f0–8;
  - vạch đứt trắng f4–19 (f15–19 rất mờ: đoạn thẳng, chỉ phần thấy được);
  - biển hạn chế chiều cao 4,75 m `prohibition` f0–19.
- **Không gán:**
  - màn LED xanh bên trái (quảng cáo);
  - tờ dán dưới dầm cầu;
  - cặp biển xa "cấm đi ngược chiều" + R.302 (~12×11 px, dưới ngưỡng 12×12).

### c02: giao lộ ngày, xe máy dày đặc
- **Đèn** (đều `green` suốt clip):
  - đèn cột trái f0–19: box ôm cả số đếm + thân đèn (model chỉ ôm một phần, IoU thấp nhất 0,36).
  - đèn cột phải f0–19: model bắt từ f4; thêm f0–3. Số đếm (32 → 28) model tách thành 1 "đèn" riêng ở f12–16; gộp vào cụm.
  - xoá 7 track: đầu đèn trên giá trái (quay ngang, f0), các box 1 frame (f2, f4, f6, f11–12), số đếm tách riêng.
- **Vẽ thêm:**
  - `drivable` f0–19;
  - vạch đứt trắng đã mờ bên phải f3–19 (f0–2 bị xe máy che, f9–12 vẫn thấy giữa các xe);
  - bảng xanh nhiều chữ trên cột sơn đỏ-trắng bên phải `indication` f0–17.
- **Không gán:**
  - bảng xanh "BẢO HIỂM…" giữa ảnh (quảng cáo);
  - cặp biển tròn xa (~12×11 px);
  - đèn trên giá ngang xa (cao ~7 px);
  - đèn người đi bộ.

### c05: đường trên cao, ban ngày
- **Vạch** (đều trắng):
  - liền trái: sửa hình;
  - liền phải: model đứt thành 2 track (f0–17, f17–19), gộp lại;
  - **thêm** vạch đứt sát vạch liền phải (vạch đôi), vạch đứt chia 2 làn bên phải, vạch liền mép sát dải phân cách phải;
  - **xoá** 2 "vạch đứt" bên trái (thực ra là bóng hàng rào) và 1 đoạn trùng vạch liền trái.
- **`drivable`:** vẽ lại từ vạch liền trái tới vạch mép phải, gồm cả làn bên phải và phần dưới xe.
- **Biển "ĐI CHẬM"** (tam giác): `prohibition` → `warning`; model dừng ở f16, kéo tới f19; box ôm sát (bỏ phần cột sơn đỏ-trắng ở f5, f7).
- **Không gán:** bảng quảng cáo xanh giữa ảnh.

### c06: cao tốc, camera hành trình
- 3 vạch trắng (liền / đứt / liền): bám lại tâm vạch (model lệch tối đa 4,9–10,2 px); vạch đứt kéo đủ dài mọi frame (model lúc dài lúc cụt).
- `drivable`: vẽ lại giữa 2 vạch biên, đáy y = 529. Bỏ mảnh vụn trên lề khẩn cấp; không vẽ vào vùng capo / chữ VIETMAP.
- Cột trắng-đỏ bên phải là cọc tiêu, không phải biển.

## 3. Kết quả tự kiểm (`selfqc.py`)
- Không có flicker thuộc tính (QCV-22). Không có box < 12 px.
- Cờ "giật > 10 px" (QCV-23) còn lại đều là chuyển động thật, đã soát bằng mắt:
  - `crosswalk` c01 trôi xuống nhanh dần rồi bị cắt ở đáy ảnh;
  - đèn cột trái c01 ra khỏi khung;
  - đèn phải c02 và biển c05 tăng tốc trên ảnh khi lại gần camera.

## 4. Chỗ guideline v0 chưa rõ: cách mình đã chọn (để so ở Task 4, đưa vào Task 5)
1. **EC-02 `drivable` có trùm dưới xe không?** Mình chọn **trùm**, theo câu "bao toàn bộ mặt đường": polygon theo mép đường, biên xa sau xe nội suy. `crosswalk` cũng lấy bao lồi, phủ dưới xe.
2. **Box đèn có gồm bảng đếm ngược không?** (liên quan EC-03) Mình chọn **gồm**, theo câu "ôm sát cụm đèn tín hiệu".
3. **Biển / đèn sát ngưỡng 12×12 px** (cặp biển xa ở c01, c02 chỉ ~12×11): mình **không gán** theo quy tắc 3. Người khác có thể gán: dễ lệch F1.
4. **Bảng xanh hình chữ nhật không phải biển QCVN 41** (quảng cáo "BẢO HIỂM…" c02, bảng giữa ảnh c05, tờ dán dưới cầu c01): **không gán**. Bảng thông tin nhiều chữ trên cột sơn đỏ-trắng (c02): **gán `indication`**, chưa chắc.
5. **Vạch đôi liền + đứt** (c05): gán **2 polyline** riêng.
6. **Vạch bị xe che một phần nhiều frame** (vạch mép phải c05 sau taxi): giữ track, không bật `occluded`. Guideline chỉ nói trường hợp bị che toàn phần ≤ 3 frame.
7. **Đèn cho người đi bộ** (c02): không gán vì không điều khiển xe; guideline chưa nói.
