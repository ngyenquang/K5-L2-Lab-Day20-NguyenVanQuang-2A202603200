Hãy tạo file `TEAM_TASKS.md` tại thư mục gốc của repository, dùng để quản lý phân công nhiệm vụ và theo dõi tiến độ nhóm 5 thành viên trong Lab Day 20 – Xưởng nhãn video Road/SVM của chương trình AI20K K5 L2–L3.

## 1. Tổng quan dự án

- Thu thập 10 video giao thông Việt Nam từ nguồn hợp lệ.
- Mỗi video lấy một đoạn liên tục 4 giây, trích xuất 5 FPS, tương đương 20 frame.
- Tổng cộng 200 frame, chiều rộng ảnh 1280 px.
- Sử dụng CVAT Online của lớp để gán nhãn.
- Chọn 4–5 class thuộc Road Elements.
- Thực hiện pre-label, annotation, IAA, calibration, QC và Dataset Release.

## 2. Phân công thành viên

### Thành viên 1 – Lê Việt Long (Data Lead + Annotator)

- [ ] Thu thập và tải 10 video hợp lệ.
- [ ] Kiểm tra nguồn, giấy phép và chất lượng video.
- [ ] Đảm bảo đủ các loại cảnh theo yêu cầu đề bài.
- [ ] Xây dựng tool Python kết hợp FFmpeg để trích xuất frame.
- [ ] Kiểm tra số lượng, kích thước và ảnh trùng lặp.
- [ ] Tạo `sources.csv`.
- [ ] Tạo `contact_sheet.jpg`.
- [ ] Tạo Project và Task trên CVAT Online của lớp.
- [ ] Bàn giao dữ liệu cho các thành viên.
- [ ] Thực hiện gán nhãn clip được phân công.

Đầu ra:

- `sources.csv`
- `frames/`
- `contact_sheet.jpg`
- `scripts/extract_frames.py`
- `scripts/validate_frames.py`
- `scripts/contact_sheet.py`

### Thành viên 2 – PHẠM TIẾN PHÁT (AI Pre-label Engineer + Annotator)

**Mã sinh viên** 2A202603063

- [ ] Tìm hiểu và lựa chọn model pre-label phù hợp với taxonomy.
- [ ] Chuẩn bị môi trường inference.
- [ ] Chạy thử model trên ít nhất một clip.
- [ ] Chuyển đổi kết quả sang định dạng CVAT phù hợp.
- [ ] Import pre-label vào CVAT.
- [ ] Thống kê số nhãn giữ nguyên, chỉnh sửa, xóa và bỏ sót.
- [ ] Phân tích ít nhất 3 trường hợp model bỏ sót.
- [ ] Thực hiện gán nhãn clip được phân công.

Đầu ra:

- Kết quả pre-label.
- Script inference và chuyển đổi định dạng nếu cần.
- `prelabel_report.md`.

### Thành viên 3 – Phạm Hữu Hưng (IAA Engineer + Annotator)

**Mã sinh viên** 2A202603087

- [ ] Chuẩn bị công cụ đo Inter-Annotator Agreement.
- [ ] Thực hiện gán nhãn clip được phân công.
- [ ] Thu thập file export CVAT của các annotator.
- [ ] Tính F1-score.
- [ ] Tính Cohen's Kappa.
- [ ] Kiểm tra ID switch.
- [ ] Kiểm tra Flicker.
- [ ] Tổng hợp các trường hợp bất đồng.
- [ ] Đo đồng thuận trước và sau khi cập nhật guideline.
- [ ] So sánh kết quả IAA v0 và v1.

Đầu ra:

- `iaa_report.md`.
- Kết quả đo đồng thuận v0 và v1.
- Bảng tổng hợp bất đồng.

### Thành viên 4 – NGUYỄN THÀNH TÀI (Guideline Owner)

**Mã sinh viên** 2A202603038

- [ ] Thống nhất 4–5 class với cả nhóm.
- [ ] Xây dựng guideline v0.
- [ ] Quy định cách gán nhãn, thuộc tính, occlusion và tracking.
- [ ] Xác định các vùng không gán nhãn.
- [ ] Tổng hợp ít nhất 5 edge case.
- [ ] Chuẩn bị ít nhất 3 form đề xuất sửa guideline.
- [ ] Cập nhật guideline v1 sau khi được coach duyệt.
- [ ] Ghi lại lịch sử thay đổi và mã form tương ứng.
- [ ] Gán nhãn clip riêng được phân công.

