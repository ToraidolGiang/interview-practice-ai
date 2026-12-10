# Thiết kế: Lộ trình hoàn thiện đồ án

Ngày 2026-12-10. `M` = `backend/src/main/java/com/example/interviewpractice`, `F` = `frontend/src`.
Mẫu tham chiếu: `docs/Ke_Hoach_Coding.md` mục 2 (phân vai; M1) · `docs/knowledge/conventions.md` (`QuestionController` / `QuestionApiIntegrationTest`; M1) · `origin/docs/de-xuat-api-quan-ly-tai-khoan:docs/api/De_Xuat_API_Quan_Ly_Tai_Khoan.md` mục 3–5 (hợp đồng admin; M3) · https://render.com/docs/free (hạn mức; M1).
Thiết bị đích: laptop 1366×768, điện thoại 390px, Chrome. Loại màn hình: công cụ làm việc.

## Tóm tắt giải pháp
Gom việc dở vào `main`, rồi chạy song song đợt 1 (luồng chính, chủ yếu frontend) và đợt 1b (quản trị, backend trước, giao diện sau). Thử triển khai sớm ngay trong đợt 0 vì đó là phần nhiều ẩn số nhất. Deploy Static Site có rewrite + Web Service Docker + Render Postgres + S3. Đo và viết báo cáo chạy nền từ đầu. Chỉ 1b cần code backend mới, không cần migration.

## Phản biện yêu cầu và thứ tự
| Mã | Vấn đề | Bằng chứng | Xử lý trong kế hoạch |
|---|---|---|---|
| P1 | "Tuấn Anh" và "Vũ" nhiều khả năng là **một người**: nhóm 2 người, không phải 3 (D5 sai) | `docs/Ke_Hoach_Coding.md` mục 2 ("Tuấn Anh Vũ"); Jira assignee "Tuan Anh Vu" (`jira-open.txt`) | Lập cho 2 người: **G** = Giang, **V** = Tuấn Anh Vũ (giả định là AnhVuu215). Có người thứ ba thì giao T29, T32, T35, T37 |
| P2 | Đợt 2 không nên đợi đợt 1b | Rewrite, RAM 512MB, thời gian khởi động chưa thử lần nào | T23 thử deploy ngay trong đợt 0 |
| P3 | Đo không nên đợi đợt 3 | Quota theo ngày; còn 30 lượt Groq (`facts.md`) | T30, T31 chạy từ đợt 0 |
| P4 | Test frontend (AC-20) để đợt 3 là muộn | 0 file test (`explore.md`) | T14 nằm ở đợt 1 |
| P5 | Phải chốt model chấm trước khi đo và deploy | `application.yml` mặc định `gemini-3.8-flash`, bộ đo chạy `gemini-3.5-flash` (requirements R1) | T6 là cổng trước T31, T33 |
| P6 | AC-18 (≤12 giây) khó đạt trên 0.1 CPU (suy luận, M4) | Hạn mức Render | Đo thử sớm ở T23; không đạt thì ghi hạn chế như AC-18 cho phép |
| P7 | Ablation 4 cấu hình chưa thiết kế, là việc dễ trượt nhất | `facts.md` | Đứng đầu danh sách cắt |

## Phương án đã cân nhắc

### QĐ1. Phục vụ frontend và `/api`
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. Static Site + rewrite `/api/*` | Không sửa code; giao diện tải ngay cả khi backend ngủ; cùng origin | Tài liệu cho phép đích là URL đầy đủ nhưng không nói có proxy POST/multipart, header, thời gian chờ | **Chọn (phải thử trước)** |
| B. Đóng gói vào Spring Boot | Một dịch vụ, cùng origin chắc chắn | Context-path `/api` buộc đổi tiền tố controller, matcher, test; giao diện cũng chờ khởi động nguội | Không |
| C. Tách origin + CORS | Cơ chế chuẩn, không phụ thuộc rewrite; token đi bằng header | Sửa `SecurityConfig`, `client.js`, thêm biến môi trường | Dự phòng (T25) |

**Lý do chọn:** A không tốn code; nếu hỏng, C nhỏ và độc lập. B đắt nhất vì context-path. Cấu hình A theo thứ tự: `/api/*` → `https://<backend>.onrender.com/api/*`, rồi `/*` → `/index.html`; file tĩnh có sẵn được ưu tiên trước rule.

