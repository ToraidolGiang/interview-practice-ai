# Ý kiến cố vấn: Cổng học tập bảo vệ InterviewAI  (2026-12-15)
Kết luận: ĐIỀU CHỈNH

## Mục tiêu (một câu)
Giang (không đọc được code) có một trang mở offline để tự ôn từ lý thuyết đến ví dụ thật, bấm vào là xem được nguồn (PDF, md, đoạn code), và trả lời được câu thầy hỏi bằng ví dụ về 5 tiêu chí: dùng AI agent, CI/CD, unit test, RBAC, đọc hiểu/phân tích/đánh giá code.
Xong nghĩa là: Giang chọn bất kỳ tiêu chí nào thầy chấm, nói được một ví dụ thật của dự án kèm "nó làm gì, vì sao", và mở ngay nguồn cho thầy xem.

## Hướng hiện tại có tới được mục tiêu không
Đi đúng hướng (trang tĩnh, trích dẫn kiểm với nguồn, ảnh trang PDF, bài B10 về AI agent, khối doccode có 3 nhãn). Có ba vấn đề. (1) Tiêu chí 5 "đánh giá/review code" chưa có bài nào, dù người dùng nêu đích danh. (2) Phần hạ tầng (8 macro, lint L1–L9, kiểm dựng ổn định, 3 bộ unittest) chiếm 4/18 WP và cả Wave 1–2, trong khi bỏ phần này đi Giang cũng không mất gì về học tập. (3) Khuôn cứng (6 phần × 12 bài, đủ 3 nhãn, ≥5 quiz, ≥2 câu tính, đếm từ) làm nội dung rập khuôn, đúng lỗi người dùng đã chê. Kế hoạch 18 WP cũng vượt trần agent 12 ghi trong STATE.md.

## Phát hiện
| Mã | Vấn đề | Căn cứ (file:dòng hoặc URL) | Nên làm gì |
|---|---|---|---|
| A1 | Chưa có bài "Review và đánh giá code", trong khi đây là tiêu chí 5 của thầy và người dùng nêu đích danh "phần review". Dự án đã có sẵn tư liệu thật: PR #98/#99/#101 và 3 file `review.md` | requirements.md:31-47 (không bài nào); input-hoi-dong-phan-bien.md:17, 58-64; `specs/20261204-bo-do-hoi-dong-llm/review.md`, `specs/20261120-frontend-noi-api-moi/review.md`, `specs/AI-PIPELINE/review.md` | Thêm bài "Đánh giá code": cách đọc một PR, tìm lỗi gì; kể lại 3 lần review thật theo từng bước (lỗi → ví dụ số → sửa → test chứng minh fail khi bỏ phần sửa). Ưu tiên ngang B4/B10. Có thể gộp B1+B2 để giữ tổng số bài |
| A2 | Hạ tầng quá cầu kỳ so với giá trị học: 8 cú pháp macro (a–h), lint 9 luật, kiểm dựng ổn định L9, regex quét bí mật, `{{num}}`/`{{gl}}`, 3 bộ unittest. Toàn bộ T4 và một nửa T1 không giúp Giang hiểu thêm, lại bắt người viết bài phải chiều cú pháp | design.md:39-48, 90-102; tasks.md:5-42 | Chỉ giữ thứ có giá trị cho người học: (a) `src` lấy code từ nguồn và kiểm khớp, (b) `doc`, (c) `pdf` có ảnh trang, (d) `img`, (e) `doccode`. Bỏ `num`/`count`/`gl`, bỏ L3/L5/L7/L8/L9 và T4 riêng; quét bí mật dùng một lệnh grep trong lúc review. Gộp T1+T3 thành 1 WP |
| A3 | Rủi ro "máy móc": khuôn 6 phần cố định cho mọi bài, đếm từ 1.500–3.000, đúng 3 nhãn, quiz đếm số câu, 9 agent viết song song theo cùng một bài mẫu. Lint chỉ đo được hình thức, không đo được độ hiểu. Fact-check chỉ phủ B3–B5, B10 và mẫu 3 khẳng định ở B6/B7/B9 | design.md:81-85; tasks.md:53-54, 102-116; requirements.md:91 (D2) | Đổi khuôn thành "câu thầy hỏi → ví dụ thật → giải thích → mở nguồn". Bỏ ngưỡng từ và số câu quiz cứng. Thêm phép thử chung cho mọi bài: một agent không đọc nguồn chỉ đọc bài rồi trả lời 3 câu "ví dụ cụ thể?"; trả lời sai hoặc chung chung thì viết lại. Lý thuyết nền phải ghi nguồn chuẩn (tài liệu chính thức), không viết theo trí nhớ của agent |
| A4 | 18 WP vượt trần agent 12/12 trong STATE.md; người dùng cần dùng được sớm, không cần đủ 12 bài cùng lúc | STATE.md ("agent 1/12"); tasks.md:5-126 | Cắt còn khoảng 8–9 WP: Wave 1 gồm khung (lõi + thư viện) và giao diện; Wave 2 viết 6 bài ưu tiên (B10, B4+B5, bài Review mới, B7, B8+B9); Wave 3 gồm test, phép thử đọc hiểu (A3) và review. B0–B3, B6, B11 làm sau; nếu chưa kịp thì liên kết sang `doc-hieu-code.md`, `hoc-bu/` và PDF sổ tay đã có |
| A5 | Không xem được docx trong trang, dù người dùng muốn "mở được cả các pdf, tài liệu liên quan" và SRS/Use case nằm trong docx | requirements.md:28, 93 (D4) | Chuyển docx sang PDF một lần (Word hoặc LibreOffice), copy vào `assets/` rồi mở như PDF. Cách này rẻ hơn dựng trình xem docx và không phải duy trì |

## Lối rẻ hơn (nếu có)
Dùng một `build.py` khoảng 200–300 dòng làm 3 việc: md → HTML; thay `src`/`doccode` bằng code thật lấy từ file và dừng dựng khi lệch; render trang PDF được trích thành ảnh. Lint, kiểm số và kiểm dựng ổn định bỏ. Chất lượng nội dung kiểm bằng phép thử đọc hiểu (A3) và bằng việc Giang tự đọc B4, B10 và bài Review, vì nội dung là thứ quyết định khi Giang trả lời thầy.

## Chưa xác minh
- `#page=n` của trình xem PDF Chrome khi mở qua file://: chưa thử. Thiết kế đã có ảnh trang làm dự phòng.
- Lượng công thực tế của từng WP: ước lượng của cố vấn, chưa đo.
