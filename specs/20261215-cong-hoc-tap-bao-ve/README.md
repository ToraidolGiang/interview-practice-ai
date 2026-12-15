# Cổng học tập bảo vệ InterviewAI (một trang HTML, đủ lý thuyết đến ứng dụng, tài liệu và trích dẫn mở được)
status: requirements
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
