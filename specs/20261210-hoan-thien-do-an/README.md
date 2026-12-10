# Lộ trình hoàn thiện đồ án interview-practice-ai
status: design
type: feature
created: 2026-12-10
level: standard
risk: high — lộ trình gồm deploy lên môi trường thật, khoá API và API quản lý tài khoản

## Tóm tắt
Lập kế hoạch nhiều đợt để đưa dự án tới trạng thái nộp và bảo vệ được. Dừng sau Cổng duyệt 2, không viết code.

## Usage
| Bước | Agent | Model | Token | Tool-use | Thời gian |
|---|---|---|---|---|---|
| Khảo sát | explorer | sonnet | 44k | 16 | 84s |
| Yêu cầu | analyst | sonnet | 62k | 13 | 109s |
| Yêu cầu (admin) | analyst | sonnet | 67k | 12 | 192s |
| Ảnh hưởng | impact-analyzer | sonnet | 73k | 15 | 145s |
| Thiết kế | architect | sonnet | 112k | 18 | 284s |
| Review thiết kế | reviewer | opus | 85k | 7 | 134s |
| Phản biện | advisor | opus | 67k | 9 | 583s |
| Sửa thiết kế | architect | sonnet | 108k | 21 | 447s |

## Nhật ký quyết định
- 2026-12-10 — chạy trong worktree, không push; cổng duyệt hỏi người dùng — chưa có uỷ quyền cho task này
- 2026-12-10 — Cổng 1: Q1 = còn 3–8 tuần; Q2 = Render miễn phí + S3; Q3 = "cắt hết nhưng vẫn phải làm chức năng cho admin vì dự án này đánh giá tính hoàn thiện"; D1–D6 duyệt hết — người dùng duyệt
- 2026-12-10 — Cổng 2: DUYỆT lộ trình (gồm D7, D8, thứ tự cắt); sửa tài liệu cam kết theo hướng cắt, không ghi thời hạn xoá audio (D4 đổi); "Tuấn Anh" và "Vũ" là một người — người dùng duyệt