Đầu ra:

- `guideline_v0.pdf`
- `guideline_v1.pdf`
- `edge_cases.csv`
- `changelog.md`

### Thành viên 5 – NGUYỄN VĂN QUANG (QC Reviewer)

**Mã sinh viên** 2A202603200

- [ ] Xây dựng checklist kiểm tra chất lượng nhãn.
- [ ] Kiểm tra bounding box, polygon và polyline.
- [ ] Kiểm tra ID switch, Flicker và vòng đời track.
- [ ] Phối hợp với các annotator xử lý bất đồng.
- [ ] Chốt team-gold cho 2 overlap clip.
- [ ] Kiểm tra tối thiểu 60 nhãn theo Phiếu QC 2.
- [ ] Kiểm tra nguồn dữ liệu và quyền riêng tư.
- [ ] Tổng hợp tỷ lệ lỗi.
- [ ] Đề xuất quyết định Release / Hold / Rework.
- [ ] Tổng hợp báo cáo và slide trình bày.
- [ ] Gán nhãn clip riêng được phân công.

Đầu ra:

- `qc2_sheet.csv`
- `decision.md`
- Team-gold annotations.
- `present.pdf`

## 3. Phân chia clip

Tạo bảng phân công như sau:

| Thành viên       | Overlap clip | Clip riêng | Tổng frame |
| ---------------- | ------------ | ---------- | ---------: |
| Lê Việt Long     | c01, c02     | c03, c04   |         80 |
| PHẠM TIẾN PHÁT   | c01, c02     | c05, c06   |         80 |
| Phạm Hữu Hưng    | c01, c02     | c07, c08   |         80 |
| NGUYỄN THÀNH TÀI | Không        | c09        |         20 |
| NGUYỄN VĂN QUANG | Không        | c10        |         20 |

Trong đó:

- c01: Giao lộ có đèn giao thông, cảnh khó.
- c02: Vạch mờ hoặc bị xe máy che khuất.
- c01 và c02 là overlap clip.
- Các annotator phải gán overlap clip độc lập.
- Round 2 phải đổi vai theo yêu cầu của Lab Day 20.

## 4. Quy trình phối hợp

Tạo sơ đồ Mermaid thể hiện luồng:

Data Collection → Data Preprocessing → Guideline v0 → AI Pre-label → Annotation Round 1 → IAA v0 → Edge Case Review → Guideline v1 → Annotation Round 2 → IAA v1 → QC → Release / Hold / Rework.

Thể hiện rõ thành viên chịu trách nhiệm ở mỗi bước.

## 5. Quản lý tiến độ

Tạo bảng theo dõi tiến độ gồm các cột:

- Task ID.
- Tên nhiệm vụ.
- Người phụ trách.
- Công việc phụ thuộc.
- Deadline.
- Trạng thái.
- Sản phẩm đầu ra.
- Ghi chú.

Quy định trạng thái:

- TODO: Chưa thực hiện.
- IN PROGRESS: Đang thực hiện.
- BLOCKED: Đang gặp trở ngại.
- REVIEW: Chờ kiểm tra.
- DONE: Đã hoàn thành.

## 6. Yêu cầu trình bày và triển khai

- Viết toàn bộ nội dung bằng tiếng Việt, giữ nguyên các thuật ngữ kỹ thuật tiếng Anh cần thiết.
- Sử dụng Markdown chuẩn, có tiêu đề, bảng, checklist và mục lục.
- Trình bày rõ ràng, dễ đọc trên VSCode và GitHub.
- Mỗi thành viên phải biết mình cần làm gì, nhận đầu vào từ ai và bàn giao đầu ra cho ai.
- Nếu repository đã có README hoặc tài liệu hướng dẫn Lab Day 20, hãy đọc và đối chiếu trước khi tạo file.
- Nếu phát hiện nội dung phân công chưa phù hợp với đề bài chính thức, hãy ghi chú rõ.
- Chỉ tạo file `TEAM_TASKS.md`, không sửa hoặc xóa các file hiện có.
- Không tự đánh dấu nhiệm vụ là hoàn thành khi chưa có bằng chứng thực tế.

Hãy trực tiếp tạo file trong repository hiện tại.
