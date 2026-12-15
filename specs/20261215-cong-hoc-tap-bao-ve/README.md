# Cổng học tập bảo vệ InterviewAI (một trang HTML, đủ lý thuyết đến ứng dụng, tài liệu và trích dẫn mở được)
status: design
type: feature
created: 2026-12-15
level: standard
risk: normal — chỉ thêm tài liệu và một trang HTML tĩnh cùng script dựng; không đổi mã backend/frontend, schema, quyền
duyệt: uỷ quyền

## Tóm tắt
Giang (sinh viên, không đọc được từng dòng code) cần một cổng học để ôn bảo vệ: giải thích từ gốc (lý thuyết) đến ngọn (ứng dụng trong dự án) theo ngôn ngữ của khách hàng, có ví dụ số, mở được tài liệu gốc (PDF, md, sơ đồ) và từng đoạn trích dẫn từ tài liệu/code. Thầy đánh giá quy trình (dùng AI agent, CI/CD, unit test, RBAC, đọc hiểu và đánh giá code) hơn sản phẩm.

## Usage
| Bước | Agent | Model | Token | Tool-use | Thời gian |
|---|---|---|---|---|---|

Tri thức: chưa cập nhật
Số vòng: test-fix 0 · review-fix 0 · DESIGN_ISSUE 0

## Nhật ký quyết định
- 2026-12-15 — Giang giao toàn quyền ("b như BA, tôi là khách hàng, cần thì giao agent") nên `duyệt: uỷ quyền`; không tự commit trực tiếp lên main, làm trên nhánh `docs/cong-hoc-tap-bao-ve`.
- 2026-12-15 — [tự duyệt] Q1=A: bài B10 ghi trung thực việc đã làm/chưa làm theo phản hồi thầy (Figma, CLAUDE.md đầy đủ), không làm bù trong task này — vì đồ án chấm quy trình, nói thật có bằng chứng an toàn hơn; sai thì thêm task, trang dựng lại 1 lệnh.
- 2026-12-15 — [tự duyệt] Q2=A: menu bài bên trái + nội dung giữa + panel trích dẫn phải (laptop), ngăn kéo (điện thoại) — mở trích dẫn không mất chỗ đang đọc; sai thì sửa CSS.
- 2026-12-15 — [tự duyệt] Q3=A: Giang đọc duyệt nguyên bài B3–B5 và B10; phần còn lại agent review chéo — nội dung Giang tự nói trước hội đồng phải do Giang hiểu.
- 2026-12-15 — [tự duyệt] D1–D8 giữ nguyên như analyst đề xuất; dùng thêm `docs/hoc-bu/` (7 giáo trình giai đoạn A–F) và bản ôn tập cũ (`input-hoi-dong-phan-bien.md`, trích từ PR #108) làm nguồn nội dung.
- 2026-12-15 — T8 (tester) báo FAIL 13/20 AC: E1 thư viện mở PDF/ảnh/docx sai đường dẫn, E2 bấm hình rời trang, E3 chip trích dẫn <40px ở 390. Vì đã chạm trần 12 agent, orchestrator tự vá 3 chỗ nhỏ trong scripts/hoc/template (app.js dùng `asset`, preventDefault, CSS vùng bấm), dựng lại (selftest 50/50) và tự kiểm bằng Chrome thật: sơ đồ phóng to, chip→panel, 390px đọc được. 5 AC chưa kiểm (13,14,15,19,20: cần review.md/Giang duyệt).
