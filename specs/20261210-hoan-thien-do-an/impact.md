# Phân tích ảnh hưởng: hoàn thiện đồ án (quản trị, deploy, đọc phản hồi)

Ngày 2026-12-10, worktree từ `origin/main`. `M` = `backend/src/main/java/com/example/interviewpractice`, `F` = `frontend/src`. Mục `[nhớ]` là hiểu biết nền, chưa tra nguồn.
Mẫu tham chiếu: bố cục theo prompt của vai phân tích ảnh hưởng và skill `spec-format` (M1).

## Điểm thay đổi gốc
| # | Thành phần | File/Symbol | Lý do phải đổi |
|---|---|---|---|
| C1 | API người dùng: danh sách, khoá, mở khoá | mới, dưới `/admin/users`; cột có sẵn `M/entity/User.java:30,55,57` | AC-24, 26, 27, 30 |
| C2 | Đăng nhập | `M/service/AuthService.java:84-111` | AC-28: nay `LOCKED` luôn trả 401 và còn cộng lần sai (`:100-103`) |
| C3 | Thống kê, chi tiết người dùng | `M/service/AnalyticsService.java` (`overview:54`, `userActivity`, `exportCsv`) | AC-25, 32 |
| C4 | Bật lại câu ẩn | `M/service/AdminQuestionService.java`, `M/controller/AdminQuestionController.java:33-69` | AC-31; chưa có đường đặt lại `ACTIVE` |
| C5 | Admin đầu tiên | tài liệu deploy (hoặc runner mới) | AC-33 |
| C6 | Deploy | `backend/Dockerfile` (nhánh 131), `application.yml`, cấu hình frontend (chưa có), CI | AC-11..15 |
| C7 | Đọc phản hồi bằng trình duyệt | `F/pages/ResultsPage.jsx:342-400`, `F/api/practice.js:27-28` | AC-7, 9 |

**Không cần migration** cho C1-C4, C7: `status`, `locked_until`, `failed_login_count` đã có (`V1__init.sql:16-18`); `audit_logs` đủ cột (`V1__init.sql:134-141`). Vì `ddl-auto: validate`, mọi thay đổi entity ngoài dự kiến phải kèm `V6`.

## Ảnh hưởng lan truyền