T23 phải kiểm đủ: đăng nhập (header `Authorization` đi qua), upload gần 10MB, tải CSV, tải lại đường dẫn con, và gọi API khi backend đang ngủ (Render trả trang "loading" cho trình duyệt; xem `client.js` có báo lỗi đúng, không coi là thành công).

### QĐ2. Database
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. Render Postgres miễn phí | Cùng nhà cung cấp, hạn mức đã kiểm | Hết hạn sau 30 ngày + 14 ngày ân hạn; 1 GB; không sao lưu; mỗi workspace 1 database | **Chọn** |
| B. Postgres miễn phí của bên khác | Có thể không hết hạn | Chưa xác minh điều khoản trong lượt này; thêm tài khoản, thêm độ trễ mạng | Không (xét lại nếu quy trình A quá phiền) |
| C. Gói trả phí | Không lo hết hạn | Tốn tiền; giá database chưa tra | Chỉ khi Giang muốn |

**Lý do chọn:** đúng quyết định cổng 1 và là phương án duy nhất đã kiểm được. Quy trình bắt buộc: ghi ngày tạo vào `docs/knowledge/infrastructure.md`; `pg_dump` sau mỗi buổi người dùng thử và trước ngày demo; dump chứa dữ liệu người dùng thử, không commit.

**Đổi database** (khi ngày demo vượt ngày tạo + 30, hoặc hạn còn dưới 7 ngày thì làm sớm). Gói miễn phí chỉ cho 1 database mỗi workspace nên phải xoá cũ trước khi tạo mới; làm đúng thứ tự:
1. `pg_dump` database đang chạy.
2. Khôi phục thử vào Postgres local, chạy app trỏ vào đó và đăng nhập được.
3. Giang đồng ý xoá.
4. Xoá database cũ.
5. Tạo database mới, ghi ngày tạo và ngày hết hạn vào `infrastructure.md`.
6. Khôi phục từ dump.
7. Đổi `DATABASE_URL` (và `SPRING_DATASOURCE_USERNAME`, `_PASSWORD`), deploy tay.
8. Kiểm đăng nhập admin và tài khoản demo.

Database của T23 là database bỏ đi: ghi ngày hết hạn vào `infrastructure.md` và phải xoá (Giang đồng ý) trước khi tạo database chính thức.

### QĐ3. Lưu audio
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. S3 (`S3AudioStorage` có trên `main`) | Bền; đã duyệt ở cổng 1 | Cần tài khoản AWS, khoá IAM; chi phí chưa tra | **Chọn** |
| B. Đĩa máy chủ (`LocalAudioStorage`, chưa commit) | Không cần tài khoản | Mất file khi ngủ, trái AC-13 | Chỉ cho chạy local và demo dự phòng |
| C. Lưu trong Postgres | Một chỗ, một bản sao lưu | Viết code mới; ăn 1 GB; mất cùng database | Không |

**Lý do chọn:** A đạt AC-13 mà không viết code. Khi merge T1 phải bảo đảm mặc định vẫn là S3. Bucket riêng, chặn public, IAM chỉ put/get bucket đó, lifecycle theo D4.

### QĐ4. Mail quên mật khẩu
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. SMTP cổng không bị chặn (2525) của nhà cung cấp | Chỉ đổi biến `SPRING_MAIL_*` | Việc 2525 được phép là suy luận từ danh sách chặn 25/465/587, chưa xác minh | **Chọn, thử ở T23** |
| B. API HTTPS của nhà cung cấp | Render xác nhận chạy được ở gói miễn phí | Sửa `MailService`, thêm khoá, test | Dự phòng (T28) |
| C. Gói trả phí rồi dùng 587 | Không sửa code | Tốn khoảng 7 USD/tháng (kết quả tìm kiếm, M3) | Chỉ khi Giang muốn |
| D. Chỉ ghi link ra log | Không làm gì | Người dùng không tự đặt lại được; log chứa token | Phương án cuối khi chỉ còn 3 tuần, ghi là hạn chế |

**Lý do chọn:** A rẻ nhất; thử mất ít công và có B chắc chắn phía sau.

