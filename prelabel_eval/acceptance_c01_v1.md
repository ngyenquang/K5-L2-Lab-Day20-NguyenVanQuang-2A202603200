pre: prelabel_eval/teamQ_c01_prelabel_v1.xml
fixed: cvat_export/v0/teamQ_c01_phat.xml
(pre không có thuộc tính -> KHÔNG so thuộc tính; nên dùng file export ngay sau khi import)

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---|---|---|---|---|
| 10 track đầu | 9 | 0 (0%) | 8 (89%) | 1 (11%) | — |
| Toàn clip | 9 | 0 (0%) | 8 (89%) | 1 (11%) | 4 |

ID switch của model trước khi sửa: 2 (2 lần đứt ID một vật, 0 lần gộp nhầm 2 vật vào 1 ID)
Bỏ sót theo lớp: {'drivable': 1, 'crosswalk': 1, 'lane': 1, 'traffic_sign': 1}

| # | Lớp | Frame | Kết quả | Ghép với | Lý do |
|---|---|---|---|---|---|
| 0 * | traffic_light | f0-2 | edit | #3 | sửa hình (IoU thấp nhất 0.58) |
| 1 * | traffic_light | f0-11 | edit | #4 | sửa hình (IoU thấp nhất 0.58); đổi vòng đời f0-11 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 2 * | traffic_light | f2-2 | delete |  | không còn trong bản sửa |
| 3 * | traffic_light | f6-6 | edit | #8 | sửa hình (IoU thấp nhất 0.69); đổi vòng đời f6-6 -> f0-12 |
| 4 * | traffic_light | f6-6 | edit | #5 | sửa hình (IoU thấp nhất 0.58); đổi vòng đời f6-6 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 5 * | traffic_light | f7-19 | edit | #6 | sửa hình (IoU thấp nhất 0.00); đổi vòng đời f7-19 -> f0-19 |
| 6 * | traffic_light | f7-19 | edit | #7 | sửa hình (IoU thấp nhất 0.00); đổi vòng đời f7-19 -> f0-19 |
| 7 * | traffic_light | f15-15 | edit | #4 | sửa hình (IoU thấp nhất 0.78); đổi vòng đời f15-15 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 8 * | traffic_light | f16-19 | edit | #5 | sửa hình (IoU thấp nhất 0.26); đổi vòng đời f16-19 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| — | drivable | f0-19 | missed | #0 | người vẽ thêm |
| — | crosswalk | f0-8 | missed | #1 | người vẽ thêm |
| — | lane | f4-19 | missed | #2 | người vẽ thêm |
| — | traffic_sign | f0-19 | missed | #9 | người vẽ thêm |

(* = nằm trong 10 track đầu, xếp theo frame xuất hiện)
