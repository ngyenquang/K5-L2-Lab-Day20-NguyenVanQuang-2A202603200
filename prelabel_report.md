# Báo cáo pre-label (Task 2)

- **Người phụ trách:** Phạm Tiến Phát (2A202603063), AI Pre-label Engineer
- **Guideline áp dụng:** `guideline_v0.md`, bộ nhãn `labels.json` (5 lớp: `lane`, `drivable`, `traffic_light`, `traffic_sign`, `crosswalk`)
- **Code:** `code/prelabel.py` (pipeline chính), `code/road_seg.py` (YOLOP → drivable/lane), `code/m2f_seg.py` (Mask2Former → crosswalk/biển), `code/attr_guess.py` (đoán thuộc tính), `code/prelabel_acceptance.py` (đếm giữ / sửa / xoá / bỏ sót), `code/cvat_xml.py`; công cụ hỗ trợ gán Round 1: `code/assist/`; môi trường: `code/requirements.txt`

**Tóm tắt.** Làm 2 vòng:
- **Vòng 1** chỉ dùng YOLO (COCO) cho đèn và biển. Review trên CVAT (c03): 38% track giữ nguyên, 62% phải sửa, 0% xoá; bỏ sót cả biển Việt Nam và 3/5 lớp.
- **Vòng 2** thêm YOLOP và Mask2Former để phủ **đủ 5 lớp**, và sửa từng lỗi tìm được ở vòng 1 (bảng mục 2.1).
- **Đo vòng 2 trên bản Round 1** (mục 3):
  - c03 (Long): 12 track, giữ 8 (67%), xoá 4, không bỏ sót; ID switch 0.
  - c05, c06 (Phát): 12 track, giữ 0, sửa 9, xoá 3, bỏ sót 3 vạch. Không còn bỏ sót cả lớp. Phần sửa chủ yếu là chỉnh hình vạch/vùng lái và các vạch đặc thù (vạch đôi, vạch thoải).

## 1. Vòng 1: YOLO26m cho đèn và biển

### 1.1 Cách làm
- YOLO26m (Ultralytics, học trên COCO): lớp `traffic light` → `traffic_light`, `stop sign` → `traffic_sign`. Chạy CPU (máy không có GPU). Giấy phép AGPL-3.0.
- Bỏ box nhỏ hơn **12×12 px** (guideline v0, quy tắc 3).
- Nối box thành track: IoU ≥ 0,3 **hoặc** tâm cách ≤ 1,5 lần chiều cao box mỗi frame, cho mất tối đa 2 frame.
  - Đèn ở xa chỉ 15–25 px; ở 5 fps xe rẽ làm box dịch xa hơn kích thước của nó, nên chỉ dùng IoU thì gần như frame nào cũng đứt track.
  - Thêm điều kiện khoảng cách tâm giảm số track c02 từ **43 → 9**, c01 từ **21 → 9**, với cùng số box.

### 1.2 Đánh giá trên CVAT: c03
Import `teamQ_c03_prelabel.xml` (vòng 1) vào task `teamQ_c03_prelabel_test` → export ngay (`prelabel_eval/teamQ_c03_prelabel_test_base.xml`) → review, sửa theo guideline v0 → export (`..._test_fixed.xml`) → `prelabel_acceptance.py`. Chi tiết từng track: `prelabel_eval/acceptance_c03_v1.md`.

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---|---|---|---|---|
| 10 track đầu | 10 | 4 (40%) | 6 (60%) | 0 (0%) | — |
| Toàn clip c03 | 13 | 5 (38%) | 8 (62%) | 0 (0%) | 2 |

- **ID switch của model trước khi sửa: 2.**
  - 1 lần **đứt ID**: biển cột trái bị tách thành 2 track (f2–5, f9–12).
  - 1 lần **gộp nhầm 2 vật vào 1 ID** (QCV-21): track đèn #5 trôi từ một đèn (f1) sang đèn bên cạnh (f19).
- **7/8 track phải sửa là do thuộc tính**: model không cho màu đèn, CVAT điền mặc định `off`.
- Bỏ sót 2 biển (`traffic_sign`). Task thử chỉ review lớp box; model vòng 1 không có `lane`, `drivable`, `crosswalk`.