## Thay đổi chi tiết theo thành phần

### Đợt 1b, backend (theo mẫu `QuestionController`)
| Thành phần | Thay đổi |
|---|---|
| `M/service/AuditService.java` (mới) | Tách từ `AdminQuestionService.audit` (`:142-149`), nhận loại đối tượng; gọi trong cùng transaction (AC-30) |
| `AdminQuestionService`, `AdminQuestionController` | `restore(id, admin)`: `HIDDEN` → `ACTIVE` bằng UPDATE có điều kiện; đang `ACTIVE` trả 200 không ghi log; không tồn tại trả 404. Index `uq_questions_position_content` (`V1__init.sql:40`) áp cho mọi dòng nên bật lại không thể trùng |
| `M/service/AuthService.java:84-111` | Giữ thứ tự khoá tạm (429) trước. Sai mật khẩu: `registerFailure` + 401. Đúng mật khẩu nhưng không `ACTIVE`: 403 `ACCOUNT_DISABLED`, không cộng lần sai |
| `M/service/SystemAccount.java` (mới) | Hằng id tài khoản "Hệ thống" (`V2__seed_questions.sql:13-14`) |
| `M/service/AnalyticsService.java:54,101-110` | Loại id hệ thống ở overview và CSV; `userActivity` (`:82-100`) trả 404 cho id đó |
| `AdminUserController`, `AdminUserService` (mới) | Danh sách (JDBC như `AnalyticsService`, `ILIKE` tham số hoá và escape `%`, `_`; `ORDER BY last_at DESC NULLS LAST, id`; 20/trang) và đổi trạng thái |
| `UserRepository` | `findByIdForUpdate` (khoá dòng như `findByEmailForUpdate`, `:27-30`) |
| `UserActivity`, `AdminSessionSummary` (mới) | Chi tiết người dùng dùng DTO riêng, không dùng `PracticeSessionResponse` vì record này chứa `audioUrl` (khoá S3) và `feedback` (AC-25) |

Thứ tự kiểm khi đổi trạng thái: 400 giá trị sai → 404 không tồn tại hoặc "Hệ thống" → 409 `CANNOT_LOCK_SELF` → 409 `CANNOT_LOCK_ADMIN` → trùng trạng thái: 200, không đổi gì → cập nhật; mở khoá xoá `lockedUntil`, `failedLoginCount`; ghi audit.

### Frontend
| Việc | File |
|---|---|
| Đọc phản hồi bằng `speechSynthesis`: chờ `voiceschanged`, khoá nút kèm giải thích khi không có giọng `vi`, chia câu, `cancel()` khi rời trang | `F/pages/ResultsPage.jsx:342-400`, `F/utils/speech.js` (mới), bỏ `getFeedbackAudio` ở `F/api/practice.js:27` |
| Gỡ chức năng giả (AC-7): route và link `/upgrade`; form ở Settings/Profile không gọi API (4 trang này không import `../api`) | `F/App.jsx:45-46`, `AppLayout.jsx:119`, `DashboardPage.jsx:246`, `ProfilePage.jsx:154`, `SettingsPage.jsx` |
| Thông báo trước khi ghi âm: giọng nói được lưu và gửi cho nhà cung cấp AI, thời hạn xoá | `PracticePage.jsx` |
| Trang Người dùng, chi tiết, hộp xác nhận khoá | mới; dùng `Pagination`, `ConfirmDialog`, `Modal` và `AdminLayout` của PR #23 |
| Nút "Hiển thị lại"; thông báo 403 khi đăng nhập | `AdminQuestionsPage.jsx`, `LoginPage.jsx:44-45` |

### Triển khai
Không đổi code nếu QĐ1-A và QĐ4-A đạt. Kết nối database dùng 3 biến: `DATABASE_URL` = `jdbc:postgresql://host:5432/db` (không chứa thông tin đăng nhập; `application.yml:10`), `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD` (Spring Boot tự đọc, không sửa code; T23 thử). Deploy tay: đặt Auto-Deploy = Off cho cả Web Service và Static Site ngay khi tạo (mặc định của Render là On Commit), mỗi lần deploy do Giang bấm Manual Deploy; không deploy trong buổi người dùng thử. Dockerfile nhánh 131 đặt `MaxRAMPercentage=75`; trên 512 MB thử trước, nếu thiếu bộ nhớ thì ghi đè bằng env `JAVA_TOOL_OPTIONS` và `APP_SCORING_EXECUTOR_CORE`, `_MAX`. `FPT_AI_API_KEY` đặt giá trị giả (chưa có client TTS). Admin đầu tiên: đăng ký qua giao diện rồi `UPDATE users SET role='ADMIN' WHERE email=...` (impact D1).

