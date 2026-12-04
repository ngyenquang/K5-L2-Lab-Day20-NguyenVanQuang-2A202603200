pre: prelabel_eval/teamQ_c03_prelabel_test_base.xml
fixed: prelabel_eval/teamQ_c03_prelabel_test_fixed.xml

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---|---|---|---|---|
| 10 track đầu | 10 | 4 (40%) | 6 (60%) | 0 (0%) | — |
| Toàn clip | 13 | 5 (38%) | 8 (62%) | 0 (0%) | 2 |

ID switch của model trước khi sửa: 2 (1 lần đứt ID một vật, 1 lần gộp nhầm 2 vật vào 1 ID)
Bỏ sót theo lớp: {'traffic_sign': 2}

| # | Lớp | Frame | Kết quả | Ghép với | Lý do |
|---|---|---|---|---|---|
| 0 * | traffic_light | f0-19 | accept | #0 |  |
| 1 * | traffic_light | f0-19 | accept | #1 |  |
| 2 * | traffic_light | f0-19 | edit | #2 | sửa hình (IoU thấp nhất 0.61); sửa thuộc tính |
| 3 * | traffic_light | f0-3 | accept | #3 |  |
| 4 * | traffic_light | f0-2 | edit | #4 | sửa thuộc tính |
| 5 * | traffic_light | f1-19 | edit | #5, #14 | đổi vòng đời f1-19 -> f0-19; sửa thuộc tính; tách thành 2 track (model gộp 2 vật vào 1 ID) |
| 6 * | traffic_light | f2-4 | edit | #6 | sửa thuộc tính |
| 7 * | traffic_light | f2-2 | accept | #7 |  |
| 8 * | traffic_sign | f2-5 | edit | #12 | sửa hình (IoU thấp nhất 0.86); đổi vòng đời f2-5 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 9 * | traffic_sign | f9-12 | edit | #12 | đổi vòng đời f9-12 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 10 | traffic_light | f9-19 | accept | #8 |  |
| 11 | traffic_light | f13-13 | edit | #9 | sửa thuộc tính |
| 12 | traffic_light | f18-19 | edit | #10 | sửa thuộc tính |
| — | traffic_sign | f0-19 | missed | #11 | người vẽ thêm |
| — | traffic_sign | f0-19 | missed | #13 | người vẽ thêm |

(* = nằm trong 10 track đầu, xếp theo frame xuất hiện)
