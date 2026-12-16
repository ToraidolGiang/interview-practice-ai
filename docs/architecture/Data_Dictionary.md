# Từ điển dữ liệu

Cập nhật 2026-12-16, đối chiếu với migration đến V11.

- Hệ quản trị: PostgreSQL 13 trở lên (dùng `gen_random_uuid()`), quản lý schema bằng Flyway (`backend/src/main/resources/db/migration/`, V1 đến V11; V2 chỉ seed câu hỏi). Mỗi bảng ghi migration tạo ra nó ở dòng "Migration" dưới tiêu đề.
- `V1__init.sql` sinh từ cùng một định nghĩa schema với tài liệu này, `ERD.md`, `ERDDiagram.drawio.xml`. Từ V3 trở đi migration viết tay; hai tài liệu `.md` được đối chiếu lại với migration đến V11, còn `ERDDiagram.drawio.xml` và `erd.png` chưa xác minh đã cập nhật theo.
- Các bảng `announcements`, `app_settings`, `login_events` (V11) chưa có `@Entity`, truy cập bằng `NamedParameterJdbcTemplate`; các bảng còn lại đều có `@Entity` trong `backend/src/main/java/com/example/interviewpractice/entity`.
- Quy ước: tên bảng và cột `snake_case`; khóa chính `uuid`; thời gian `timestamptz`; giá trị liệt kê lưu `varchar` kèm `CHECK` (không dùng kiểu enum của PostgreSQL để dễ migration).

## Quy tắc chung

- **Xóa mềm:** câu hỏi không bị xóa cứng khi đã có trong lịch sử; chuyển `questions.status = 'HIDDEN'`. Vì vậy mọi khóa ngoại tới `questions`, `users` dùng `ON DELETE RESTRICT`.
- **Xóa theo phiên:** `score_results`, `score_criteria`, `api_usages` thuộc về một phiên nên dùng `ON DELETE CASCADE`.
- **Một kết quả mới nhất mỗi phiên:** `score_results.session_id` là duy nhất. Chấm lại sau khi sửa transcript ghi đè kết quả cũ (bản cũ chỉ lưu trong `audit_logs` nếu cần).
- **Truy vết chấm điểm:** mỗi kết quả lưu `rubric_version`, `prompt_version`, `model_version`, `filler_list_version`; đổi phiên bản không tính lại kết quả cũ.
- **Lưu trữ audio:** chỉ lưu khóa S3 (`audio_key`, `tts_audio_key`), API trả URL ký sẵn có hạn. Audio ghi âm được dọn sau 6 tháng bằng S3 lifecycle, đồng thời đặt `audio_key = NULL`.
- **Chấm bất đồng bộ:** `practice_sessions.status = 'PROCESSING'` kèm `processing_started_at`; khi khởi động lại, phiên PROCESSING quá hạn được đặt `FAILED` với `error_code = 'SERVER_RESTART'` (dùng `idx_sessions_processing`). Khi ứng dụng đang chạy, job quét mỗi 60 giây đặt `FAILED` + `PROCESSING_TIMEOUT` cho phiên PROCESSING quá 300 giây.

## Quyết định đã chốt

- `users.locked_until`: tài khoản bị khóa sau 5 lần sai tự mở khóa sau 15 phút.
- `password_reset_tokens.expires_at`: token đặt lại mật khẩu có hạn 30 phút, dùng một lần.
- Nơi lưu trữ: PostgreSQL 16 chạy bằng Docker Compose cùng máy AWS EC2 với backend (volume `pgdata`), kết nối qua `DATABASE_URL`; sao lưu hằng ngày lên S3 (xem `docs/Trien_Khai.md` mục 5). Trước đây dự kiến dùng Postgres managed của Render, đã bỏ.

## `users`

Tài khoản người dùng (CANDIDATE) và quản trị viên (ADMIN).