### 1.3 Lỗi tìm được ở vòng 1
1. **Biển Việt Nam gần như không được phát hiện** (COCO chỉ có biển STOP): c03 bỏ sót biển cấm rẽ phải; c04 biển chỉ dẫn lớn "Đinh Tiên Hoàng"; c08 biển cảnh báo tam giác.
2. **Biển bắt được thì sai loại**: c08 biển cấm đi ngược chiều thành `stop sign`; c03 bắt cả **mặt sau biển** trên cột trái.
3. **Box cho cả đèn không quay về xe mình** (mặt sau, mặt bên cụm đèn trên giá ngang c03). Guideline v0: chỉ gán đèn đúng hướng lưu thông.
4. **Màu đèn nhấp nháy khi người sửa từng frame**: đèn LED và đồng hồ đếm ngược trông tối 1–3 frame (camera, lúc đổi số), dễ bị gán `off` sai (QCV-22).
5. **Keyframe ở mọi frame**: đổi `color` ở một frame chỉ đổi frame đó, sửa rất tốn công.
6. **Không có `lane`, `drivable`, `crosswalk`**: 100% bỏ sót; c05–c10 gần như không có box nào.

## 2. Vòng 2: đủ 5 lớp

### 2.1 Lỗi vòng 1 → cách sửa ở vòng 2

| Lỗi vòng 1 | Vòng 2 |
|---|---|
| 6. Thiếu `drivable`, `lane` | **YOLOP** (ONNX, học trên BDD100K): mặt nạ vùng lái → 1 polygon (≤ 40 đỉnh); mặt nạ vạch → polyline theo tâm vạch, nối các đoạn của vạch đứt |
| 6. Thiếu `crosswalk` | **Mask2Former Swin-L Mapillary Vistas**, lớp "Lane Marking - Crosswalk": gom các sọc thành 1 polygon (guideline: không tách từng sọc) |
| 1. Bỏ sót biển Việt Nam | Thêm box từ Mask2Former "Traffic Sign (Front)"; tách 2 biển dính nhau trên cùng cột |
| 2. Mặt sau biển | Bỏ box rơi vào "Traffic Sign (Back)" |
| 2. Sai nhóm biển | Đoán `group` theo màu và hình (QCVN 41): viền đỏ → `prohibition`; tam giác vàng → `warning`; tròn nền xanh → `mandatory`; vuông/chữ nhật nền xanh → `indication`. Bỏ biển có đáy ở 20% dưới khung hình (tấm phản quang trên dải phân cách) |
| 3. Đèn không quay về xe | Bỏ track đèn **không frame nào thấy bóng sáng**: bỏ 9 track (c02: 3, c03: 5, c05: 1) |
| 4. Màu đèn nhấp nháy | Đoán `color` từ ảnh (ngưỡng sáng tương đối vì camera tự chỉnh phơi sáng). Chỉ đổi màu khi màu mới giữ ≥ 3 frame; chuyển sang `off` cần tối liên tục ≥ 6 frame |
| 5. Keyframe mọi frame | Box chỉ đặt keyframe khi nội suy tuyến tính lệch > 3 px hoặc khi đổi màu |
| (mới) Mép vỉa hè bị coi là vạch | YOLOP (BDD) tính mép đường là vạch. Chỉ giữ chuỗi **sáng hơn mặt đường ở cả 2 bên** (vạch sơn là dải hẹp; vỉa hè, chân rào chỉ sáng 1 bên) và trùng "Lane Marking - General" của Mask2Former ≥ 30%. Kiểu (liền/đứt) và màu (trắng/vàng) đoán từ ảnh, cố định theo track |
| (mới) Vùng không gán ở đáy hình | Cắt mọi hình dưới y = 530 (c06: nắp capo, chữ VIETMAP, logo clideo.com) và y = 665 (c08: nắp capo), đo trên ảnh |
| (mới) Nhiễu | Bỏ track biển < 3 frame, đèn < 2 frame, vạch < 3 frame; gộp track vạch nối tiếp hoặc trùng chỗ |

Tốc độ CPU (Ryzen 7 5800U): Mask2Former ~16 s/frame (mặt nạ lưu cache `prelabel_cache/`, không commit); YOLO + YOLOP ~1 s/frame.