### (a) Quản trị người dùng và khoá
| # | Bị ảnh hưởng | Loại | Bằng chứng | Rủi ro | Cần làm |
|---|---|---|---|---|---|
| A1 | Token đang phát hành: **bị chặn ngay ở request kế tiếp** (401). Không cần sửa filter | code | `M/security/JwtAuthenticationFilter.java:41-47` đọc user từ DB mỗi request | Thấp | Test: lấy token, khoá, gọi lại nhận 401 |
| A2 | Mở khoá làm **token cũ chưa hết hạn dùng lại được** (tối đa 24 giờ) | hành vi | filter chỉ xét `status`; `jwt.expiration-hours: 24` | TB | Xem Q1 |
| A3 | Client bị khoá giữa lúc ghi âm/upload: 401 rồi đăng xuất, có thể mất bản ghi chưa nộp | client | `F/api/client.js:56,79`; `F/auth/AuthContext.jsx:17` | Thấp | Chấp nhận; lý do khoá chỉ hiện khi đăng nhập lại (AC-28) |
| A4 | Phiên `PROCESSING` của người bị khoá vẫn chấm tiếp, vẫn tốn quota | async | grep `LOCKED/ACTIVE` trong `M` chỉ thấy filter, auth, reset, câu hỏi; không thấy ở `ScoringPipeline` | Thấp | Chấp nhận, ghi vào tài liệu |
| A5 | Đăng nhập: phải tách "sai mật khẩu" khỏi "không ACTIVE"; đúng mật khẩu + `LOCKED` trả 403 `ACCOUNT_DISABLED`, không gọi `registerFailure` | API | `AuthService.java:94-104` | Cao | Giữ thứ tự khoá tạm trước (429). Người bị khoá mà đang khoá tạm sẽ thấy 429, không thấy 403 |
| A6 | Hai loại khoá dễ lẫn: `ACCOUNT_LOCKED` (429, khoá tạm) và `ACCOUNT_DISABLED` mới. `LoginPage` chưa có nhánh 403 | client | `AuthService.java:95`; `F/pages/LoginPage.jsx:44-45` | TB | Thêm nhánh và câu thông báo riêng |
| A7 | Mở khoá phải xoá `lockedUntil`, `failedLoginCount` (AC-26); ghi trạng thái nên khoá dòng như đăng nhập để không ghi đè nhau | data | `AuthService.java:86` (`findByEmailForUpdate`); `PasswordResetService.reset` làm tương tự | TB | Thêm truy vấn khoá theo id. "Đặt đúng trạng thái đang có" không được xoá khoá tạm nếu coi là no-op (AC-27) |
| A8 | Quên mật khẩu: đã an toàn. Người `LOCKED` không nhận mail, token cũ bị từ chối `INVALID_TOKEN` | flow | `M/service/PasswordResetService.java`: `requestReset`, `reset` lọc `ACTIVE` | Thấp | Không sửa; thêm test. Mở khoá trong 30 phút thì token cũ dùng lại được |
| A9 | Tài khoản "Hệ thống": id `...0001`, role `ADMIN`, `LOCKED`, mật khẩu `!disabled`, là `created_by` của câu seed | data | `V2__seed_questions.sql:13-14`; FK `ON DELETE RESTRICT` `V1__init.sql:38` | TB | Loại theo id cố định ở danh sách, chi tiết (404), đổi trạng thái (404, kiểm trước luật "không khoá admin"), overview, CSV. Không xoá. Đăng nhập vẫn 401 |
| A10 | Số liệu: `COUNT(*) FROM users` và CSV đều **tính cả "Hệ thống"** (CSV không có `WHERE`) | data/API | `AnalyticsService.java:54`, `exportCsv` | TB | Sửa cả hai; số trên dashboard giảm 1 so với trước |
| A11 | Chi tiết người dùng đang trả `recentSessions` kiểu `PracticeSessionResponse` dùng chung và không chặn id "Hệ thống" | API | `userActivity`; `M/dto/UserActivity.java:9-10` | TB | AC-25 cần vai trò, trạng thái, ngày tạo, nội dung câu hỏi, ngành, loại: mở rộng DTO. Kiểm trường của `PracticeSessionResponse` (chưa xác minh); tạo DTO riêng cho admin để không đổi hợp đồng của thí sinh |
| A12 | Hợp đồng: endpoint mới, mã `ACCOUNT_DISABLED`, `CANNOT_LOCK_SELF`, `CANNOT_LOCK_ADMIN`, 403 ở `/auth/login` | API | `docs/api/openapi.yaml:66,94,1066` | Cao | PR hợp đồng riêng trước code |
| A13 | Phân quyền: `/admin/**` đã chặn theo vai trò, role lấy từ DB. Không sửa `SecurityConfig` | config | `SecurityConfig.java:47`; `JwtAuthenticationFilter.java:50` | Thấp | Đặt đúng tiền tố; test 401/403 cho từng endpoint mới (AC-29) |
| A14 | Audit: hàm `audit()` là private, gắn loại đối tượng câu hỏi | code | `AdminQuestionService.java` (`audit`) | TB | Tách dùng chung hoặc viết tương tự; ghi trong cùng transaction để thất bại không để lại dòng (AC-30) |
| A15 | Giá trị trạng thái không hợp lệ phải trả 400 | API | AC-27 | Thấp | Kiểm `GlobalExceptionHandler` xử lý lỗi đọc JSON enum (chưa xác minh) |
| A16 | Admin đầu tiên: không có cơ chế; không nâng được tài khoản "Hệ thống" | config | `V2:13-14` | TB | Mặc định D1 |