Migration: V1 (thêm `last_login_at` ở V8).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `full_name` | varchar(100) | không |  |  | Họ tên hiển thị |
| `email` | varchar(255) | không |  | UNIQUE (lower(email)) | Email đăng nhập, không phân biệt hoa thường |
| `password_hash` | varchar(100) | không |  |  | Mật khẩu băm BCrypt |
| `role` | varchar(20) | không | `'CANDIDATE'` | CHECK role IN ('CANDIDATE','ADMIN') | LEGACY (V1): giữ để tương thích, không còn dùng để phân quyền; quyền thật nạp từ `user_roles` (xem `docs/rbac.md`). `LoginAuditService` còn đọc cột này (`role = 'ADMIN'`) |
| `status` | varchar(20) | không | `'ACTIVE'` | CHECK status IN ('ACTIVE','LOCKED') | Trạng thái tài khoản |
| `failed_login_count` | integer | không | `0` | CHECK failed_login_count >= 0 | Số lần đăng nhập sai liên tiếp; đủ 5 thì khóa |
| `locked_until` | timestamptz | có |  |  | Thời điểm tự mở khóa (15 phút sau khi bị khóa) |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm tạo |
| `last_login_at` | timestamptz | có |  |  | Lần đăng nhập thành công gần nhất (V8); null nếu chưa đăng nhập từ khi có cột này |

Index và ràng buộc duy nhất:

- Duy nhất `uq_users_email`: `(lower(email))`

## `questions`

Ngân hàng câu hỏi phỏng vấn (xóa mềm bằng status = HIDDEN).

Migration: V1 (dữ liệu seed ở V2; thêm `updated_at` ở V8).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `content` | text | không |  |  | Nội dung câu hỏi |
| `industry` | varchar(100) | không |  |  | Ngành nghề |
| `position` | varchar(100) | không |  |  | Vị trí ứng tuyển |
| `level` | varchar(10) | không |  | CHECK level IN ('EASY','MEDIUM','HARD') | Độ khó |
| `question_type` | varchar(20) | không |  | CHECK question_type IN ('BEHAVIORAL','SITUATIONAL','TECHNICAL','INTRO') | Loại câu hỏi, quyết định rubric chấm điểm |
| `answer_hint` | text | có |  |  | Gợi ý cách trả lời hiển thị cho người luyện tập (thay cho star_hint) |
| `reference_answer` | text | có |  |  | Các ý chính cần có (câu TECHNICAL); chỉ ADMIN xem, không trả về cho candidate |
| `status` | varchar(10) | không | `'ACTIVE'` | CHECK status IN ('ACTIVE','HIDDEN') | ACTIVE hiển thị; HIDDEN là xóa mềm |
| `created_by` | uuid | không |  | FK → users(id) ON DELETE RESTRICT | Admin tạo câu hỏi |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm tạo |
| `updated_at` | timestamptz | có |  |  | Lần sửa gần nhất (sửa nội dung, ẩn, hiện lại) (V8); null nếu chưa sửa lần nào |

Index và ràng buộc duy nhất:

- Duy nhất `uq_questions_position_content`: `(position, md5(content))`
- Index `idx_questions_filter`: `(status, industry, position, level)`

## `practice_sessions`

Một lượt luyện tập: câu hỏi, audio, trạng thái xử lý.

Migration: V1 (index `idx_sessions_failed` thêm ở V9).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `user_id` | uuid | không |  | FK → users(id) ON DELETE RESTRICT | Người luyện tập |
| `question_id` | uuid | không |  | FK → questions(id) ON DELETE RESTRICT | Câu hỏi được chọn |
| `status` | varchar(20) | không | `'CREATED'` | CHECK status IN ('CREATED','UPLOADED','PROCESSING','SCORED','FAILED') | Trạng thái phiên |
| `audio_key` | varchar(255) | có |  |  | Khóa đối tượng S3 của file ghi âm (hiện API trả nguyên khóa ở trường `audioUrl`, chưa ký URL) |
| `duration_sec` | integer | có |  | CHECK duration_sec >= 0 | Thời lượng ghi âm (giây) |
| `total_score` | numeric(5,2) | có |  | CHECK total_score BETWEEN 0 AND 100 | Điểm tổng (sao chép từ score_results để lọc/sắp xếp lịch sử) |
| `feedback` | text | có |  |  | Nhận xét tóm tắt hiển thị ở danh sách lịch sử |
| `error_code` | varchar(40) | có |  |  | Mã lỗi khi FAILED (STT_ERROR, LLM_ERROR, INVALID_RESULT, ANSWER_TOO_SHORT, SERVER_RESTART, PROCESSING_TIMEOUT, INTERNAL_ERROR) |
| `started_at` | timestamptz | không | `now()` |  | Thời điểm tạo phiên |
| `submitted_at` | timestamptz | có |  |  | Thời điểm nộp audio |
| `processing_started_at` | timestamptz | có |  |  | Thời điểm worker bắt đầu chấm (phát hiện job quá hạn) |
| `completed_at` | timestamptz | có |  |  | Thời điểm SCORED hoặc FAILED |

