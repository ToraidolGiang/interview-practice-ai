# Tasks: Lộ trình hoàn thiện đồ án

Người: **G** = Giang, **V** = Tuấn Anh Vũ (giả định là AnhVuu215; xem design Q1). Cỡ S/M/L là ước lượng. Wave tính trong từng đợt; WP cùng wave không chung file.
`M` = `backend/src/main/java/com/example/interviewpractice`, `MT` = `backend/src/test/java/com/example/interviewpractice`, `F` = `frontend/src`, `EV` = `specs/20261210-hoan-thien-do-an/evidence`.
Lệnh test: **BE(X)** = `cd backend && ./mvnw -B -q test -Dtest=X` (JDK 21, Postgres; Windows đặt `-Duser.timezone=UTC`); **FE** = `cd frontend && npm run lint && npm run build`.
DoD chung cho WP code: test của WP pass, lint sạch, PR có CI xanh và người còn lại review, không ngoài phạm vi. WP UI: chụp ở 1366×768 và 390px vào `specs/20261210-hoan-thien-do-an/ui/`, ghi `ui/soi.md`.
Lần đầu deploy lên môi trường thật, xoá database và mọi thao tác tốn tiền cần Giang đồng ý.
Hàng việc của V theo thứ tự: T2 → T20, T21 (mock theo T8) → T22 → T7, T10 → T13 → T9 → T14. T31 chạy nền từ W1; T5, T32, T37, T38 làm xen. Còn ≤4 tuần: áp bước cắt 1–3 của design.md ngay từ W1.

---

# Đợt 0: gom việc dở

## Wave 1
- [x] T1 (G, M): ship 29 mục chưa commit ở checkout chính, tách 3 PR theo thứ tự: (1) tài liệu (`docs/api`, `AGENTS.md`) làm TRƯỚC trong ngày đầu để mở khoá T8; (2) code (Groq, LocalAudioStorage, Gemini/S3/Prompt/Rubric, yml); (3) bộ đo (`scripts/eval`, `data/eval`, spec bộ đo). Mục không giữ thì ghi lý do.
  - Files: các mục chưa commit ở checkout chính (không phải worktree này)
  - Đọc trước: `facts.md:6-8`; `impact.md` mục "Điểm có thể xung đột"; `git diff --stat`
  - Phụ thuộc: — · AC: AC-1 · UI: không · Ngân sách: ≤30 tool-use
  - Test phạm vi: CI của từng PR
  - DoD: không có `.env`/khoá; ghi âm trong `data/eval` đã được phép đưa lên repo, nếu chưa thì không commit; mặc định lưu audio vẫn là S3; biến môi trường mới được liệt kê
- [ ] T2 (V sửa, G review, M): merge PR #23.
  - Files: nhánh `origin/feature/DLPVXVTHA-162-giao-dien-admin` (16 file frontend)
  - Đọc trước: diff PR #23; `docs/knowledge/lessons-learned.md` (mục AdminTabs)
  - Phụ thuộc: — · AC: AC-2 · UI: có · Ngân sách: ≤20 · Test phạm vi: FE
  - DoD: xác nhận PR #23 đúng là nhánh 162; merged; ảnh 2 cỡ màn

- [ ] T5 (V, S): khớp tài liệu cam kết với kế hoạch theo `fr-matrix.md`: mục cắt ghi "đã cắt / hướng phát triển"; thêm FR khoá tài khoản (D8); sửa chỗ tài liệu mâu thuẫn nhau.
  - Files: `docs/business/*.docx` được nêu trong `fr-matrix.md`
  - Đọc trước: `specs/20261210-hoan-thien-do-an/fr-matrix.md`
  - Phụ thuộc: — (làm theo `fr-matrix.md` đã duyệt ở cổng 2; Giang đối chiếu ở T39 và review PR) · AC: AC-21 · UI: không · Ngân sách: ≤25
  - Kiểm: mỗi mục "đề xuất cắt" trong fr-matrix đã sửa ở đúng tài liệu