### (b) Bật lại câu đã ẩn
| # | Bị ảnh hưởng | Loại | Bằng chứng | Rủi ro | Cần làm |
|---|---|---|---|---|---|
| B1 | Thí sinh thấy và chọn lại được ngay, không phải sửa phía thí sinh | flow | `QuestionService.java:60,67`; `PracticeSessionService.java:73` lọc `ACTIVE` | Thấp | Test ẩn → bật lại → tạo phiên được |
| B2 | `PUT /admin/questions/{id}` không đổi trạng thái (`apply` không đặt `status`) nên cần endpoint mới | API | `AdminQuestionService.apply`; `openapi.yaml:699` | TB | Endpoint riêng, ghi audit hành động mới; câu không tồn tại trả 404; đang `ACTIVE` trả 200, không ghi log |
| B3 | Chỉ mục trùng nội dung: nếu chỉ áp cho câu `ACTIVE` thì bật lại có thể vướng 409 | data | `AdminQuestionService.save` (`DUPLICATE_INDEX`) | Thấp | Đọc định nghĩa chỉ mục (chưa xác minh) |
| B4 | Nút "Hiển thị lại" nằm đúng file PR #23 sửa nhiều | client | `AdminQuestionsPage.jsx` (+/-115 dòng trên nhánh 162) | TB | Làm sau khi merge PR #23 |

### (c) Deploy Render miễn phí + S3
| # | Bị ảnh hưởng | Loại | Bằng chứng | Rủi ro | Cần làm |
|---|---|---|---|---|---|
| C-1 | `DATABASE_URL` đưa thẳng làm JDBC URL, không có khoá username/password. Chuỗi `postgres://user:pass@host/db` Render cấp `[nhớ]` sẽ không chạy | config | `application.yml` `spring.datasource.url` | **Cao** | Đặt `jdbc:postgresql://host:5432/db?user=..&password=..` (mã hoá ký tự đặc biệt) |
| C-2 | Thiếu biến không có mặc định thì không khởi động: `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, `FPT_AI_API_KEY`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`. Nên đặt thêm `FRONTEND_BASE_URL`, `AWS_S3_BUCKET`, `AWS_REGION`, `GEMINI_LLM_MODEL`, `GEMINI_STT_MODEL`, `GEMINI_CHECK_MODEL` | config | `application.yml` | Cao | Bảng biến trong tài liệu deploy; khoá IAM chỉ put/get một bucket riêng tư |
| C-3 | Frontend gọi `/api` tương đối, backend chưa bật CORS, backend nằm dưới context-path `/api` | API | `F/api/client.js:4`; `SecurityConfig.java:37-38` | Cao | Ưu tiên Static Site + rewrite `/api/*` sang backend, rồi `/*` về `/index.html` (đúng thứ tự). Khi đó không sửa code. Kiểm upload 10MB và thời gian chờ qua rewrite (chưa xác minh). Phương án CORS phải thêm biến base URL ở frontend và `CorsConfigurationSource` |
| C-4 | RAM: `MaxRAMPercentage=75` trên máy 512MB `[nhớ]` cho heap khoảng 384MB, còn khoảng 128MB cho metaspace, thread, bộ nhớ native | config | Dockerfile nhánh 131 `JAVA_TOOL_OPTIONS`; audio giữ dạng `byte[]` (`PracticeSessionService.java:98-100`, `ScoringPipeline.java:101`), executor tối đa 4 | **Cao** | Thử container `--memory=512m` với vài lượt chấm audio lớn; nếu OOM thì hạ % (ghi đè bằng env), giảm `executor.core/max` |
| C-5 | Ngủ máy: hàng đợi trong bộ nhớ mất; phiên `PROCESSING` thành `FAILED SERVER_RESTART` khi thức, chấm lại được; sweep không chạy lúc ngủ nhưng `recover()` bù | async | `M/service/SessionRecoveryRunner.java` | Thấp | Đáp ứng AC-13; thử một lần. Chấm tối đa 300s, ngắn hơn ngưỡng ngủ 15 phút |
| C-6 | Khởi động nguội khoảng 1 phút: request đầu chậm hoặc lỗi | client | requirements "Đối chuẩn web" | TB | Trạng thái chờ/"Thử lại" (AC-6); đánh thức trước demo |
| C-7 | Mail đặt lại mật khẩu: Render miễn phí có thể chặn cổng SMTP 25/465/587 `[nhớ]`; không cấu hình mail thì link chỉ ghi ra log | flow | `application.yml` `spring.mail`; `PasswordResetService.requestReset` | **Cao** (AC-12) | Kiểm tài liệu Render trước; nếu chặn: cổng khác của nhà cung cấp, API HTTP, hoặc ghi là hạn chế. Link trong log chứa token, hạn chế người xem log |
| C-8 | Nhánh 131 chỉ thêm 2 file; chưa build thử; build bỏ test; không có health endpoint | config | `Dockerfile`, `.dockerignore` | TB | Build thử; thêm job CI build image (AC-15). `.dockerignore` đã loại `.env` |
| C-9 | `LocalAudioStorage` đang chưa commit: nếu thành mặc định, audio ghi đĩa Render sẽ mất khi ngủ | config | `facts.md`; trên main chỉ có `S3AudioStorage` | Cao | Sau khi commit, kiểm khoá chọn storage và đặt S3 trên Render |
| C-10 | Postgres miễn phí hết hạn 30 ngày: mất cả admin, tài khoản demo | data | requirements "Đối chuẩn web" | Cao | Tạo gần ngày bảo vệ; script dựng lại admin và dữ liệu demo |
| C-11 | Chạy local đang trỏ cùng bucket mặc định sẽ trộn file dev và thật | config | `application.yml` `AWS_S3_BUCKET` | Thấp | Bucket riêng cho deploy; lifecycle theo D4 |