Index và ràng buộc duy nhất:

- Index `idx_sessions_user_started`: `(user_id, started_at DESC)`
- Index `idx_sessions_question`: `(question_id)`
- Index `idx_sessions_processing`: `(processing_started_at WHERE status = 'PROCESSING')`
- Index `idx_sessions_failed`: `(started_at DESC WHERE status = 'FAILED')` (V9, đếm và tìm phiên lỗi cho trang Giám sát, chấm lại hàng loạt)

## `score_results`

Kết quả chấm điểm của một phiên (tối đa 1 kết quả mới nhất mỗi phiên).

Migration: V1.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `session_id` | uuid | không |  | FK → practice_sessions(id) ON DELETE CASCADE; UNIQUE (session_id) | Phiên luyện tập |
| `transcript` | text | không |  |  | Bản chép lời dùng để chấm (có thể đã được người dùng sửa) |
| `question_type` | varchar(20) | không |  | CHECK question_type IN ('BEHAVIORAL','SITUATIONAL','TECHNICAL','INTRO') | Loại câu hỏi tại thời điểm chấm |
| `total_score` | numeric(5,2) | không |  | CHECK total_score BETWEEN 0 AND 100 | Điểm tổng 0-100, do server tính |
| `content_score` | numeric(5,2) | không |  | CHECK content_score BETWEEN 0 AND 100 | Điểm nội dung 0-100 (không gồm Delivery) |
| `off_topic` | boolean | không | `false` |  | Lạc đề; tổng điểm tối đa 30 |
| `injection_suspected` | boolean | không | `false` |  | Transcript có dấu hiệu thao túng điểm |
| `wpm` | integer | có |  | CHECK wpm >= 0 | Tốc độ nói (từ/phút); null nếu không đủ dữ liệu Delivery |
| `filler_count` | integer | có |  | CHECK filler_count >= 0 | Số từ đệm |
| `filler_rate` | numeric(5,2) | có |  |  | Số từ đệm trên 100 từ |
| `delivery_score` | numeric(3,2) | có |  | CHECK delivery_score BETWEEN 1 AND 5 | Điểm Delivery 1-5 |
| `feedback_text` | text | không |  |  | Nhận xét và gợi ý cải thiện |
| `sample_answer` | text | có |  |  | Câu trả lời mẫu |
| `tts_audio_key` | varchar(255) | có |  |  | Khóa S3 của audio TTS đọc phản hồi (API trả URL ký sẵn) |
| `rubric_version` | varchar(20) | không |  |  | Phiên bản rubric, ví dụ rubric-v1.0 |
| `prompt_version` | varchar(20) | không |  |  | Phiên bản prompt |
| `model_version` | varchar(50) | không |  |  | Mô hình LLM đã dùng |
| `filler_list_version` | varchar(20) | có |  |  | Phiên bản danh sách từ đệm |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm chấm |

Index và ràng buộc duy nhất:

- Duy nhất `uq_score_results_session`: `(session_id)`

## `score_criteria`

Điểm từng tiêu chí của rubric trong một kết quả.

