# Annotation Round 1 của Long

| Clip | File | Track | AutoQC |
|---|---|---:|---|
| c01 | [teamQ_c01_long_assisted.xml](long_overlap_review/teamQ_c01_long_assisted.xml) | 4 | PASS |
| c02 | [teamQ_c02_long_assisted.xml](long_overlap_review/teamQ_c02_long_assisted.xml) | 4 | PASS |
| c03 | [teamQ_c03_long.xml](v0/teamQ_c03_long.xml) | 8 | WARNING |
| c04 | [teamQ_c04_long.xml](v0/teamQ_c04_long.xml) | 5 | PASS |

- c01 và c02 là bản hỗ trợ AI, tách khỏi bộ dùng để đo IAA độc lập. c01 được bổ sung polygon vạch qua đường. c02 được gộp lại track đèn bên phải theo hình ảnh đã đối chiếu.
- c03 và c04 dùng nhãn gợi ý của nhóm làm đầu vào, sau đó rà các frame có dấu hiệu lỗi. Đã bỏ nhãn đếm ngược/đèn ngang ở c03, bỏ box trên dây đeo và vùng ngoài taxonomy, nối lại đèn phía trên ở c04, bỏ polygon nhận nhầm hàng rào và polyline bám mép vỉa hè.
- Bốn XML qua kiểm tra cục bộ về cú pháp, kích thước, thứ tự frame, lớp, hình học và ID. Độ đầy đủ ngữ nghĩa chưa được đánh giá trên từng frame. Các nhãn bị che hoặc phần tử nhỏ vẫn có thể bị bỏ sót.