## Hợp đồng (API) — trước và sau
Một PR hợp đồng riêng (T8) trước code.

| API | Trước | Sau |
|---|---|---|
| `GET /admin/users?q&status&page&size` | không có | `{content:[{id,fullName,email,role,status,createdAt,totalSessions,averageScore,lastPracticeAt}],page,size,totalElements,totalPages}` |
| `PATCH /admin/users/{userId}/status` | không có | body `{status: ACTIVE|LOCKED}`; 200/400/401/403/404/409 |
| `GET /admin/analytics/users/{userId}` | có `recentSessions` kiểu chung | thêm `role,status,createdAt`; phiên: câu hỏi, ngành, loại, trạng thái, điểm, thời điểm; tối đa 10 |
| `POST /admin/questions/{id}/restore` | không có | 200 `AdminQuestionDto`; 404 |
| `POST /auth/login` | 200/401/429 | thêm 403 `ACCOUNT_DISABLED` |
| `/practice-sessions/{id}/feedback/audio` (`openapi.yaml:522`) | có trong hợp đồng, không có code | xoá; giữ trường `ttsAudioUrl` và cột DB |

## Dữ liệu và migration
Không có migration (`status`, `locked_until`, `failed_login_count`, `audit_logs` đã có). Không backfill. Số người dùng trên dashboard và CSV giảm 1 so với trước.

## Bảo mật · Hiệu năng · Đồng thời
- `/admin/**` đã chặn theo vai trò (`SecurityConfig.java:47`); test 401/403 cho từng endpoint mới.
- Khoá có hiệu lực ngay request kế tiếp (filter đọc DB). Token cũ dùng lại được sau mở khoá: chấp nhận (impact Q1-A), ghi vào `tech-debt.md`.
- Phiên đang chấm của người bị khoá vẫn chạy tiếp và vẫn tốn quota.
- Danh sách người dùng là một truy vấn gộp, không N+1.
- Bí mật chỉ ở biến môi trường Render. Trước mọi PR của T1: soát khoá, `.env`, và dữ liệu `data/eval` (ghi âm người thật cần được đồng ý).
- Observability: dùng log Render. Không thêm actuator; đánh thức bằng một request bất kỳ vào `/api` (401 cũng đánh thức).

## Tương thích ngược, rollout và rollback
- 403 mới ở đăng nhập: merge T16 và T21 gần nhau.
- Rollback app: Render cho quay lại 2 bản deploy gần nhất. Dữ liệu: khôi phục từ dump.
- Đóng băng bản demo (đợt 4): gắn tag, xác nhận Auto-Deploy vẫn Off, chỉ deploy tay khi sửa lỗi chặn.
- Dự phòng demo: bản chạy local, tài khoản có phiên đã chấm, video (AC-14).

## Chia đợt, cổng và lịch tương đối
Chi tiết WP ở `tasks.md`. W1 = tuần đầu, W-cuối = tuần nộp. Cỡ S/M/L là ước lượng.

| Đợt | Khi nào (3 tuần / 8 tuần) | Cổng ra kiểm được | Phụ thuộc |
|---|---|---|---|
| 0 | W1 đầu / W1 | `git status` ở checkout chính không còn mục chưa xử lý; PR #23, #26, #27 và nhánh 131, 159 đã merge hoặc đóng; CI `main` xanh; Jira khớp; SRS, User_Story, Use Case, Proposal khớp `fr-matrix.md` (T5) | — |
| 1 | W1–W2 / W2–W3 | 3/3 phiên giọng thật `SCORED` (ghi sessionId); bảng bấm hết nút không 404; test frontend chạy trong CI | T1, T2 |
| 1b | W1–W2 / W2–W4 | Test AC-24..32 xanh; kịch bản AC-23 chạy trọn trên local | backend: T1, T8; giao diện: T2 |
| 2 | thử W1, thật W2 / thử W1, thật W4 | Người ngoài làm được AC-4 trên URL HTTPS; khởi động lại vẫn còn dữ liệu; người không viết tài liệu deploy lại được | T3; cổng 1 và 1b cho bản chính thức (cập nhật bản thử T23) |
| 3 | nền từ W1, đo W2–W3 / W5–W6 | Bảng số có số mẫu, lỗi, model; 14 mẫu độ trễ; bảng lỗi người dùng; không còn lỗi chặn | T6; người dùng thử (T35): cổng 1; độ trễ (T34): T27 |
| 4 | W3 / W7–W8 | Đối chiếu báo cáo với bản deploy; mỗi người giải thích được; đã tổng duyệt; tag demo | cổng 2, 3 |

