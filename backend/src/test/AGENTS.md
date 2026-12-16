# Test backend

Đọc [docs/agents/testing.md](../../../docs/agents/testing.md) trước khi tạo hoặc sửa test ở đây. Test phân quyền và API: [docs/agents/api-and-rbac.md](../../../docs/agents/api-and-rbac.md).

Tóm tắt:
- Logic thuần: unit không Spring. Endpoint: kế thừa `AbstractSessionApiTest` (Postgres thật, `MockMvc`, mock `AudioStorage`).
- Tên test nêu điều kiện và kết quả; tách Arrange/Act/Assert; ghi mã `AC-n` trong Javadoc.
- Mock ranh giới ngoài (`SttClient`, `LlmClient`, `AudioStorage`, `MailService`); `Clock.fixed` cho thời gian; chờ có điều kiện thay `sleep` cố định.
- Tự tạo và tự dọn dữ liệu (email `UUID`); không dựa vào thứ tự test.
- Chạy: `cd backend && ./mvnw -B verify`. Nói rõ test nào chưa chạy được.
