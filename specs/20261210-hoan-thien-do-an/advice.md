# Ý kiến cố vấn: Lộ trình hoàn thiện đồ án  (2026-12-10)
Kết luận: ĐIỀU CHỈNH

## Mục tiêu (một câu)
Trong 3–8 tuần, đưa đồ án tới mức hội đồng đánh giá là "hoàn thiện": luồng chính chạy thật trên URL công khai, quản trị viên làm trọn việc quản trị trên giao diện, có số đo trung thực, báo cáo khớp sản phẩm và hai người bảo vệ được phần mình. Phần ngoài phạm vi cắt hết, trừ quản trị.

Xong nghĩa là: người lạ đăng ký, trả lời bằng giọng nói và nhận điểm trên URL HTTPS; admin thêm, sửa, ẩn và bật lại câu hỏi, xem và khoá người dùng mà không cần lập trình viên; mọi chức năng mô tả trong báo cáo và SRS đều có trên bản deploy hoặc được ghi rõ là đã cắt.

## Hướng hiện tại có tới được mục tiêu không
Với 8 tuần thì có. Với 3 tuần thì chỉ tới được nếu sửa A2–A4. Những phần đã đúng hướng:
- Cắt RAG, tiếng Anh, realtime, TTS server, thanh toán và CD (requirements.md:71-90). Các mục này đúng như người dùng đã chốt.
- Đợt 1b khép kín vòng quản trị và có AC đo được (AC-23..33). Đây đúng là điều người dùng nói "vẫn phải làm".
- Thử deploy ngay từ đợt 0 (T23), đo chạy nền, và ablation đứng đầu danh sách cắt (design.md:14-19, 135-146).
- P1 (nhóm chỉ có 2 người) có căn cứ: `docs/Ke_Hoach_Coding.md:15` chỉ có hai cột là "Trường Giang" và "Tuấn Anh Vũ".

Còn thiếu một thứ quan trọng: chưa có thước đo "hoàn thiện" từ phía người chấm (A1). Ngoài ra, tải việc và thứ tự hiện tại đẩy phần quản trị, phần không được cắt, xuống cuối hàng việc của V (A3).