**Song song được:** T2 với T1; T23, T30, T31, T32, T37 với đợt 0 và 1; giao diện 1b rồi frontend đợt 1 (V) với backend 1b (G); người dùng thử (sau cổng 1) với phần còn lại của 1b.

**Hàng việc của V:** T2 → T20, T21 (mock theo T8) → T22 → T7, T10 → T13 → T9 → T14. Quản trị là phần không được cắt nên đứng trước; T9 (bước cắt 5) đứng sau. T31 chạy nền từ W1; T5, T32, T37, T38 làm xen.

**Thứ tự merge:** T1 → PR #23 → 131, 159 (T3) → PR #26, #27 → T8 → {T15, T16, T17} → {T18, T19}. Phía V: T20 → T21 → T22 → T10 → T13 → T9 → T14 → T26 → deploy (T27). `App.jsx` chỉ V sửa, theo PR #23 → T20 → T22 → T10; T20 không phụ thuộc T10. Backend 1b trễ thì T10 merge trước, T20 rebase sau. `ci.yml` đi theo T14 → T26.

### Nếu còn 4 tuần trở xuống: cắt theo thứ tự này (cắt từ trên xuống)
Lấy ngày bảo vệ trong W1 (Q2). Còn ≤4 tuần thì áp bước 1–3 ngay từ W1, không chờ giữa kỳ; bước 4–7 áp khi cổng 1 hoặc 1b trễ.
| Bước | Cắt | Còn lại | Ghi trong báo cáo |
|---|---|---|---|
| 1 | Ablation 4 cấu hình (T30, T33 phần AC-17) | 2 cấu hình trên tập con; không kịp thì bỏ hẳn | Hạn chế, hướng phát triển |
| 2 | Mail thật (QĐ4-B, T28) | Thử 2525; không đạt thì QĐ4-D | Hạn chế |
| 3 | Test frontend rộng (T14) | 1 test hiển thị kết quả + 1 test upload | Nêu mức phủ thật |
| 4 | Rà trạng thái mọi màn (T13) | Chỉ ghi âm, kết quả, quản trị | Liệt kê màn chưa rà |
| 5 | Nghe phản hồi (T9) | Gỡ nút, không để nút chết | Không mô tả là có |
| 6 | Người dùng thử 5 → 3 (cần Giang đồng ý) | 3 người | Ghi cỡ mẫu |
| 7 | Chi tiết người dùng (T19 phần mở rộng, T22) | Danh sách, khoá/mở, bật lại câu | Hạn chế |

Không cắt: đợt 0, AC-4, AC-8, AC-12, AC-14, AC-21, AC-22, AC-23, AC-24, và AC-26..33 (Q3 yêu cầu quản trị). Nếu deploy không xong: demo bằng bản local và nói rõ.
Bước 5 làm lệch AC-9; bước 7 làm lệch AC-25 và phần "xem một người dùng" của AC-23. Hai bước này chỉ áp khi Giang duyệt tại thời điểm đó.

