# Pre-label cá nhân của Lê Việt Long

Các XML là nhãn gợi ý. Rà lại từng track và bổ sung đối tượng bị bỏ sót trên CVAT.

## Kết quả từng clip

| Clip | Frame | Lane | Drivable | Đèn | Biển | Crosswalk | Phạm vi |
|---|---:|---:|---:|---:|---:|---:|---|
| c01 | 20 | 1 | 1 | 5 | 4 | 1 | Thử nghiệm riêng, tách khỏi IAA |
| c02 | 20 | 1 | 1 | 4 | 2 | 0 | Thử nghiệm riêng, tách khỏi IAA |
| c03 | 20 | 0 | 0 | 5 | 6 | 1 | Gợi ý cho clip riêng |
| c04 | 20 | 2 | 1 | 4 | 3 | 0 | Gợi ý cho clip riêng |

## Việc cần rà và bổ sung

- c01, OpenCV lane: 63 ứng viên theo frame, 5 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c01, OpenCV crosswalk: 14 ứng viên theo frame, 2 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c02: bổ sung thủ công các lớp `crosswalk` nếu xuất hiện.
- c02, OpenCV lane: 10 ứng viên theo frame, 1 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c02, OpenCV crosswalk: 3 ứng viên theo frame, 0 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c03: bổ sung thủ công các lớp `lane`, `drivable` nếu xuất hiện.
- c03, OpenCV lane: 11 ứng viên theo frame, 1 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c03, OpenCV crosswalk: 0 ứng viên theo frame, 0 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c04: bổ sung thủ công các lớp `crosswalk` nếu xuất hiện.
- c04, OpenCV lane: 111 ứng viên theo frame, 12 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.
- c04, OpenCV crosswalk: 15 ứng viên theo frame, 1 track kéo dài ít nhất 4 frame, 0 track đưa vào XML.

## Nguồn và giới hạn

- Tái sử dụng XML nhóm đã kiểm cấu trúc. Các polygon/polyline có sẵn đến từ pipeline nhóm, gồm YOLOP và Mask2Former. Môi trường hiện tại chưa có trọng số YOLOP cục bộ được xác nhận, nên lớp `drivable` còn thiếu được chuyển sang gán thủ công.
- Bộ dò YOLO COCO dự phòng chỉ hỗ trợ `traffic light` và `stop sign`. Cần rà thêm biển Việt Nam và các thuộc tính trên CVAT.
- Các heuristic OpenCV chỉ ghi số ứng viên. Cần đối chiếu thủ công trước khi dùng chúng làm nhãn.
- Bản `c01` và `c02` dành cho thử nghiệm riêng. Giữ job đo IAA độc lập và giữ nguyên XML của từng người.
- AutoQC kiểm kỹ thuật và phát tín hiệu cần review. Chưa đo độ chính xác, tỷ lệ giữ/sửa/xoá hoặc IAA.