Migration: V1.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `result_id` | uuid | không |  | FK → score_results(id) ON DELETE CASCADE | Kết quả chấm |
| `code` | varchar(20) | không |  | CHECK code IN ('RELEVANCE','STRUCTURE','DEPTH','CORRECTNESS') | Mã tiêu chí |
| `score` | smallint | không |  | CHECK score BETWEEN 1 AND 5 | Điểm tiêu chí 1-5 |
| `weight` | smallint | không |  | CHECK weight BETWEEN 0 AND 100 | Trọng số của tiêu chí trong điểm tổng |
| `reasoning` | text | không |  |  | Lý do chấm |
| `quote` | text | có |  |  | Trích dẫn nguyên văn từ transcript làm bằng chứng |
| `quote_invalid` | boolean | không | `false` |  | Trích dẫn không khớp transcript, điểm đã bị hạ |

Index và ràng buộc duy nhất:

- Duy nhất `uq_score_criteria_result_code`: `(result_id, code)`

## `score_points`

Đối chiếu theo ý của đáp án tham chiếu (V4). Chỉ có với câu TECHNICAL có `reference_answer`; kết quả khác không có dòng nào.

Migration: V4.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `result_id` | uuid | không |  | FK → score_results(id) ON DELETE CASCADE | Kết quả chấm |
| `position` | smallint | không |  | CHECK position >= 1 | Số thứ tự ý trong đáp án tham chiếu |
| `point_text` | text | không |  |  | Nội dung ý, bản chụp lúc chấm (không đổi khi `reference_answer` bị sửa) |
| `verdict` | varchar(10) | không |  | CHECK verdict IN ('COVERED','PARTIAL','MISSING','INCORRECT') | Nêu đủ, nêu thiếu/lệch, không nêu, nêu sai |
| `quote` | text | có |  |  | Đoạn transcript làm bằng chứng |
| `quote_invalid` | boolean | không | `false` |  | Trích dẫn không khớp transcript nên verdict đã bị hạ một bậc |
| `note` | text | có |  |  | Giải thích ngắn của LLM |

Index và ràng buộc duy nhất:

- Duy nhất `uq_score_points_result_position`: `(result_id, position)`

Điểm `score_criteria.score` của CORRECTNESS do server tính từ các dòng này: `1 + làm tròn(4·coverage)`, với `coverage = (COVERED + 0.5·PARTIAL − 0.5·INCORRECT) / số ý`, chặn dưới 0.

## `score_errors`

Phát biểu sai về chuyên môn do lượt kiểm lỗi kiến thức tìm thấy (V5). Chỉ có với câu TECHNICAL có `reference_answer`; chỉ lưu lỗi có trích dẫn nằm trong transcript.

Migration: V5.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `result_id` | uuid | không |  | FK → score_results(id) ON DELETE CASCADE | Kết quả chấm |
| `position` | smallint | không |  | CHECK position >= 1 | Số thứ tự lỗi |
| `quote` | text | không |  |  | Đoạn thí sinh nói |
| `explanation` | text | không |  |  | Điều đúng |

Index và ràng buộc duy nhất:

- Duy nhất `uq_score_errors_result_position`: `(result_id, position)`

Mỗi lỗi trừ 0,5 trong tử số `coverage` của điểm CORRECTNESS (xem `score_points`).

## `api_usages`

Nhật ký gọi dịch vụ AI để thống kê độ trễ và chi phí.

Migration: V1.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `session_id` | uuid | không |  | FK → practice_sessions(id) ON DELETE CASCADE | Phiên luyện tập |
| `provider` | varchar(10) | không |  | CHECK provider IN ('STT','LLM','TTS') | Loại dịch vụ |
| `called_at` | timestamptz | không | `now()` |  | Thời điểm gọi |
| `latency_ms` | integer | không |  | CHECK latency_ms >= 0 | Độ trễ (ms) |
| `usage_unit` | numeric(12,4) | có |  |  | Đơn vị sử dụng (giây audio, token, ký tự) |
| `estimated_cost` | numeric(12,6) | có |  |  | Chi phí ước tính |

Index và ràng buộc duy nhất:

- Index `idx_api_usages_called`: `(called_at, provider)`
- Index `idx_api_usages_session`: `(session_id)`

## `evaluation_attempts`

Mỗi lượt chấm thật (evaluate, retry, rescore) một dòng, dùng tính hạn mức chấm theo ngày (429 `DAILY_LIMIT_EXCEEDED`). Lượt bị hoàn tác vì hàng đợi đầy (503) bị xóa.

