# Bảng đặc tả API

Cập nhật 2026-12-16, đối chiếu với controller ở commit main.

Sinh tự động từ `docs/api/openapi.yaml` (phiên bản 0.4.0); không sửa tay file này, hãy sửa OpenAPI rồi sinh lại.

## Quy ước chung

- **Base path:** `/api` (bản deploy hiện tại: `https://<tên-miền>/api` qua Caddy trên EC2, xem `docs/Trien_Khai.md`). Dữ liệu JSON, UTF-8; riêng nộp audio dùng `multipart/form-data`.
- **Xác thực:** header `Authorization: Bearer <JWT>` (hạn 24 giờ). Server nạp lại `status` và `role` từ CSDL mỗi request nên tài khoản bị khóa/xóa bị từ chối 401 ngay và đổi role có hiệu lực ngay. Endpoint `Công khai` không cần token; `/admin/**` yêu cầu permission cụ thể (cột Quyền, kiểm ở SecurityConfig, role ADMIN hiện giữ các permission này, chưa xác minh với seed V6__rbac.sql); đường dẫn `/admin/` chưa có quy tắc riêng bị từ chối mặc định.
- **Lỗi:** mọi lỗi trả `ErrorResponse {code, message, timestamp, fieldErrors?}`. 401 thiếu/sai token, 403 không đủ quyền hoặc không phải chủ sở hữu, 404 không tìm thấy, 409 xung đột trạng thái, 429 đăng nhập/đổi mật khẩu sai quá nhiều lần hoặc vượt giới hạn chấm điểm, 503 dịch vụ tạm thời không sẵn sàng (code SERVICE_UNAVAILABLE, ví dụ hàng đợi chấm đầy).
- **Phân trang:** query `page` (từ 0) và `size` (1-100, mặc định 20); phản hồi gồm `content`, `page`, `size`, `totalElements`, `totalPages`.
- **Chấm điểm bất đồng bộ:** `POST /practice-sessions/{id}/evaluate` trả **202** và chuyển phiên sang `PROCESSING`. Client polling `GET /practice-sessions/{id}` (đề xuất mỗi 2 giây) tới `SCORED` hoặc `FAILED` (kèm `errorCode`), rồi `GET /practice-sessions/{id}/result`. Chấm lại bằng `POST /practice-sessions/{id}/rescore` (transcript đã sửa, không gọi lại STT).

Trạng thái phiên: `CREATED` → `UPLOADED` → `PROCESSING` → `SCORED` | `FAILED` (từ `FAILED` có thể `evaluate` hoặc `rescore` lại).

## Danh sách endpoint