## Chiến lược test (AC → test)
| AC | Loại test | Vị trí / WP | Ghi chú |
|---|---|---|---|
| 1–3 | Kiểm tay | `git status`, `gh pr list`, Jira (T1–T4) | |
| 4 | Tay, giọng thật | `evidence/dot1-luong-chinh.md` (T6) | 3/3 |
| 5, 6 | Tay + unit frontend | T7, T11, T13, T14 | giả lập lỗi, từ chối micro |
| 7 | Tay | T7, T10 | tab Network không 404 |
| 8 | Integration | `AuthorizationIntegrationTest` (T12) | 401, IDOR, 403 |
| 9 | Unit + tay | T9 | máy không có giọng `vi` |
| 10 | Tay; integration rescore đã có | T6 | |
| 24, 27, 29, 30 | Integration | `AdminUserApiIntegrationTest` (T18) | gồm token cũ sau khoá |
| 25 | Integration | `AdminAnalyticsIntegrationTest` (T19) | JSON không có `audioUrl`, `feedback` |
| 26 | Integration + tay | T18, T20 | |
| 28 | Unit | `AuthServiceTest` (T16) | |
| 31 | Integration | `AdminQuestionServiceTest` + API (T15) | ẩn → bật lại → tạo phiên |
| 32 | Integration | `AdminAnalyticsIntegrationTest` (T17) | overview và CSV |
| 33 | Tay trên database trống | T27 | |
| 11, 12, 13 | Tay trên deploy | `evidence/deploy.md` (T27) | |
| 14, 15 | Tay + CI | T26, T29 | |
| 16, 17, 18, 19 | Đo, người thật | T31, T33, T34, T35 | kiểm: số trong báo cáo khớp file kết quả |
| 20 | CI | T14 | |
| 21 | Đối chiếu SRS, báo cáo ↔ bản deploy | T5, T39 | theo `fr-matrix.md` |
| 22, 23 | Tổng duyệt | T40, T41 | |

## Rủi ro còn lại
| Mã | Rủi ro | Xử lý |
|---|---|---|
| R1 | V gánh gần hết frontend, người dùng thử và báo cáo | Cỡ việc ghi ở tasks; G nhận T14 hoặc T37 nếu trễ; T31 cần V có khoá Groq riêng |
| R2 | Quota AI hết hoặc bị người ngoài dùng | Khoá riêng cho demo; không công bố URL sớm; khoá tài khoản bằng tay |
| R3 | Phần chưa commit chạm `application.yml`, `S3*`, `Gemini*` | T1 làm trước mọi WP code |
| R4 | Chưa có ngày bảo vệ | Hỏi giảng viên ngay (Q2) |

## Giả định cần xác nhận
| Giả định | Nằm ở | Ai sửa, ở đâu | Ai xác nhận |
|---|---|---|---|
| Nhóm 2 người, AnhVuu215 = Tuấn Anh Vũ | tasks | Giang, `tasks.md` | Giang |
| 20 người/trang, 10 phiên gần đây | `AdminUserService`, `AnalyticsService` | Chưa có UI sửa; sửa code | Giang |
| 3 phiên đồng thời, 20 lượt/ngày, audio 10–180s/10MB | `application.yml` `app.*` | Chưa có UI sửa; biến môi trường Render | Giang |
| Câu "Tài khoản đã bị khoá, vui lòng liên hệ quản trị viên" | `AuthService`, `LoginPage` | Chưa có UI sửa; sửa code | PO (Giang) |
| Câu báo trước ghi âm; xoá file sau khi bảo vệ (D4) | `PracticePage.jsx`, lifecycle S3 | Sửa code; AWS Console | Giang |
| Câu giải thích khi không có giọng Việt | `ResultsPage.jsx` | Sửa code | Giang |
| Ngưỡng 5 người thử, 3/3 lần | requirements | Giang, requirements | Giang |
| V có khoá Groq và môi trường chạy bộ đo (T31) | tasks | Biến môi trường máy V | Giang |
| Model chấm dùng cho deploy và báo cáo | env `GEMINI_LLM_MODEL` | Render dashboard | Giang (T6) |

Không thêm UI cấu hình cho các giá trị trên vì ngoài phạm vi đã chốt (Q3).