### 2.2 Kết quả vòng 2 trên 10 clip (số track, `prelabel/run_summary.txt`)

| Clip | `traffic_light` | `traffic_sign` | `drivable` | `lane` | `crosswalk` |
|---|---:|---:|---:|---:|---:|
| c01 | 5 | 4 | 1 | 1 | 1 |
| c02 | 4 | 2 | 1 | 1 | 0 |
| c03 | 5 | 6 | 0 | 0 | 1 |
| c04 | 4 | 3 | 1 | 2 | 0 |
| c05 | 0 | 1 | 1 | 6 | 0 |
| c06 | 0 | 0 | 1 | 3 | 0 |
| c07 | 0 | 0 | 1 | 4 | 0 |
| c08 | 0 | 3 | 1 | 0 | 0 |
| c09 | 0 | 1 | 1 | 0 | 0 |
| c10 | 0 | 1 | 1 | 7 | 0 |

Kiểm tra bằng mắt trên `prelabel/teamQ_cXX_preview.jpg`:
- **c06:** đúng 3 vạch × 20 frame (mép trái liền, giữa đứt, mép phải liền), không có hình nào trong vùng capo/chữ in.
- **c01:** polygon vạch qua đường bao đúng cụm sọc; biển hạn chế chiều cao trên cầu → `prohibition`.
- **c03:** đèn đỏ `red` suốt clip (kể cả lúc LED tối f12–14); biển cấm rẽ phải `prohibition`; 2 mặt sau biển trên cột trái không bị gán.
- **c08:** biển cấm đi ngược chiều `prohibition` và biển cảnh báo tam giác `warning`.

## 3. Đánh giá trên bản Round 1 đã sửa

### 3.1 c03 (Long, vòng 2)

Đối chiếu bản gốc pre-label vòng 2 (`prelabel_eval/teamQ_c03_prelabel_v2_base.xml`) với bản đã review/chỉnh sửa (`cvat_export/v0/teamQ_c03_long.xml`) bằng `code/prelabel_acceptance.py`:

- **Toàn bộ 5 lớp:**

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---:|---:|---:|---:|---:|
| 10 track đầu | 10 | 7 (70%) | 0 (0%) | 3 (30%) | — |
| Toàn clip c03 | 12 | 8 (67%) | 0 (0%) | 4 (33%) | 0 |

- **So trực tiếp với vòng 1 (`--labels traffic_light traffic_sign`):**

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---:|---:|---:|---:|---:|
| 10 track đầu (box) | 10 | 6 (60%) | 0 (0%) | 4 (40%) | — |
| Toàn clip c03 (box) | 11 | 7 (64%) | 0 (0%) | 4 (36%) | 0 |

- **ID switch của model trước khi sửa:** **0** (giảm từ 2 ở vòng 1 xuống 0).
- **4 track bị xoá khi review:** `#1` (`traffic_light`, f0–2), `#5` (`traffic_light`, f1–19: đèn ngang/đếm ngược), `#7` (`traffic_sign`, f3–9), `#9` (`traffic_sign`, f14–19: mặt sau/ngoài phạm vi). Tỷ lệ giữ nguyên tăng từ **38% (vòng 1) → 67% (vòng 2)**, và sửa thuộc tính giảm từ **62% → 0%**.

### 3.2 c05, c06 (vòng 2) và c01, c02 (vòng 1): bản Round 1 của Phát

So pre-label với bản Round 1 của Phát (`cvat_export/v0/teamQ_cXX_phat.xml`) bằng `prelabel_acceptance.py`.
- Pre-label c05, c06 là file export ngay sau khi import vòng 2 (`prelabel_eval/teamQ_c0{5,6}_phat_base.xml`).
- c01, c02 xuất phát từ vòng 1 (overlap, mục 5).
- Chi tiết từng track: `prelabel_eval/acceptance_cXX_vN.md`. Danh sách sửa và lý do: `cvat_export/v0/teamQ_phat_round1.md`.