### (d) Giọng đọc trình duyệt thay `/feedback/audio`
| # | Bị ảnh hưởng | Loại | Bằng chứng | Rủi ro | Cần làm |
|---|---|---|---|---|---|
| E1 | Bỏ `getFeedbackAudio`, thẻ `<audio>`, thông báo 502; thay bằng `speechSynthesis` | client | `ResultsPage.jsx:342-400`; `F/api/practice.js:27-28` | TB | Danh sách giọng nạp bất đồng bộ (`voiceschanged`); khoá nút khi không có `vi`; dừng khi rời trang. Chrome có thể ngắt đoạn đọc dài `[nhớ]`: chia câu |
| E2 | Hợp đồng còn endpoint và trường `ttsAudioUrl` không dùng | API | `openapi.yaml:522,1315,1432`; `M/dto/ScoreResultDto.java:32` | Thấp | Bỏ endpoint khỏi openapi; giữ hoặc bỏ trường trong một PR hợp đồng. Giữ cột `tts_audio_key` và bộ đếm `tts` để khỏi migration |
| E3 | `FPT_AI_API_KEY` vẫn bắt buộc | config | `application.yml` `ai.fpt.api-key` | Thấp | Đặt giá trị giả khi deploy (cần thử) hoặc gỡ cấu hình |

## Luồng nghiệp vụ liên quan
- Quản trị (`docs/knowledge/flows/admin.md`): thêm danh sách → chi tiết → khoá/mở; ẩn → bật lại.
- Đăng nhập, quên mật khẩu: A5, A6, A8, C-7.
- Ghi âm → upload → chấm: A3, A4, C-4, C-5. Xem kết quả: E1.

## Tương thích ngược và dữ liệu cũ
- Không cần backfill. Tài khoản `LOCKED` duy nhất do seed là "Hệ thống".
- `/auth/login` thêm 403: client cũ rơi vào lỗi chung, nên merge backend và `LoginPage` gần nhau.
- Câu đã ẩn trước đây bật lại được ngay.
- Số người dùng trên dashboard, CSV giảm do loại "Hệ thống".

