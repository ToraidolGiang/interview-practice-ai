## Góc nhìn: khoảng cách giữa hiện trạng và một đồ án triển khai, demo, bảo vệ được
Khảo sát trên HEAD `e731aa4` (23/11/2026), ngày 10/12/2026. `M` = `backend/src/main/java/com/example/interviewpractice`.

### Điểm vào
- API Spring, context-path `/api` (`backend/src/main/resources/application.yml`, key `server.servlet.context-path`)
- Frontend Vite/React gọi đường dẫn tương đối `/api` (`frontend/src/api/client.js:4`), dev dùng proxy (`frontend/vite.config.js`)
- CI: `.github/workflows/ci.yml` (push main, PR)

### Luồng thực thi: sẵn sàng deploy
1. Docker: chỉ có trên nhánh `feature/DLPVXVTHA-131-dockerfile` (`backend/Dockerfile`, `backend/.dockerignore`), CHƯA vào main (1 commit trước, 55 sau; chỉ thêm 2 file). JDK 21 build, JRE chạy, user không phải root, nhận `PORT`, build bỏ qua test. Chưa build thử.
2. Không có cấu hình deploy frontend (Dockerfile, render.yaml, rewrite) trong các file đã liệt kê; không có job CD (#132, #133 chưa làm).
3. Biến bắt buộc, không có mặc định: `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, `FPT_AI_API_KEY` (bắt buộc dù TTS chưa có, `M/config/AiProperties.java:15`), `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`. `.env.example` yêu cầu thêm `FRONTEND_BASE_URL` (mặc định localhost, link quên mật khẩu), `SPRING_MAIL_*` (bỏ trống thì link chỉ ghi ra log).
4. `DATABASE_URL` dùng thẳng làm JDBC URL (CI: `jdbc:postgresql://...?user=&password=`).
5. DB: Flyway, `V1..V5` trong `db/migration`, JPA `ddl-auto: validate`. V2 seed câu hỏi.
6. Audio: lưu S3 (bucket mặc định `interview-practice-audio`, region `ap-southeast-1`), tối đa 10MB, 10-180s. Lifecycle S3 chưa cấu hình (`docs/knowledge/tech-debt.md`).
7. CORS chưa bật (`M/config/SecurityConfig.java:37-38`: tách origin thì phải thêm `CorsConfigurationSource`). Frontend hardcode `/api`, không có biến base URL: cần cùng origin (rewrite/proxy) hoặc sửa cả hai phía.
8. Backend không phục vụ file tĩnh/SPA (grep không thấy ResourceHandler/forward). Không thấy actuator/health endpoint.
9. Ràng buộc: đúng 1 instance (ADR-001, hàng đợi chấm trong bộ nhớ, executor core 2/max 4/queue 20).

### Chức năng trong tài liệu nhưng chưa có / chưa xong
| Hạng mục | Hiện trạng |
|---|---|
| TTS (#121) | Chưa có client; `ttsAudioUrl` luôn null (`M/dto/ScoreResultDto.java:32`); có cột `ScoreResult.ttsAudioKey`, enum TTS, bộ đếm `tts` |
| Audit log | ĐÃ ghi khi quản trị câu hỏi (`M/service/AdminQuestionService.java:27,66,75`); tech-debt ghi "chưa có audit log"; không thấy API đọc log (chưa xác minh) |
| Phân tích giọng nói / độ tự tin (#124) | EP7, chưa làm; Delivery chỉ WPM/từ đệm, WPM dựa `durationSeconds` client khai |
| Tiếng Anh (#134-135), Realtime (#143), RAG | Mở rộng (`docs/Huong_Mo_Rong.md:90-98`) |
| i18n Vi/En (#149), API admin quản lý tài khoản | #149 chưa xác minh; tài khoản mới là đề xuất trên nhánh docs |

### Độ phủ test
- Backend: khoảng 58 file test, 374 `@Test/@ParameterizedTest`; có integration test (CI chạy Postgres 16, `mvnw -B verify`), AI dùng khóa giả. Không có JaCoCo trong `pom.xml` nên không có số % phủ. Chưa chạy lại test.
- Frontend: 0 file test, không có script `test`; CI chỉ `lint` + `build`.
- Chưa có: e2e, test build Docker trong CI, đo độ chính xác (QWK, #129/#159), đo AC-30 (<=12s).
- Chưa kiểm thật: STT giọng Việt từ trình duyệt, `responseSchema` với model LLM mặc định `gemini-3.8-flash` (tech-debt, mục "Chưa xác minh").

### Nhánh chưa merge (origin, so main: sau/trước)
- `131-dockerfile` 55/1: chỉ thêm file. `159-chay-bo-cham` 46/1: thêm `GoldSetRunner.java` (133 dòng). `162-giao-dien-admin` 2/4: 16 file frontend (+680/-118), có `AdminLayout`, `AdminQuestionsPage`, `AppLayout`.
- `docs/de-xuat-api-quan-ly-tai-khoan`, `docs/thiet-ke-ui-ux`: mỗi nhánh thêm 1 file tài liệu.
- Theo diff stat, các nhánh không sửa chung file thấy được (stat bị cắt); chưa chạy thử merge.

### Pattern & quy ước
- Contract là `docs/api/openapi.yaml`, đổi bằng PR riêng; nhánh `feature/DLPVXVTHA-<số>-...`, không commit thẳng main; DoD gồm CI xanh + review (`docs/Ke_Hoach_Coding.md` mục 4).
- Phân vai: Giang backend/AI/deploy; Vũ frontend/dữ liệu/chất lượng (mục 2 cùng file).

### Rủi ro / điểm dễ vỡ
- Deploy tách Static Site + Web Service (`README.md:16`) sẽ gãy gọi API nếu không rewrite hoặc CORS; SPA cần fallback route.
- Postgres miễn phí Render có thời hạn (`docs/Cau_Hoi_Bao_Ve_Thiet_Ke.md:62`); phụ thuộc Gemini từng trả 503 (tech-debt).
- Frontend có trang `UpgradePage`, `UpgradeSuccessPage`, `SettingsPage`, `ProfilePage`: chưa kiểm có backend thật hay chỉ giao diện giả (dễ bị hỏi khi bảo vệ).

### Lệch giữa tri thức và code
- `docs/Ke_Hoach_Coding.md` mục 1 (22/10) mô tả backend mới có khung: đã lỗi thời.
- `docs/Ban_Giao_Tien_Do_20261119.md:30` ghi rescore, usage/audit log chưa có: code đã có test rescore, analytics, audit.
- `docs/knowledge/tech-debt.md` "chưa có audit log thao tác admin": lệch `AdminQuestionService`.

### File then chốt nên đọc
1. `M/config/SecurityConfig.java:37-47`
2. `backend/src/main/resources/application.yml`
3. `git show origin/feature/DLPVXVTHA-131-dockerfile:backend/Dockerfile`
4. `docs/knowledge/tech-debt.md`
5. `.github/workflows/ci.yml`
6. `frontend/src/api/client.js:1-70`
7. `docs/Ke_Hoach_Coding.md` mục 3 (giai đoạn D)
8. `M/dto/ScoreResultDto.java:32`

## Chưa xác minh
- `specs/20261210-hoan-thien-do-an/facts.md` và `jira-open.txt` không tồn tại (cả worktree lẫn checkout chính): trạng thái Jira và các đường dẫn nêu trong facts.md chưa kiểm.
- Thay đổi chưa commit ở checkout chính: chưa kiểm (hàng rào cách ly worktree từ chối `git -C`; không tìm cách vòng). Cần orchestrator/người dùng chạy `git status`, `git diff --stat` ở đó.
- Yêu cầu trong SRS/BRS/Use Case/Báo cáo khảo sát (`docs/business/*.docx`): chưa đọc (Python bị Application Control chặn DLL, và đã quá trần tool-use). Bảng chức năng thiếu ở trên dựa trên tài liệu `.md` và code.
- Tiêu chí chấm môn học / buổi báo cáo: không thấy trong các file `.md` đã grep; chưa đọc docx/PDF.
- Chưa chạy test, build, Docker; chưa dò đầy đủ UI so với use case.