## Tự phản biện
| Rủi ro / giả định yếu | Cách xử |
|---|---|
| Rewrite của Render không proxy được POST/multipart | T23 trước mọi thứ; T25 sẵn |
| Spring Boot khởi động quá chậm hoặc thiếu bộ nhớ trên 0.1 CPU/512 MB | T23 đo thời gian khởi động; chỉnh env; không đạt thì Giang quyết gói trả phí |
| Kế hoạch 3 tuần quá chặt cho 2 người | Còn ≤4 tuần: áp bước cắt 1–3 ngay từ W1; cổng 1 trễ thì áp tiếp bước 4 |

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
Tra ngày 2026-12-10.
- https://render.com/docs/free: web 0.1 CPU / 512 MB; ngủ sau 15 phút, thức khoảng 1 phút; đĩa không bền; 750 giờ/tháng; chặn cổng ra 25, 465, 587; giữ 2 bản deploy để rollback. Postgres 1 GB, hết hạn sau 30 ngày, ân hạn 14 ngày, không sao lưu, 1 database mỗi workspace.
- https://render.com/docs/redirects-rewrites: đích rewrite có thể là URL đầy đủ; file có sẵn được ưu tiên; rule khớp đầu tiên thắng. Không mô tả method, kích thước body, thời gian chờ.
- https://render.com/docs/deploys (tra 2026-12-10): auto-deploy mặc định bật (On Commit) cho dịch vụ nối nhánh; có thể chọn After CI Checks Pass hoặc Off; deploy tay bằng Manual Deploy trên Dashboard.
- https://render.com/articles/can-i-send-email-over-smtp-from-render (chỉ xem qua kết quả tìm kiếm): API HTTPS dùng được ở gói miễn phí.

## Chưa xác minh
- Cổng 2525; hành vi proxy của rewrite; thời gian khởi động và RAM thực tế; giá S3 và database trả phí.
- Chưa đọc diff phần chưa commit, PR #26, code PR #23; chưa chạy build, test, Docker.
- Settings/Profile: mới kiểm không import `../api`, chưa đọc từng nút.

## Câu hỏi mở

### Q1
- **ID**: Q1
- **Vị trí**: `tasks.md`, cột Người
- **Bối cảnh**: tài liệu và Jira cho thấy Tuấn Anh Vũ là một người; kế hoạch đang chia cho 2 người.
- **Phương án**: A) đúng 2 người, giữ nguyên; B) có người thứ ba, giao T29, T32, T35, T37
- **Đề xuất**: A — **Lý do**: có hai nguồn trong dự án
- **Nếu chọn sai**: chỉ cần gán lại người, không đổi WP
- **Mức chặn**: không
- **Thuật ngữ**: WP là một gói việc vừa một lượt làm

### Q2
- **ID**: Q2
- **Vị trí**: QĐ2, đợt 4
- **Bối cảnh**: chưa có ngày bảo vệ và tiêu chí chấm; ngày quyết định khi nào tạo database và mức cắt, tiêu chí quyết định phần nào không được thiếu.
- **Phương án**: A) Giang hỏi giảng viên ngay W1 cả ngày bảo vệ, tiêu chí chấm và việc SRS có được sửa không; B) lập theo 3 tuần cho an toàn
- **Đề xuất**: A, trong lúc chờ làm theo B — **Lý do**: Postgres miễn phí chỉ sống 30 ngày
- **Nếu chọn sai**: database hết hạn trước demo; khôi phục từ dump
- **Mức chặn**: không
- **Thuật ngữ**: dump là bản chép toàn bộ database ra file

## Kiểm tra rủi ro
- Chạm hợp đồng công khai: có · Schema/migration dữ liệu: không · Tiền/bảo mật/phân quyền: có · Lõi dùng chung nhiều module/client: có (đăng nhập, cấu hình)
- Khuyến nghị `risk: high` — đổi luồng đăng nhập, thêm quyền khoá tài khoản và lần đầu đưa lên môi trường công khai.

## Lịch sử chỉnh sửa
- 2026-12-10, theo `design-review.md`: D1 quy trình đổi database và database thử bỏ đi; D2 tắt auto-deploy từ bản chính thức (và bản thử); D3 tách 3 biến kết nối database; D4 thêm AC-23, AC-24 vào phần không cắt.
- 2026-12-10, theo `advice.md`: A1 thêm `fr-matrix.md`, T5, mở rộng AC-21, gộp tiêu chí chấm vào Q2; A2 cắt bước 1–3 từ W1 nếu còn ≤4 tuần, T31 chuyển cho V; A3 xếp lại hàng việc của V; A4 người dùng thử ngay sau cổng 1; A5 thống nhất nhóm 2 người.