| # | Method | Endpoint | Chức năng | Quyền | UC | Request | Response thành công | Mã lỗi |
| -- | ------ | -------- | --------- | ----- | -- | ------- | ------------------- | ------ |
| 1 | POST | `/auth/register` | Đăng ký tài khoản (UC1) | Công khai | UC1 | body RegisterRequest | 201 RegisterResponse | 400, 409 |
| 2 | POST | `/auth/login` | Đăng nhập (UC2) | Công khai | UC2 | body LoginRequest | 200 LoginResponse | 401, 403, 429 |
| 3 | POST | `/auth/forgot-password` | Yêu cầu đặt lại mật khẩu (gửi email) | Công khai | UC2 | body ForgotPasswordRequest | 200 | 400 |
| 4 | POST | `/auth/reset-password` | Đặt lại mật khẩu bằng token trong email | Công khai | UC2 | body ResetPasswordRequest | 200 | 400 |
| 5 | GET | `/questions` | Danh sách câu hỏi theo bộ lọc (UC3) | Đã đăng nhập | UC3 | query industry; query position; query level; query questionType; query keyword; query page; query size | 200 QuestionPage | 400, 401 |
| 6 | GET | `/questions/random` | Lấy ngẫu nhiên một câu hỏi theo bộ lọc (UC3, Alt 5a) | Đã đăng nhập | UC3 | query industry; query position; query level | 200 Question | 400, 401, 404 |
| 7 | GET | `/questions/{id}` | Chi tiết một câu hỏi | Đã đăng nhập | UC3 | path id | 200 Question | 400, 401, 404 |
| 8 | POST | `/practice-sessions` | Tạo phiên luyện tập với câu hỏi đã chọn (UC3 → UC4) | Đã đăng nhập | UC3, UC4 | body CreateSessionRequest | 201 PracticeSession | 400, 401, 404 |
| 9 | GET | `/practice-sessions/{id}` | Xem chi tiết một phiên luyện tập | Đã đăng nhập | UC4, UC5 | path id | 200 PracticeSession | 401, 403, 404 |
| 10 | POST | `/practice-sessions/{id}/answer` | Nộp file ghi âm câu trả lời (UC4) | Đã đăng nhập | UC4 | path id; body multipart/form-data (audio, durationSeconds) | 200 PracticeSession | 400, 401, 403, 404, 409, 503 |
| 11 | POST | `/practice-sessions/{id}/evaluate` | Bắt đầu chấm điểm câu trả lời bằng AI (UC5, bất đồng bộ) | Đã đăng nhập | UC5 | path id | 202 PracticeSession | 400, 401, 403, 404, 409, 429, 503 |
| 12 | GET | `/practice-sessions/{id}/result` | Lấy kết quả chấm điểm (sau khi session SCORED) | Đã đăng nhập | UC5 | path id | 200 ScoreResult | 401, 403, 404, 409 |
| 13 | POST | `/practice-sessions/{id}/rescore` | Chấm lại với transcript đã sửa (UC5, Alt 6a, bất đồng bộ) | Đã đăng nhập | UC5 | path id; body RescoreRequest | 202 PracticeSession | 400, 401, 403, 404, 409, 429, 503 |
| 14 | GET | `/history` | Danh sách lịch sử luyện tập của chính người dùng (UC7) | Đã đăng nhập | UC7 | query from; query to; query industry; query minScore; query maxScore; query page; query size | 200 HistoryPage | 400, 401 |
| 15 | GET | `/history/{id}` | Chi tiết một mục lịch sử, kèm link phát lại audio | Đã đăng nhập | UC7 | path id | 200 HistoryDetail | 401, 403, 404 |
| 16 | GET | `/admin/questions` | Danh sách toàn bộ câu hỏi (bao gồm HIDDEN) questions.write | questions.write | UC8 | query status; query keyword; query industry; query position; query level; query questionType; query page; query size | 200 AdminQuestionPage | 400, 401, 403 |
| 17 | POST | `/admin/questions` | Thêm câu hỏi mới questions.write (UC8) | questions.write | UC8 | body QuestionUpsertRequest | 201 AdminQuestion | 400, 401, 403, 409 |
| 18 | GET | `/admin/questions/insights` | Câu hỏi cần chú ý (luyện nhiều nhất, điểm TB thấp nhất, chấm lỗi nhiều nhất) questions.write | questions.write | — | query industry; query position; query limit | 200 QuestionInsights | 400, 401, 403 |
| 19 | POST | `/admin/questions/import` | Nhập câu hỏi từ CSV questions.write (UC8) | questions.write | — | query dryRun; body multipart/form-data (file) | 200 QuestionImportResult | 400, 401, 403, 409 |
| 20 | POST | `/admin/questions/bulk` | Ẩn, hiện lại hoặc xoá nhiều câu một lần questions.write | questions.write | — | body QuestionBulkRequest | 200 BulkResult | 400, 401, 403 |
| 21 | GET | `/admin/questions/export` | Xuất ngân hàng câu hỏi ra CSV theo bộ lọc questions.write | questions.write | — | query status; query keyword; query industry; query position; query level; query questionType | 200 binary | 400, 401, 403 |
| 22 | GET | `/admin/questions/stats` | Số câu hỏi theo trạng thái (chip dưới tiêu đề trang Quản lý câu hỏi) questions.write | questions.write | — | — | 200 QuestionStats | 401, 403 |
| 23 | PUT | `/admin/questions/{id}` | Sửa câu hỏi questions.write | questions.write | UC8 | path id; body QuestionUpsertRequest | 200 AdminQuestion | 400, 401, 403, 404, 409 |
| 24 | DELETE | `/admin/questions/{id}` | Xoá câu hỏi questions.write | questions.write | UC8 | path id | 204 | 400, 401, 403, 404 |
| 25 | POST | `/admin/questions/{id}/restore` | Bật lại câu hỏi đã ẩn questions.restore | questions.restore | UC8 | path id | 200 AdminQuestion | 401, 403, 404 |
| 26 | GET | `/admin/users` | Danh sách người dùng users.read | users.read | UC9 | query q; query status; query role; query practiced; query createdFrom; query createdTo; query sort; query dir; query page; query size | 200 AdminUserPage | 400, 401, 403 |
| 27 | GET | `/admin/users/export` | Xuất danh sách người dùng ra CSV users.read | users.read | — | query q; query status; query role; query practiced; query createdFrom; query createdTo; query sort; query dir | 200 binary | 400, 401, 403 |
| 28 | POST | `/admin/users/bulk-status` | Khoá hoặc mở khoá nhiều tài khoản users.lock | users.lock | — | body UserBulkStatusRequest | 200 BulkStatusResult | 400, 401, 403 |
| 29 | POST | `/admin/users/{userId}/password-reset` | Gửi email đặt lại mật khẩu cho người dùng users.reset | users.reset | — | path userId | 200 {result: SENT | RECENTLY_SENT} | 401, 403, 404, 409 |
| 30 | PATCH | `/admin/users/{userId}/status` | Khoá hoặc mở khoá tài khoản users.lock | users.lock | UC9 | path userId; body UserStatusRequest | 200 User | 400, 401, 403, 404, 409 |
| 31 | GET | `/admin/roles` | Danh sách role cùng permission của từng role roles.manage | roles.manage | RBAC | — | 200 RoleDetail[] | 401, 403 |
| 32 | PUT | `/admin/users/{userId}/roles` | Đặt tập role của người dùng roles.manage | roles.manage | RBAC | path userId; body UpdateUserRolesRequest | 200 UserRoles | 400, 401, 403, 404, 409 |
| 33 | GET | `/admin/analytics/overview` | Dashboard tổng quan hoạt động người dùng analytics.read (UC9) | analytics.read | UC9 | query from; query to; query industry | 200 AnalyticsOverview | 400, 401, 403 |
| 34 | GET | `/admin/analytics/breakdown` | Số liệu chi tiết cho trang Tổng quan analytics.read (UC9) | analytics.read | — | query from; query to; query industry | 200 AnalyticsBreakdown | 400, 401, 403 |
| 35 | GET | `/admin/analytics/users/{userId}` | Chi tiết hoạt động của một người dùng analytics.read | analytics.read | UC9 | path userId | 200 UserActivity | 401, 403, 404 |
| 36 | GET | `/admin/analytics/export` | Xuất báo cáo hoạt động dạng CSV (xlsx chưa hỗ trợ) analytics.read | analytics.read | UC9 | query format; query from; query to; query industry | 200 binary | 400, 401, 403 |
| 37 | GET | `/admin/audit-logs` | Nhật ký thao tác quản trị, chỉ đọc audit.read | audit.read | — | query q; query action; query entityId; query adminId; query from; query to; query page; query size | 200 AuditLogPage | 400, 401, 403 |
| 38 | GET | `/admin/audit-logs/admins` | Quản trị viên đã có thao tác trong nhật ký (bộ lọc) audit.read | audit.read | — | — | 200 AuditActor[] | 401, 403 |
| 39 | GET | `/admin/scoring-config` | Cấu hình chấm điểm đang chạy, chỉ xem scoring.read | scoring.read | — | — | 200 ScoringConfig | 401, 403 |
| 40 | GET | `/admin/monitoring` | Giám sát chấm điểm và hệ thống monitoring.read | monitoring.read | — | query from; query to | 200 MonitoringReport | 400, 401, 403 |
| 41 | POST | `/admin/monitoring/retry-failed` | Chấm lại hàng loạt phiên lỗi scoring.retry | scoring.retry | — | body RetryFailedRequest | 200 RetryFailedResult | 400, 401, 403 |
| 42 | GET | `/announcements/active` | Thông báo của quản trị viên đang hiện cho người dùng (mọi role) | Đã đăng nhập | — | — | 200 ActiveAnnouncement[] | 401 |
| 43 | GET | `/admin/announcements` | Danh sách thông báo (kể cả đang tắt) operations.manage | operations.manage | — | — | 200 Announcement[] | 401, 403 |
| 44 | POST | `/admin/announcements` | Thêm thông báo operations.manage | operations.manage | — | body AnnouncementRequest | 201 Announcement | 400, 401, 403 |
| 45 | PUT | `/admin/announcements/{id}` | Sửa thông báo operations.manage | operations.manage | — | path id; body AnnouncementRequest | 200 Announcement | 400, 401, 403, 404 |
| 46 | DELETE | `/admin/announcements/{id}` | Xoá thông báo operations.manage | operations.manage | — | path id | 204 | 401, 403, 404 |
| 47 | GET | `/admin/limits` | Giới hạn chấm điểm đang áp dụng operations.manage | operations.manage | — | — | 200 Limits | 401, 403 |
| 48 | PUT | `/admin/limits` | Đổi giới hạn chấm điểm, có hiệu lực ngay operations.manage | operations.manage | — | body LimitsRequest | 200 Limits | 400, 401, 403 |
| 49 | GET | `/admin/login-events` | Lịch sử đăng nhập của tài khoản quản trị operations.manage | operations.manage | — | query userId; query page; query size | 200 LoginEventPage | 400, 401, 403 |
| 50 | GET | `/account` | Hồ sơ của chính người đang đăng nhập (mọi role) | Đã đăng nhập | — | — | 200 Account | 401, 404 |
| 51 | PUT | `/account/profile` | Sửa họ tên của chính mình (email không đổi ở đây) | Đã đăng nhập | — | body UpdateProfileRequest | 200 Account | 400, 401, 404 |
| 52 | PUT | `/account/password` | Đổi mật khẩu khi đang đăng nhập | Đã đăng nhập | — | body ChangePasswordRequest | 204 | 400, 401, 404, 429 |

Tổng: 52 endpoint.