## Wave 2
- [x] T3 (G, S): merge nhánh 131 (Dockerfile) và 159 (`GoldSetRunner`).
  - Files: `backend/Dockerfile`, `backend/.dockerignore`, `GoldSetRunner.java`
  - Đọc trước: `git log origin/main..` của 2 nhánh
  - Phụ thuộc: T1 · AC: AC-2 · UI: không · Ngân sách: ≤15
  - Test phạm vi: `docker build backend` ; BE(GoldSetRunner) nếu có test
  - DoD: image build được; đã kiểm `mvnw` không bị CRLF
- [ ] T4 (V, S): merge hoặc đóng PR #26, #27 (tài liệu); đồng bộ Jira (ticket đã có code chuyển Done; #124, #134, #135, #143, #149 ghi không làm; tạo ticket cho đợt 1b).
  - Files: 2 file tài liệu của 2 PR; Jira
  - Đọc trước: `jira-open.txt`; `requirements.md:71-90`
  - Phụ thuộc: T1 · AC: AC-2, AC-3 · UI: không · Ngân sách: ≤20
  - Kiểm: `gh pr list`; danh sách Jira chưa Done khớp kế hoạch

**Cổng đợt 0:** không còn mục chưa xử lý; 3 PR và 2 nhánh đã đóng/merge; CI `main` xanh.

---

# Đợt 1: luồng chính

## Wave 1
- [ ] T6 (G, S): chạy AC-4 và AC-10 trên local bằng giọng thật; thử model chấm mặc định và `responseSchema`; chốt một model.
  - Files: `EV/dot1-luong-chinh.md`
  - Đọc trước: `backend/src/main/resources/application.yml` (khối `ai`); `docs/knowledge/tech-debt.md:14-18`
  - Phụ thuộc: T1 · AC: AC-4, AC-10 · UI: không · Ngân sách: ≤20
  - Kiểm: 3 sessionId `SCORED` liên tiếp, tên model, thời gian chấm, danh sách lỗi (không ghi transcript)