## Phát hiện
| Mã | Vấn đề | Căn cứ (file:dòng hoặc URL) | Nên làm gì |
|---|---|---|---|
| A1 | "Hoàn thiện" chưa được đo theo tiêu chí của người chấm. Chưa đọc tài liệu cam kết với giảng viên (SRS v1.0, Proposal, User_Story). AC-21 chỉ đối chiếu báo cáo với bản deploy, không đối chiếu SRS với bản deploy. Câu hỏi gửi giảng viên mới hỏi ngày bảo vệ, chưa hỏi tiêu chí chấm. Nếu SRS còn ghi TTS, tiếng Anh hay nâng cấp gói thì hội đồng sẽ thấy sản phẩm thiếu so với SRS, dù kế hoạch đã cắt đúng. | requirements.md:158, 212-213; design.md:224-231 (Q2 chỉ hỏi ngày); `docs/business/SRS_Luyen_Phong_Van_AI_v1.0.docx`, `Project_Proposal_Luyen_Phong_Van_AI.docx`, `User_Story.docx` có trong repo nhưng chưa đọc | Thêm vào đợt 0 một WP cỡ S: lập bảng FR/US trong SRS, Proposal, User_Story, mỗi dòng ghi "có trên main / làm ở đợt X / cắt". Sửa SRS cho mục bị cắt thành "hướng phát triển" (cùng lúc với D8). Mở rộng AC-21 thành "SRS ↔ bản deploy". Gộp câu hỏi tiêu chí chấm vào Q2 gửi giảng viên ngay W1. |
| A2 | Gần như toàn bộ đường găng nằm ở G: khoảng 22 WP (cả đợt 0, backend 1b, deploy, đo, đọc hiểu code); V có khoảng 16. Phương án 3 tuần chỉ áp bước cắt "khi đến giữa kế hoạch". Đến lúc đó thì đã tiêu mất phần lớn thời gian. | tasks.md (cột người của T1-T41); design.md:135-147, 199 | Lấy ngày bảo vệ trước (A1/Q2). Nếu còn 4 tuần trở xuống thì áp bước cắt 1–3 (ablation, mail thật, test frontend rộng) ngay từ W1, không chờ giữa kỳ. Trả T31 (chạy lượt đo còn lại) về V như phân vai gốc: `docs/Ke_Hoach_Coding.md:25` giao bộ đo #159 cho Vũ. |
| A3 | Giao diện quản trị là phần không được cắt nhưng đứng cuối hàng việc của V. T20 phụ thuộc T10 chỉ vì cùng sửa `App.jsx`, nên phải chờ T7 và T10 xong. T22 còn ở wave 4. Trong khi đó T9 (nghe phản hồi), thứ đứng ở bước cắt 5, lại được làm trước. | tasks.md:64, 69-73, 126-139; design.md:133, 142 | Xếp lại hàng việc của V: T2 → T20, T21 (dùng mock theo T8) → T22 → T7, T10 → T13 → T9. Bỏ phụ thuộc T20→T10 và xử lý `App.jsx` bằng thứ tự merge. Như vậy cổng 1b qua sớm và T27 không bị chặn. |
| A4 | Người dùng thử (T35) phải chờ bản deploy chính thức T27, mà T27 lại chờ cả cổng 1 lẫn cổng 1b. Theo lịch 3 tuần, người dùng thử rơi vào tuần cuối, không còn thời gian để T36 sửa lỗi chặn và đưa kết quả vào báo cáo (T39). | tasks.md:169-172, 212-218; design.md:127-129 | Cho người dùng thử chạy ngay sau cổng 1 (luồng thí sinh), trên bản deploy thử của T23 hoặc bản local. Không chờ 1b, vì người dùng thử không dùng đến quản trị. Lúc đó T27 chỉ cần cập nhật bản deploy. |
| A5 | Ba file mô tả nhóm không khớp nhau. requirements vẫn tính 3 người (D5, bảng "Người phụ thuộc" tách AnhVuu215 và Vũ, câu "Giang + Vũ"), trong khi design và tasks đã chuyển sang 2 người. | requirements.md:155-156, 167, 193; design.md:13; `docs/Ke_Hoach_Coding.md:15` | Sửa D5 và bảng người trong requirements theo P1. Giang chỉ cần xác nhận AnhVuu215 = Tuấn Anh Vũ, không cần chờ thêm. |

## Lối rẻ hơn (nếu có)
- Hạ AC-17 (ablation 4 cấu hình) thành mục tuỳ chọn ngay từ đầu, thay vì để trong AC rồi cắt sau. Bộ chính 144/144 cho hai model (facts.md:11) đã đủ cho AC-16. Làm vậy bớt T30 và một phần T33, đều thuộc phần việc của G.
- Postgres: tạo database chính thức trong 30 ngày cuối trước ngày bảo vệ (đã nêu ở requirements.md:181). Biết ngày bảo vệ sớm (A1) thì bớt được một vòng dump rồi khôi phục.

## Chưa xác minh
- Nội dung FR trong `SRS_Luyen_Phong_Van_AI_v1.0.docx`, Proposal và User_Story: lệnh trích văn bản từ docx bị quá thời gian, nên chưa biết SRS có cam kết TTS, tiếng Anh hay thanh toán không (A1 đặt trên khả năng này).
- Tiêu chí chấm môn học: không thấy file nào trong `docs/business/`. `Rubric_Cham_Diem.md` là rubric để chấm câu trả lời phỏng vấn, không phải tiêu chí chấm đồ án.
- Ước lượng cỡ S/M/L của tasks chưa được kiểm theo năng suất thực tế của nhóm.
- Không tra web: câu hỏi không thuộc dạng "các bên khác làm thế nào".