Migration: V3.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không |  | PK | Khóa chính (sinh ở ứng dụng) |
| `user_id` | uuid | không |  | FK → users(id) ON DELETE CASCADE | Người dùng |
| `session_id` | uuid | có |  | FK → practice_sessions(id) ON DELETE SET NULL | Phiên được chấm |
| `started_at` | timestamptz | không |  |  | Thời điểm bắt đầu lượt chấm |

- Index `idx_evaluation_attempts_user_started`: `(user_id, started_at)`

## `audit_logs`

Nhật ký thao tác quản trị (câu hỏi, khóa/mở khóa, gán role, thông báo, cấu hình...). Giá trị `action` và `entity_type` không có CHECK; các giá trị đã thấy trong code: CREATE/UPDATE/DELETE, LOCK/UNLOCK, entity QUESTION, USER, ROLE_ASSIGNMENT (danh sách đầy đủ chưa xác minh).

Migration: V1 (thêm `detail` ở V7; thêm `entity_label` và index `idx_audit_admin_created` ở V8).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `admin_id` | uuid | không |  | FK → users(id) ON DELETE RESTRICT | Admin thực hiện |
| `action` | varchar(50) | không |  |  | CREATE, UPDATE, DELETE, LOCK, UNLOCK, ... (xem mô tả bảng) |
| `entity_type` | varchar(50) | không |  |  | Loại đối tượng, ví dụ QUESTION |
| `entity_id` | uuid | có |  |  | Id đối tượng bị tác động |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm thực hiện |
| `detail` | varchar(500) | có |  |  | Chi tiết thao tác, ví dụ role được gán/thu hồi, danh sách role trước và sau (V7); null với thao tác không cần |
| `entity_label` | varchar(255) | có |  |  | Nhãn đối tượng lúc thao tác (nội dung câu hỏi, email người dùng) để nhật ký vẫn đọc được khi đối tượng bị xóa/sửa (V8); V8 điền ngược cho dòng QUESTION, USER, ROLE_ASSIGNMENT đã có |

Index và ràng buộc duy nhất:

- Index `idx_audit_created`: `(created_at DESC)`
- Index `idx_audit_admin_created`: `(admin_id, created_at DESC)` (V8)

## `password_reset_tokens`

Token đặt lại mật khẩu (dùng một lần, chỉ lưu bản băm).

Migration: V1.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `user_id` | uuid | không |  | FK → users(id) ON DELETE CASCADE | Người dùng yêu cầu đặt lại |
| `token_hash` | varchar(64) | không |  | UNIQUE (token_hash) | SHA-256 (hex) của token gửi qua email |
| `expires_at` | timestamptz | không |  |  | Thời điểm hết hạn (30 phút sau khi tạo) |
| `used_at` | timestamptz | có |  |  | Thời điểm đã dùng; null nếu chưa dùng |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm tạo |

Index và ràng buộc duy nhất:

- Duy nhất `uq_reset_token_hash`: `(token_hash)`
- Index `idx_reset_user`: `(user_id)`

## `roles`

Vai trò RBAC. Migration: V6. Seed: `CANDIDATE` ("Thí sinh"), `ADMIN` ("Quản trị viên").

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `code` | varchar(50) | không |  | UNIQUE `uq_roles_code` | Mã vai trò |
| `name` | varchar(100) | không |  |  | Tên hiển thị |

## `permissions`

Quyền RBAC dạng `tainguyen.hanhdong`. Migration: V6 (tạo bảng, 8 quyền đầu); V8, V9, V10, V11 chỉ thêm dòng dữ liệu.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `code` | varchar(100) | không |  | UNIQUE `uq_permissions_code` | Mã quyền |
| `description` | varchar(255) | không |  |  | Mô tả quyền |

Dữ liệu seed theo migration: V6 `questions.read`, `sessions.own` (cả hai role), `questions.write`, `questions.restore`, `analytics.read`, `users.read`, `users.lock`, `roles.manage` (ADMIN); V8 `audit.read`, `scoring.read`; V9 `monitoring.read`, `scoring.retry`; V10 `users.reset`; V11 `operations.manage` (V8 trở đi chỉ gán ADMIN). `docs/rbac.md` mới liệt kê 8 quyền của V6.