- [ ] T7 (V, M): rà mọi trang và nút: 404, chức năng giả, thiếu trạng thái tải/rỗng/lỗi/"Thử lại", từ chối micro, audio ngoài giới hạn, hiển thị WPM và từ đệm (#125).
  - Files: `EV/dot1-ra-man-hinh.md`
  - Đọc trước: `F/App.jsx:24-52`; `F/api/client.js`
  - Phụ thuộc: T2 · AC: AC-5, 6, 7 · UI: có · Ngân sách: ≤30
  - Kiểm: mỗi route một dòng, có kết quả từng trạng thái
  - Lỗi backend: tạo issue nhãn `backend` ngay khi gặp (không gom đến cuối); Giang (T11) nhận dần.
- [x] T8 (G, S): PR hợp đồng.
  - Files: `docs/api/openapi.yaml`
  - Đọc trước: `openapi.yaml:66,522,624-860`; design mục "Hợp đồng"; đề xuất PR #27 mục 3–5
  - Phụ thuộc: T1 (chỉ PR tài liệu `docs/api`; đọc thẳng nhánh PR #27, không chờ T4) · AC: AC-24..28, 31 · UI: không · Ngân sách: ≤20
  - Test phạm vi: `cd frontend && node mock/build-mock-spec.mjs`
  - DoD: đủ endpoint và mã lỗi mới; bỏ `feedback/audio`

## Wave 2
- [ ] T10 (V, S): gỡ chức năng giả; thêm thông báo trước khi ghi âm.
  - Files: `F/App.jsx`, `F/layouts/AppLayout.jsx`, `F/pages/DashboardPage.jsx`, `ProfilePage.jsx`, `SettingsPage.jsx`, `PracticePage.jsx`, `UpgradePage.jsx`, `UpgradeSuccessPage.jsx`
  - Đọc trước: `App.jsx:43-46`; `AppLayout.jsx:119`; `DashboardPage.jsx:246`; `ProfilePage.jsx:154`; `EV/dot1-ra-man-hinh.md`
  - Phụ thuộc: T2, T7; merge `App.jsx` sau T20, T22 · AC: AC-7, riêng tư · UI: có · Ngân sách: ≤25 · Test phạm vi: FE
  - DoD: không còn lối vào trang nâng cấp hay form không lưu được (lưu ý `OptionCard` dùng chung giữa Settings và Upgrade)
- [ ] T11 (G, M): sửa lỗi backend phát hiện ở T6, T7 (gồm phiên `FAILED` chấm lại được).
  - Files: theo bảng lỗi, chỉ trong `M/service` luồng chấm và `M/exception`; không đụng `AuthService`, `AnalyticsService`, `AdminQuestionService`
  - Đọc trước: `EV/dot1-luong-chinh.md`; `docs/knowledge/flows/scoring.md`
  - Phụ thuộc: T6 (bắt đầu ngay); lỗi từ T7 làm tiếp khi có bảng · AC: AC-4, AC-5 · UI: không · Ngân sách: ≤30 · Test phạm vi: BE(lớp bị sửa)
- [x] T12 (G, S): test ma trận quyền.
  - Files: `MT/AuthorizationIntegrationTest.java` (mới)
  - Đọc trước: `M/config/SecurityConfig.java:39-52`; `QuestionApiIntegrationTest`
  - Phụ thuộc: T1 · AC: AC-8 · UI: không · Ngân sách: ≤20 · Test phạm vi: BE(AuthorizationIntegrationTest)

## Wave 3
- [ ] T13 (V, M): bổ sung trạng thái và thông báo lỗi tiếng Việt theo bảng T7.
  - Files: `F/pages/{Questions,Practice,Results,History}Page.jsx`, `PracticeLobby.jsx`, `F/api/client.js`
  - Đọc trước: `EV/dot1-ra-man-hinh.md`; `api/client.js:45-60`
  - Phụ thuộc: T10 · AC: AC-5, AC-6 · UI: có · Ngân sách: ≤30 · Test phạm vi: FE
## Wave 4
- [ ] T9 (V, M): "Nghe phản hồi" bằng giọng trình duyệt.
  - Files: `F/pages/ResultsPage.jsx`, `F/utils/speech.js`, `F/api/practice.js`
  - Đọc trước: `ResultsPage.jsx:342-400`; `api/practice.js:27-30`
  - Phụ thuộc: T8, T13 (chung `ResultsPage.jsx`) · AC: AC-7, AC-9 · UI: có · Ngân sách: ≤25 · Test phạm vi: FE
  - DoD: nghe và dừng được; không có giọng `vi` thì khoá nút kèm lời giải thích; dừng khi rời trang

## Wave 5
- [ ] T14 (V, M): test frontend (Vitest + Testing Library, phụ thuộc dev mới) cho ghi âm/upload và hiển thị kết quả; thêm bước vào CI.
  - Files: `frontend/package.json`, `package-lock.json`, `vite.config.js`, `F/**/*.test.jsx`, `.github/workflows/ci.yml`
  - Đọc trước: `ci.yml`; `PracticePage.jsx` (đoạn ghi âm); `ResultsPage.jsx`
  - Phụ thuộc: T9 (hoặc quyết định cắt T9), T10, T13 · AC: AC-20 · UI: không · Ngân sách: ≤30 · Test phạm vi: `npx vitest run`
  - DoD: CI chạy test và xanh. Nếu phải sửa trang để test được thì đẩy sau T13

**Cổng đợt 1:** 3/3 phiên giọng thật; bấm hết nút không 404; CI chạy test frontend.

---

# Đợt 1b: quản trị (song song đợt 1)

## Wave 1
- [x] T15 (G, M): `AuditService` dùng chung và bật lại câu đã ẩn.
  - Files: `M/service/AuditService.java`, `AdminQuestionService.java`, `M/controller/AdminQuestionController.java`, `MT/.../AdminQuestionServiceTest.java`, test API câu hỏi
  - Đọc trước: `AdminQuestionService.java:80-108,142-149`; `AdminQuestionController.java:56-75`
  - Phụ thuộc: T8 · AC: AC-29, 30, 31 · UI: không · Ngân sách: ≤30 · Test phạm vi: BE(AdminQuestion*)
- [x] T16 (G, S): đăng nhập trả 403 `ACCOUNT_DISABLED`.
  - Files: `M/service/AuthService.java`, `MT/.../AuthServiceTest.java`
  - Đọc trước: `AuthService.java:84-120`; design mục backend
  - Phụ thuộc: T8 · AC: AC-28 · UI: không · Ngân sách: ≤15 · Test phạm vi: BE(AuthServiceTest,AuthLoginConcurrencyTest)
- [x] T17 (G, S): loại tài khoản "Hệ thống" khỏi overview, CSV, chi tiết.
  - Files: `M/service/SystemAccount.java`, `AnalyticsService.java`, `MT/.../AdminAnalyticsIntegrationTest.java`
  - Đọc trước: `AnalyticsService.java:52-115`; `V2__seed_questions.sql:13-14`
  - Phụ thuộc: T1 · AC: AC-25, AC-32 · UI: không · Ngân sách: ≤15 · Test phạm vi: BE(AdminAnalyticsIntegrationTest)

## Wave 2
- [x] T18 (G, M): danh sách người dùng, khoá và mở khoá.
  - Files: `M/controller/AdminUserController.java`, `M/service/AdminUserService.java`, `M/repository/UserRepository.java`, `M/dto/AdminUserSummary.java`, `UpdateUserStatusRequest.java`, `MT/.../AdminUserApiIntegrationTest.java`
  - Đọc trước: `AdminQuestionController.java:33-55`; `AnalyticsService.java:101-115`; `UserRepository.java:25-32`; design "Thứ tự kiểm"
  - Phụ thuộc: T15, T17 · AC: AC-24, 26, 27, 29, 30 · UI: không · Ngân sách: ≤30 · Test phạm vi: BE(AdminUserApiIntegrationTest)
  - DoD: có test khoá rồi gọi bằng token cũ nhận 401; kiểm giá trị trạng thái sai trả 400
- [x] T19 (G, S): mở rộng chi tiết người dùng bằng DTO riêng.
  - Files: `AnalyticsService.java`, `M/dto/UserActivity.java`, `AdminSessionSummary.java`, `AdminAnalyticsIntegrationTest.java`
  - Đọc trước: `AnalyticsService.java:82-100`; `UserActivity.java`; `PracticeSessionResponse.java`
  - Phụ thuộc: T17 · AC: AC-25 · UI: không · Ngân sách: ≤25 · Test phạm vi: BE(AdminAnalyticsIntegrationTest)

## Wave 3
- [ ] T20 (V, M): trang Người dùng (tìm, lọc, phân trang, khoá/mở có xác nhận).
  - Files: `F/pages/AdminUsersPage.jsx` + `.module.css`, `F/api/adminUsers.js`, `F/App.jsx`, `F/layouts/AdminLayout.jsx`
  - Đọc trước: `AdminQuestionsPage.jsx` (sau PR #23); `AdminLayout.jsx`; `ConfirmDialog.jsx`; `openapi.yaml` phần `/admin/users`
  - Phụ thuộc: T2, T8 (làm với mock, không chờ backend; merge không cần theo thứ tự, trong cùng tuần với T18) · AC: AC-6, 24, 26, 27, 29 · UI: có · Ngân sách: ≤30 · Test phạm vi: FE
- [ ] T21 (V, S): nút "Hiển thị lại"; thông báo tài khoản bị khoá ở đăng nhập.
  - Files: `F/pages/AdminQuestionsPage.jsx`, `F/api/adminQuestions.js`, `F/pages/LoginPage.jsx`
  - Đọc trước: `LoginPage.jsx:35-55`; `AdminQuestionsPage.jsx` (đoạn nút xoá)
  - Phụ thuộc: T2, T8 (làm với mock; merge không cần theo thứ tự, trong cùng tuần với T15, T16) · AC: AC-28, AC-31 · UI: có · Ngân sách: ≤20 · Test phạm vi: FE

## Wave 4
- [ ] T22 (V, S): chi tiết người dùng.
  - Files: `F/pages/AdminUserDetail.jsx`, `AdminUsersPage.jsx`, `F/api/adminUsers.js`, `F/App.jsx`
  - Đọc trước: `F/components/Modal.jsx`; `openapi.yaml` phần `/admin/analytics/users/{userId}`
  - Phụ thuộc: T8, T20 (làm với mock; merge không cần theo thứ tự, trong cùng tuần với T19) · AC: AC-25 · UI: có · Ngân sách: ≤25 · Test phạm vi: FE

**Cổng đợt 1b:** test AC-24..32 xanh; kịch bản AC-23 chạy trọn trên local, ghi `EV/dot1b-quan-tri.md`.

---

# Đợt 2: triển khai

## Wave 0 (chạy cùng đợt 0)
- [ ] T23 (G, M): thử deploy: backend Docker + Postgres + Static Site rewrite; thử cổng mail 2525; đo thời gian khởi động và bộ nhớ.
  - Files: `EV/spike-deploy.md`, `docs/knowledge/infrastructure.md`
  - Đọc trước: design QĐ1, QĐ4; `backend/Dockerfile`; `application.yml`
  - Phụ thuộc: T3 (hoặc build từ nhánh 131) · AC: AC-11, AC-12 · UI: không · Ngân sách: ≤30
  - Cấu hình: Auto-Deploy = Off; database là bản bỏ đi, ghi ngày hết hạn vào `infrastructure.md`; thử 3 biến `DATABASE_URL` (không kèm đăng nhập), `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`
  - Kiểm: Authorization qua rewrite, upload gần 10MB, CSV, đường dẫn con, gọi lúc backend ngủ, mail tới hộp thư thật. Kết luận: QĐ1 A hay C; QĐ4 A, B hay D

## Wave 1
- [ ] T24 (G, M): tài liệu triển khai: bảng biến môi trường, S3 và IAM, rewrite, tạo admin đầu tiên, dump/khôi phục, quy trình đổi database 8 bước (design QĐ2), 3 biến kết nối database, Auto-Deploy = Off và cách deploy tay, rollback.
  - Files: `docs/Trien_Khai.md`, `docs/knowledge/infrastructure.md` (nơi cất, không ghi khoá)
  - Đọc trước: `EV/spike-deploy.md`; `impact.md` C-1..C-11; `application.yml`
  - Phụ thuộc: T23 · AC: AC-15, AC-33 · UI: không · Ngân sách: ≤20
- [ ] T25 (G, S, chỉ khi rewrite không đạt): CORS và biến base URL.
  - Files: `M/config/SecurityConfig.java`, `application.yml`, `F/api/client.js`, test CORS
  - Đọc trước: `SecurityConfig.java:33-55`; `client.js:1-8`
  - Phụ thuộc: T23, T13 · AC: AC-11 · UI: không · Ngân sách: ≤20 · Test phạm vi: BE(test CORS), FE
- [ ] T26 (V, S): job CI build image backend.
  - Files: `.github/workflows/ci.yml`
  - Đọc trước: `ci.yml`; `backend/Dockerfile`
  - Phụ thuộc: T3, T14 · AC: AC-15 · UI: không · Ngân sách: ≤10 · Test phạm vi: CI

## Wave 2
- [ ] T27 (G, M): deploy bản chính thức; tạo admin trên database trống; tài khoản demo có phiên đã chấm.
  - Files: `EV/deploy.md`
  - Đọc trước: `docs/Trien_Khai.md`
  - Phụ thuộc: cổng 1, cổng 1b, T24 (T26 không chặn; deploy tay) · AC: AC-11, 12, 13, 33 · UI: có · Ngân sách: ≤25
  - Cấu hình: Auto-Deploy = Off cho cả 2 dịch vụ; xoá database thử (Giang đồng ý) rồi mới tạo database chính thức; ghi ngày hết hạn
  - Kiểm: máy ngoài làm AC-4; tải lại đường dẫn con; restart rồi dữ liệu và audio còn; phiên `PROCESSING` không treo; làm lại bước tạo admin không trùng
- [ ] T28 (G, S, chỉ khi 2525 không đạt): gửi mail qua API HTTPS.
  - Files: `M/service/MailService.java`, cấu hình `password-reset`, `application.yml`, test
  - Đọc trước: `MailService.java`; `PasswordResetServiceTest`
  - Phụ thuộc: T23 · AC: AC-12 · UI: không · Ngân sách: ≤25 · Test phạm vi: BE(PasswordReset*)

## Wave 3
- [ ] T29 (V, M): làm theo tài liệu để deploy lại; chạy bản local; quay video AC-4; thử cả ba phương án dự phòng.
  - Files: `EV/du-phong-demo.md` (video để ngoài repo)
  - Đọc trước: `docs/Trien_Khai.md`
  - Phụ thuộc: T27 · AC: AC-14, AC-15 · UI: không · Ngân sách: ≤15
  - Kiểm: ghi chỗ tài liệu thiếu và đã sửa

**Cổng đợt 2:** URL HTTPS đạt AC-11..13 và AC-33; người không viết tài liệu deploy lại được; dự phòng đã thử.

---

# Đợt 3: đo và kiểm thử (đợt không code, trừ T30, T36)

## Wave 1 (chạy nền từ đợt 0)
- [x] T30 (G, M): thiết kế ablation 4 cấu hình và công tắc trong runner đo; chọn tập con theo quota.
  - Files: `GoldSetRunner.java`, `scripts/eval/**`, `specs/20261204-bo-do-hoi-dong-llm/PLAN.md`
  - Đọc trước: `PLAN.md`, `NEXT.md`; `application.yml` (`ai.check`)
  - Phụ thuộc: T1, T3 · AC: AC-17 · UI: không · Ngân sách: ≤30 · Test phạm vi: chạy thử 2 mẫu mỗi cấu hình
- [ ] T31 (G chạy, V gửi, S): G chạy nốt 30 lượt Groq trên máy có cache; V gửi khoảng 30 đáp án `review_list.csv` cho người IT rà.
  - Files: `data/eval/**`
  - Phụ thuộc: T1 · AC: AC-16 · UI: không · Ngân sách: ≤10 · Kiểm: bộ cấu tạo 98/98
- [ ] T32 (V, S): kịch bản test, mẫu đồng ý ghi âm, mời ít nhất 5 người (#127).
  - Files: `docs/testing/kich-ban-nguoi-dung.md`
  - Phụ thuộc: — · AC: AC-19 · UI: không · Ngân sách: ≤10

## Wave 2
- [ ] T33 (G, M): chạy ablation và viết bảng số.
  - Files: `data/eval/results/**`, `docs/testing/ket-qua-do.md`
  - Phụ thuộc: T6, T30, T31 · AC: AC-16, AC-17 · UI: không · Ngân sách: ≤20
  - Kiểm: có số mẫu, số lỗi, model từng bên; chỉ dùng "mức khớp/nhất quán"; model báo cáo so với model deploy
- [ ] T34 (G, S): đo độ trễ 14 mẫu trên bản deploy.
  - Files: `docs/testing/do-tre.md`
  - Phụ thuộc: T27 · AC: AC-18 · UI: không · Ngân sách: ≤15 · Kiểm: đủ 14 dòng, đếm số ≤12 giây, ghi máy đã thức hay nguội
- [ ] T35 (V, M): người dùng thử luồng thí sinh (#128) ngay sau cổng 1, trên bản deploy thử của T23 (deploy tay lại từ `main`) hoặc bản local; không chờ đợt 1b; không deploy trong buổi; dùng bản deploy thì dump database sau mỗi buổi.
  - Files: `docs/testing/ket-qua-nguoi-dung.md` (không ghi tên thật)
  - Phụ thuộc: cổng 1, T23, T32 · AC: AC-19 · UI: không · Ngân sách: ≤10
  - Lỗi backend: tạo issue nhãn `backend` ngay khi gặp; Giang (T36) sửa dần, không chờ hết buổi thử.

## Wave 3
- [ ] T36 (G backend, V frontend, M): sửa lỗi chặn luồng (#130) và thử lại; mỗi lỗi một PR kèm test tái hiện.
  - Files: theo bảng lỗi; hai người không sửa chung file
  - Phụ thuộc: T35 · AC: AC-19 · UI: tuỳ lỗi · Ngân sách: ≤30 mỗi lỗi · Test phạm vi: test của lỗi

**Cổng đợt 3:** mọi số trong tài liệu có file kết quả; không còn lỗi chặn; deploy đã cập nhật.

---

# Đợt 4: báo cáo và bảo vệ

## Wave 1 (khung làm được ngay từ đợt 0)
- [ ] T37 (V, M): khung báo cáo và các chương không phụ thuộc số đo (#138); tài liệu yêu cầu đã sửa ở T5.
  - Files: tài liệu báo cáo
  - Phụ thuộc: — · AC: AC-21 · UI: không · Ngân sách: ≤25
- [ ] T38 (V, S): CLAUDE.md bản đầy đủ và slide buổi báo cáo 4.
  - Files: `CLAUDE.md`, slide
  - Đọc trước: `docs/knowledge/conventions.md`
  - Phụ thuộc: — · UI: không · Ngân sách: ≤15

## Wave 2
- [ ] T39 (V viết, G đối chiếu, M): điền số đo, hạn chế, hướng phát triển; đối chiếu từng chức năng của SRS và báo cáo với bản deploy theo `fr-matrix.md`; slide (#139).
  - Files: báo cáo, slide
  - Phụ thuộc: T33, T34, T35, T37 · AC: AC-16, AC-21 · UI: không · Ngân sách: ≤25
  - Kiểm: bảng "chức năng mô tả → thao tác đã thử trên deploy"
- [ ] T40 (G, S): hai bài đọc hiểu code chấm điểm (hạ bậc quote, làm tròn CORRECTNESS); mỗi người ghi file và luồng phần mình.
  - Files: `docs/bao-ve/doc-hieu-code.md`
  - Đọc trước: `M/service/scoring/**`
  - Phụ thuộc: cổng 1b · AC: AC-22 · UI: không · Ngân sách: ≤20

## Wave 3
- [ ] T41 (G và V, S): tổng duyệt (#140): hỏi đáp chéo, AC-23 trên deploy, thử dự phòng; kiểm hạn database (còn dưới 7 ngày, hoặc hết hạn trước ngày bảo vệ, thì đổi database sớm theo design QĐ2); gắn tag, xác nhận Auto-Deploy Off.
  - Files: `EV/tong-duyet.md`
  - Phụ thuộc: T36, T39, T40, T29 · AC: AC-14, 22, 23 · UI: không · Ngân sách: ≤10

**Cổng đợt 4:** AC-21..23 đạt; tag demo đã tạo.

## Đợt 5: quy trình (CI/CD, test, RBAC), thêm ngày 2026-12-12
Lý do: yêu cầu môn học (LMS 68PM2) đánh giá quy trình thực hiện hơn tính hoàn thiện nghiệp vụ; áp dụng CI/CD, Unit test, kiểm thử API, RBAC. Khi thiếu thời gian, ưu tiên tiêu chí này; các WP cũ vẫn làm đầy đủ.
- [x] T42 (G): RBAC User-Role-Permission (#81, PR #88).
- [x] T43 (G): quản lý vai trò, audit (#82, PR #90); đồng thời giữa admin (#91, PR #93).
- [x] T44 (G): Branch Protection đã bật, docs/ci-cd.md (#83, PR #94).
- [x] CD GHCR + docker-compose + badge (PR #80); JaCoCo trong CI (PR #79); T26 đóng (#53).
- [ ] T45 (V): Postman Collection + Newman trong CI (#84).
- [ ] T46 (V): k6 + test 429 (#85).
- [ ] T47 (V): unit test bổ sung theo JaCoCo (#86).
- [ ] T48 (V): docs/process.md (#87).
