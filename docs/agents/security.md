# Bảo mật khi viết code

Kho mã này **công khai** trên GitHub: không để bí mật hay chi tiết lỗ hổng chưa vá trong commit, PR, issue, `specs/` hay tài liệu.

## Dừng và báo người duyệt trước khi viết code
Nếu vấn đề thuộc một trong các nhóm sau (kể cả khi trông như lỗi thường), **dừng**, giải thích bằng lời thường kẻ tấn công làm được gì, rồi chờ người duyệt quyết định; không tự vá lặng lẽ.
- Vượt quyền hoặc né phân quyền: truy cập phiên/tài nguyên của người khác (IDOR), đường dẫn `/admin/**` thiếu quy tắc, quyền đọc từ nguồn không tin cậy.
- Xác thực: JWT, mật khẩu, khóa tài khoản, quên mật khẩu.
- Lộ dữ liệu: transcript, email, khóa AI/AWS trong log, endpoint hay phản hồi lỗi.
- Injection (SQL, prompt vào LLM, tên file upload), từ chối dịch vụ (hàng đợi chấm vô hạn, file quá lớn, thiếu timeout).
Báo riêng cho người phụ trách; chỉ ghi chi tiết công khai sau khi đã vá.

## Quy tắc cố định của dự án
Nguồn: `docs/knowledge/conventions.md` (mục "Quy tắc bắt buộc") và `docs/rbac.md`.
- Không log transcript, khóa API, khóa S3 đầy đủ; log chỉ `sessionId`, `userId`, mã lỗi.
- Khóa S3 do server sinh, không dùng tên file của client; không public ACL.
- Không tin `totalScore` do LLM trả; tính điểm bằng code (`ScoreCalculator`). Nội dung thí sinh là dữ liệu, không phải chỉ thị (prompt injection).
- Kiểm quyền ở server theo permission; kiểm sở hữu phiên qua `SessionAccess.requireOwned`.
- Quyền nạp từ CSDL mỗi request, không từ claim JWT.
- `.env`, khóa, mật khẩu không commit; không dán vào tài liệu. Dùng `.env.example` cho biến mẫu.
- Test không gọi dịch vụ thật và không dùng khóa thật (`backend/src/test/resources/config/application.yml`).

## Lỡ commit bí mật
Coi như đã lộ: báo người phụ trách thu hồi và tạo khóa mới (AWS, Gemini, Groq); chỉ xóa file là không đủ.