| Clip | Pre-label | Track pre | Giữ | Sửa | Xoá | Bỏ sót | ID switch của model |
|---|---|---:|---:|---:|---:|---:|---|
| c05 | vòng 2 | 8 | 0 | 5 (62%) | 3 (38%) | 3 `lane` | 1 (đứt ID vạch liền phải) |
| c06 | vòng 2 | 4 | 0 | 4 (100%) | 0 | 0 | 0 |
| c01 | vòng 1 | 9 | 0 | 8 (89%) | 1 (11%) | 4 (`drivable`, `crosswalk`, `lane`, biển) | 2 (đứt ID đèn đỏ, đèn xanh giữa) |
| c02 | vòng 1 | 9 | 0 | 2 (22%) | 7 (78%) | 3 (`drivable`, `lane`, biển) | 0 |

Đọc kết quả:
- **Vòng 2 không còn bỏ sót cả lớp.**
  - c06: đủ 3 vạch và `drivable`, không thêm không xoá track nào. Chỉ phải chỉnh hình: vạch lệch tối đa 4,9–10,2 px so với tâm vạch sơn (ngưỡng "giữ" là 3 px); vạch đứt lúc dài lúc cụt.
  - Giữ = 0% vì ngưỡng giữ chặt (polygon IoU ≥ 0,9, polyline lệch ≤ 3 px), không phải vì pre-label sai lớp.
- **c05 cho thấy giới hạn trên cảnh Việt Nam:** 3/8 track phải xoá, bỏ sót 3/5 vạch (3 chỗ model bỏ sót, mục 3.3).
- **Vòng 1 trên overlap:** chỉ có đèn, nên thiếu hẳn 4 lớp.
  - c02: 7/9 track đèn phải xoá: đầu đèn quay ngang trên giá, box 1 frame, bảng đếm ngược bị tách thành "đèn" riêng.
  - c01: 8/9 track phải sửa vì box đèn bị đứt ID, bắt muộn (từ f6–f7 thay vì f0) và không gồm bảng đếm ngược.
- **Khác biệt giữa c03 và c05/c06:** c03 gần như chỉ có box (5 đèn, 6 biển, 1 `crosswalk`), còn c05, c06 chủ yếu là `lane` và `drivable`. Với `lane`, "giữ" đòi hỏi lệch ≤ 3 px ở mọi frame, khó đạt khi người gán bám lại tâm vạch sơn. Vì vậy tỷ lệ giữ của 2 nhóm clip không so trực tiếp được.

### 3.3 Ba chỗ model bỏ sót trên cảnh Việt Nam (đưa vào edge-case log)
1. **Vạch đôi liền + đứt sát nhau** (c05): YOLOP coi cặp vạch là 1 vạch liền nên mất vạch đứt bên cạnh. Ở đường Việt Nam, vạch đôi báo "được/không được lấn làn" theo từng phía.
2. **Vạch gần nằm ngang ở nhánh phải** (c05): vạch đứt chia làn và vạch mép sát dải phân cách, chạy thoải, bị xe che từng đoạn. Bước lọc "sáng hơn mặt đường ở cả 2 bên" dò theo hàng nên bỏ qua vạch thoải.
3. **Biển, bảng trên cột ở cảnh Việt Nam bị nhầm hoặc sót:**
   - c05 tam giác "ĐI CHẬM" bị đoán `prohibition` (đúng là `warning`);
   - track biển dừng ở f16 dù biển còn tới f19;
   - bảng quảng cáo xanh (c02 "BẢO HIỂM…") và tờ dán dưới dầm cầu (c01) bị gán là biển;
   - bảng thông tin trên cột sơn đỏ-trắng (c02) bị bỏ sót.

Thêm một lỗi dương tính giả: **bóng hàng rào thành "vạch đứt"** (c05, 2 track). Nắng xiên chiếu qua hàng rào lưới tạo dải sáng-tối đều như vạch đứt.

