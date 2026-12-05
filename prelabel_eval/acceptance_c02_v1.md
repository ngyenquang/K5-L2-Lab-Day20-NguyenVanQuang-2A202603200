pre: prelabel_eval/teamQ_c02_prelabel_v1.xml
fixed: cvat_export/v0/teamQ_c02_phat.xml
(pre không có thuộc tính -> KHÔNG so thuộc tính; nên dùng file export ngay sau khi import)

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---|---|---|---|---|
| 10 track đầu | 9 | 0 (0%) | 2 (22%) | 7 (78%) | — |
| Toàn clip | 9 | 0 (0%) | 2 (22%) | 7 (78%) | 3 |

ID switch của model trước khi sửa: 0 (0 lần đứt ID một vật, 0 lần gộp nhầm 2 vật vào 1 ID)
Bỏ sót theo lớp: {'drivable': 1, 'lane': 1, 'traffic_sign': 1}

| # | Lớp | Frame | Kết quả | Ghép với | Lý do |
|---|---|---|---|---|---|
| 0 * | traffic_light | f0-0 | delete |  | không còn trong bản sửa |
| 1 * | traffic_light | f0-0 | delete |  | không còn trong bản sửa |
| 2 * | traffic_light | f0-19 | edit | #2 | sửa hình (IoU thấp nhất 0.36) |
| 3 * | traffic_light | f2-2 | delete |  | không còn trong bản sửa |
| 4 * | traffic_light | f4-19 | edit | #3 | sửa hình (IoU thấp nhất 0.46); đổi vòng đời f4-19 -> f0-19 |
| 5 * | traffic_light | f4-4 | delete |  | không còn trong bản sửa |
| 6 * | traffic_light | f6-6 | delete |  | không còn trong bản sửa |
| 7 * | traffic_light | f11-12 | delete |  | không còn trong bản sửa |
| 8 * | traffic_light | f12-16 | delete |  | không còn trong bản sửa |
| — | drivable | f0-19 | missed | #0 | người vẽ thêm |
| — | lane | f3-19 | missed | #1 | người vẽ thêm |
| — | traffic_sign | f0-17 | missed | #4 | người vẽ thêm |

(* = nằm trong 10 track đầu, xếp theo frame xuất hiện)
