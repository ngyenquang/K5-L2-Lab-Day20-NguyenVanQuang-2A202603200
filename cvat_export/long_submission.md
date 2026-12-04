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

## Bản overlap dựng lại từ ảnh gốc theo guideline v0

| Clip | File | Track | AutoQC |
|---|---|---:|---|
| c01 | [teamQ_c01_long_v0_visual.xml](long_overlap_review/teamQ_c01_long_v0_visual.xml) | 6 | PASS |
| c02 | [teamQ_c02_long_v0_visual.xml](long_overlap_review/teamQ_c02_long_v0_visual.xml) | 5 | PASS |

- Codex vẽ lại keyframe từ JPEG gốc và nội suy giữa các keyframe. Khi dựng hai XML này, nguồn hình học là ảnh gốc. Hai tập kết quả của người gán khác và XML pre-label được giữ nguyên.
- `c01` có đèn, biển hạn chế chiều cao, vùng xe chạy và vạch qua đường. `c02` có đèn, biển chỉ dẫn, vạch làn và vùng xe chạy. Hình học theo frame giữa các keyframe là ước lượng nội suy. Các phần tử quá nhỏ hoặc không đủ rõ có thể còn thiếu.
- Bản này ghi rõ có trợ giúp của AI và nằm ngoài `v0/`. Cần xác nhận quy định IAA của nhóm trước khi đưa vào tập đo chính thức. Tại thời điểm kiểm tra, trong repo chỉ thấy hai bản overlap v0 của Hưng, còn thiếu bản của Phát.
- Guideline v1 và `changelog.md` vẫn ghi `CR-01` đến `CR-03` chờ Coach duyệt. Round 2 chính thức cần kết quả duyệt và phân vai mới của nhóm.