## 4. Hạn chế còn lại (ứng viên `edge_cases.csv` / form Task 5)
1. **Mặt sau biển trông như biển hiệu lệnh**: mặt sau sơn xanh/xám của biển tròn trên cột trái c03. Ở vòng 1 người review đã gán nhầm là biển (`mandatory`, `indication`). Guideline chưa nói gì về biển quay lưng; đề xuất: không gán.
2. **Đèn quay lưng / quay ngang**: guideline đã nói "chỉ gán đèn đúng hướng", nhưng ở vòng 1 người review vẫn giữ 2 track đèn mặt sau với màu `off`. Cần ví dụ minh hoạ trong guideline.
3. **Đèn LED / đồng hồ đếm ngược tối 1–3 frame**: đề xuất quy tắc "giữ màu frame trước; chỉ đổi khi màu mới giữ ≥ 3 frame". Đồng hồ đếm ngược có tính là `traffic_light` không? (EC-03 chưa chốt.)
4. **Vạch mờ (c10)**: YOLOP chỉ bắt được rời rạc nên vạch bị chia thành 7 track ngắn; người gán phải nối lại.
5. **Mép vỉa hè vẫn lọt ở vài chỗ** (c04 bên phải).
6. **c03 không có `drivable`**: mặt đường gần như bị xe máy che kín. Chưa rõ có cần vẽ các mảnh đường nhỏ giữa các xe không.
7. **Thiếu nhóm biển phụ**: `labels.json` chưa có giá trị cho biển phụ (QCVN 41, nhóm S). Đề xuất thêm `supplementary`.
8. **Bảng quảng cáo / bảng thông tin hình chữ nhật xanh** giống biển chỉ dẫn (c01, c02, c05): cần quy tắc "chỉ gán biển theo QCVN 41".
9. **Bóng hàng rào thành vạch đứt** (c05): cần soát vạch sát dải phân cách khi trời nắng.

## 5. Quyết định dùng pre-label cho Round 1
**Dùng pre-label vòng 2 cho các clip riêng** (c03–c10).

**Overlap c01, c02: phải cùng điểm xuất phát với người đã làm.**
- Hưng đã export Round 1 c01, c02 lúc 12:47 (commit `be3305f`), trước khi có vòng 2. File c01 của Hưng còn 1 track nguồn `file`, tức có import pre-label vòng 1 (chỉ đèn).
- Để đồng thuận không lệch do khác điểm xuất phát, Phát và Long gán c01, c02 từ **cùng pre-label vòng 1** như Hưng (`prelabel_eval/teamQ_c0{1,2}_prelabel_v1.xml`, commit `71ed864`), không import vòng 2.
- Cần Hưng xác nhận đã import vòng 1 cho cả c02 hay chỉ c01.
- Phát vẽ 4 lớp vòng 1 không có (`drivable`, `lane`, `crosswalk`, biển) bằng công cụ hỗ trợ trong `code/assist/`, rồi soát từng frame (cách làm: `cvat_export/v0/teamQ_phat_round1.md`). Hưng vẽ tay các lớp này. Khi đọc IAA overlap cần nhớ khác biệt đó.

**Lý do:**
1. Vòng 1 đã cho thấy box đèn gần như khớp (0% xoá); vòng 2 điền sẵn màu đèn đã khử nhấp nháy, nên phần sửa thuộc tính (7/8 track ở vòng 1) giảm.
2. Vòng 2 có sẵn `drivable` ở 9/10 clip và `lane` ở 7/10 clip: đây là 2 lớp vẽ tay tốn công nhất (polygon, polyline × 20 frame).

**Lưu ý cho người gán:** pre-label chỉ là điểm xuất phát. Phải kiểm từng track theo guideline v0, đặc biệt nhóm biển (đoán theo màu), vạch ở c04/c10, và mảnh vụn ở mép vùng lái.

## 6. Chạy lại
```
pip install -r code/requirements.txt      # torch CPU: --index-url https://download.pytorch.org/whl/cpu
# trọng số: yolo26m.pt (Ultralytics), yolop-640-640.onnx (github.com/hustvl/YOLOP/weights),
#           Mask2Former tự tải từ Hugging Face (facebook/mask2former-swin-large-mapillary-vistas-semantic)
python code/prelabel.py --yolo <yolo26m.pt> --yolop <yolop-640-640.onnx> --m2f

# Round 1 của Phát (cần frames/ và prelabel_cache/ của lệnh trên): tạo lại file để import CVAT
python code/assist/build_c05.py            # -> assist_out/teamQ_c05_phat_build.xml (c01, c02, c06 tương tự)
python code/assist/selfqc.py cvat_export/v0/teamQ_c05_phat.xml
python code/prelabel_acceptance.py --pre prelabel_eval/teamQ_c05_phat_base.xml --fixed cvat_export/v0/teamQ_c05_phat.xml
```
