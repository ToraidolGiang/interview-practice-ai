# Backend (Spring Boot, Java 21)

Chạy và cấu trúc: [README.md](README.md). Quy ước bắt buộc: `../docs/knowledge/conventions.md`. Kiến trúc: `../docs/knowledge/architecture.md`.

- Lớp: `controller/` (mỏng) → `service/` → `repository/`. Mọi lệnh gọi ngoài (Gemini, Groq, S3, mail) qua interface ở `service/ai/`, `service/storage/` để mock.
- Thời gian lấy từ bean `Clock`, không `Instant.now()`. I/O ngoài đặt ngoài `@Transactional`. Chuyển trạng thái phiên bằng `UPDATE ... WHERE status IN (...)`, không đọc rồi ghi.
- Lỗi qua `ApiException` và `GlobalExceptionHandler`; mã lỗi mới thêm vào `../docs/api/openapi.yaml`.
- Quyền theo permission: `../docs/agents/api-and-rbac.md`. Schema: `../docs/agents/database-migrations.md`. Test: `src/test/AGENTS.md`.
- Không log transcript hay khóa; không tin `totalScore` do LLM trả (`../docs/agents/security.md`).
- Chạy: `./mvnw -B verify`; cần `DATABASE_URL` và JDK 21.
