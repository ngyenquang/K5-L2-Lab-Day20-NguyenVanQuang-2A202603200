pre: prelabel_eval/teamQ_c05_phat_base.xml
fixed: cvat_export/v0/teamQ_c05_phat.xml

| Phạm vi | Track pre | Giữ | Sửa | Xoá | Bỏ sót |
|---|---|---|---|---|---|
| 10 track đầu | 8 | 0 (0%) | 5 (62%) | 3 (38%) | — |
| Toàn clip | 8 | 0 (0%) | 5 (62%) | 3 (38%) | 3 |

ID switch của model trước khi sửa: 1 (1 lần đứt ID một vật, 0 lần gộp nhầm 2 vật vào 1 ID)
Bỏ sót theo lớp: {'lane': 3}

| # | Lớp | Frame | Kết quả | Ghép với | Lý do |
|---|---|---|---|---|---|
| 0 * | traffic_sign | f0-16 | edit | #6 | sửa hình (IoU thấp nhất 0.67); đổi vòng đời f0-16 -> f0-19; sửa thuộc tính |
| 1 * | drivable | f0-19 | edit | #0 | sửa hình (IoU thấp nhất 0.79) |
| 2 * | lane | f0-17 | edit | #2 | sửa hình (lệch tối đa 20.5 px); đổi vòng đời f0-17 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| 3 * | lane | f0-19 | edit | #1 | sửa hình (lệch tối đa 16.4 px) |
| 4 * | lane | f0-12 | delete |  | không còn trong bản sửa |
| 5 * | lane | f1-6 | delete |  | không còn trong bản sửa |
| 6 * | lane | f9-14 | delete |  | không còn trong bản sửa |
| 7 * | lane | f17-19 | edit | #2 | đổi vòng đời f17-19 -> f0-19; nối 2 mảnh thành 1 track (model đứt ID) |
| — | lane | f0-19 | missed | #3 | người vẽ thêm |
| — | lane | f0-19 | missed | #4 | người vẽ thêm |
| — | lane | f0-19 | missed | #5 | người vẽ thêm |

(* = nằm trong 10 track đầu, xếp theo frame xuất hiện)