## Thứ tự merge và điểm xung đột
Nhánh `162-giao-dien-admin` (giả định là PR #23): `merge-tree` với `origin/main` không xung đột; 16 file, không có backend. Nhánh 159 chỉ thêm `GoldSetRunner.java`.

| Bước | Việc | Lý do |
|---|---|---|
| 1 | Commit/ship thay đổi ở checkout chính | Chạm `openapi.yaml`/`docs/api`, `application.yml`, `config`, `S3*` là các file C1-C7 cần |
| 2 | Merge PR #23 | Đổi `App.jsx`, `AppLayout`, `AdminLayout` (menu), xoá `AdminTabs`, `AdminQuestionsPage`, `AdminAnalyticsPage`, `Modal`, `ConfirmDialog` |
| 3 | Merge nhánh 131, 159 | Độc lập; làm sau hay trước bước 2 đều được |
| 4 | PR hợp đồng openapi (A12, B2, E2) | Quy ước đổi contract bằng PR riêng |
| 5 | Backend 1b | Song song bước 2 được, không đụng file |
| 6 | Giao diện 1b, C7 | Sau PR #23. `ResultsPage`, `LoginPage` không nằm trong PR #23 |

Điểm có thể xung đột với phần chưa commit (chỉ theo danh sách trong `facts.md`, chưa xem diff): `application.yml`, `S3*`, `Gemini*`, `PromptBuilder`, `RubricConfig`, cấu hình mới của Groq/LocalAudioStorage (có thể thêm biến môi trường bắt buộc), `docs/api`.

## Vùng thiếu test (cần bổ sung)
- Sẵn có cần xem lại/mở rộng: `AuthServiceTest` (hành vi `LOCKED` ở đăng nhập), `JwtAuthenticationFilterTest`, `PasswordResetServiceTest`, `AdminAnalyticsIntegrationTest` (số người dùng, CSV).
- Mới: khoá rồi gọi bằng token cũ; bảng mã lỗi AC-27; 403/401 của AC-28; 404 cho "Hệ thống"; audit AC-30; bật lại câu.
- Chưa có: test frontend (0 file), build Docker trong CI, thử tải bộ nhớ, thử rewrite trên bản deploy.

## Mặc định áp dụng
| Mã | Mặc định | Hệ quả | Gõ để sửa |
|---|---|---|---|
| D1 | Admin đầu tiên: đăng ký qua giao diện rồi `UPDATE users SET role='ADMIN' WHERE email=...` theo tài liệu | Không thêm code, mật khẩu không vào repo, chạy lại không tạo trùng; cần truy cập database; đăng nhập lại để giao diện nhận vai trò | `D1: bootstrap bằng biến môi trường` |
| D2 | Cùng origin bằng rewrite, không bật CORS | Phụ thuộc rewrite của Render, phải thử | `D2: tách origin + CORS` |

## Câu hỏi mở

### Q1
- **ID**: Q1
- **Vị trí**: `M/security/JwtAuthenticationFilter.java:46`; AC-26
- **Bối cảnh**: Khoá chặn token ngay, nhưng mở khoá thì token cũ còn hạn dùng lại được; cần biết có chấp nhận không.
- **Phương án**: A) chấp nhận, không đổi gì; B) thêm phiên bản token trên `users` (migration `V6`, sửa `JwtService` và filter, mọi người đăng nhập lại một lần), đảo ngược bằng migration mới
- **Đề xuất**: A — **Lý do**: AC-26 chỉ đòi chặn khi bị khoá và đăng nhập được sau khi mở; token sống tối đa 24 giờ
- **Nếu chọn sai**: token đã lộ dùng lại được sau khi mở khoá; làm B sau
- **Mức chặn**: không
- **Thuật ngữ**: token là "vé" đăng nhập trình duyệt giữ để khỏi nhập lại mật khẩu

## Chưa xác minh
- Chạm trần tool-use, chưa đọc: định nghĩa chỉ mục trùng câu hỏi (B3), trường của `PracticeSessionResponse` (A11), `GlobalExceptionHandler` (A15), `README.md`, `.env.example`, `.github/workflows/ci.yml`, cách `mvnw` được checkout (CRLF trên Windows có thể làm hỏng `docker build` local).
- Không có công cụ web trong lượt này: các mục `[nhớ]` (định dạng URL database, RAM 512MB, chặn SMTP, rewrite, Chrome ngắt giọng đọc) cần tra tài liệu chính thức trước khi thiết kế deploy.
- Chưa build image, chưa chạy test, chưa xem diff phần chưa commit, chưa xác nhận PR #23 đúng là nhánh 162, chưa đọc diff PR #26, #27.

## Tri thức cần cập nhật
- `docs/knowledge/tech-debt.md`: "chưa có audit log" sai với thao tác câu hỏi (`AdminQuestionService.audit`); thêm "token cũ sống lại sau mở khoá" nếu chọn Q1-A.
- Chưa có `docs/knowledge/infrastructure.md`: ghi nơi cất cấu hình Render, S3 khi tạo.