## `user_roles`

Gán vai trò cho người dùng (nhiều-nhiều). Migration: V6. Là nguồn sự thật về quyền của người dùng; V6 chuyển mỗi user cũ thành đúng một dòng theo `users.role`.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `user_id` | uuid | không |  | PK (user_id, role_id); FK → users(id) ON DELETE CASCADE | Người dùng |
| `role_id` | uuid | không |  | PK (user_id, role_id); FK → roles(id) ON DELETE CASCADE | Vai trò |

Index: `ix_user_roles_role_id`: `(role_id)`.

## `role_permissions`

Gán quyền cho vai trò (nhiều-nhiều). Migration: V6. CANDIDATE có `questions.read`, `sessions.own`; ADMIN có toàn bộ quyền.

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `role_id` | uuid | không |  | PK (role_id, permission_id); FK → roles(id) ON DELETE CASCADE | Vai trò |
| `permission_id` | uuid | không |  | PK (role_id, permission_id); FK → permissions(id) ON DELETE CASCADE | Quyền |

Index: `ix_role_permissions_permission_id`: `(permission_id)`.

## `announcements`

Thông báo hiện cho ứng viên (băng trên đầu trang) khi `active` và trong khoảng thời gian. Migration: V11. Chưa có `@Entity` (truy cập bằng JDBC).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `message` | varchar(500) | không |  |  | Nội dung thông báo |
| `level` | varchar(10) | không | `'INFO'` | CHECK level IN ('INFO','WARNING') | Mức độ |
| `active` | boolean | không | `true` |  | Đang bật |
| `starts_at` | timestamptz | có |  | CHECK `ck_announcements_range`: starts_at IS NULL OR ends_at IS NULL OR starts_at < ends_at | Bắt đầu hiển thị; null là không giới hạn |
| `ends_at` | timestamptz | có |  | (cùng CHECK trên) | Kết thúc hiển thị; null là không giới hạn |
| `created_by` | uuid | không |  | FK → users(id) ON DELETE RESTRICT | Admin tạo |
| `created_at` | timestamptz | không | `now()` |  | Thời điểm tạo |
| `updated_at` | timestamptz | có |  |  | Lần sửa gần nhất |

Không có index phụ.

## `app_settings`

Cấu hình vận hành sửa được trên giao diện; không có dòng thì dùng giá trị trong `application.yml`. Migration: V11. Chưa có `@Entity` (truy cập bằng JDBC).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `key` | varchar(100) | không |  | PK | Khóa cấu hình (khác các bảng khác, không dùng `id`) |
| `value` | varchar(200) | không |  |  | Giá trị |
| `updated_by` | uuid | có |  | FK → users(id) ON DELETE SET NULL | Admin sửa gần nhất |
| `updated_at` | timestamptz | không | `now()` |  | Thời điểm sửa gần nhất |

Danh sách khóa cấu hình hợp lệ chưa xác minh (xem `SettingsService`).

## `login_events`

Lịch sử đăng nhập của tài khoản quản trị (thành công và thất bại); giữ 90 ngày, dòng cũ hơn bị xóa khi ghi dòng mới. Migration: V11. Chưa có `@Entity` (truy cập bằng JDBC).

| Cột | Kiểu | Null | Mặc định | Ràng buộc | Mô tả |
|---|---|---|---|---|---|
| `id` | uuid | không | `gen_random_uuid()` | PK | Khóa chính |
| `user_id` | uuid | không |  | FK → users(id) ON DELETE CASCADE | Tài khoản đăng nhập |
| `at` | timestamptz | không | `now()` |  | Thời điểm |
| `outcome` | varchar(20) | không |  | CHECK outcome IN ('SUCCESS','BAD_PASSWORD','TEMP_LOCKED','DISABLED') | Kết quả |
| `ip` | varchar(45) | có |  |  | Địa chỉ IP |
| `user_agent` | varchar(255) | có |  |  | User-Agent |

Index: `idx_login_events_at`: `(at DESC)`.
