# Đợt 2, T23: thử deploy (AC-11, AC-12)

Ngày: 2026-12-14. **Đổi hướng so với kế hoạch:** thay Render (Docker + Static Site rewrite + Render Postgres) bằng một máy EC2 `t3.small` Singapore chạy `docker compose` (Caddy + backend + Postgres 16), theo yêu cầu của Giang. Vì vậy QĐ1-A "Static Site + rewrite" được thay bằng reverse proxy Caddy cùng origin; QĐ2 (hết hạn 30 ngày) không còn áp dụng vì Postgres nằm trên máy và có sao lưu.
Mẫu: `deploy/` trong nhánh `feature/deploy-ec2` (PR #102), tài liệu Caddy. Mức tin cậy: chạy thật một lần trên máy thật (một nguồn, đã quan sát trực tiếp), chưa lặp.
URL: https://13-215-109-160.sslip.io (chứng chỉ Let's Encrypt hợp lệ).

## Kết quả kiểm theo danh sách của issue
| Hạng mục | Cách kiểm | Kết quả |
|---|---|---|
| Authorization qua proxy | đăng ký, đăng nhập, `GET /api/questions` kèm `Authorization: Bearer` | 200 có token, 401 không token |
| Upload gần 10 MB | POST multipart 9,9 MB (`audio/webm`) | 200, phiên `UPLOADED`, 0,99 s, file lên S3 |
| Upload vượt giới hạn | POST 10,6 MB | 400 `VALIDATION_ERROR` "File audio vượt quá dung lượng" trong 0,2 s (Caddy cho qua tới 12 MB, backend chặn đúng ở 10 MB) |
| CSV | tài khoản admin `GET /api/admin/analytics/export?format=csv` | 200, `text/csv;charset=UTF-8`, `Content-Disposition: attachment; filename="bao-cao-hoat-dong.csv"`, có BOM UTF-8, 319 byte |
| Đường dẫn con | `GET /dashboard`, `/results/abc`, `/admin/questions` | cả ba 200 (SPA `try_files`) |
| Gọi lúc backend ngủ | không áp dụng | EC2 không ngủ; khởi động nguội chỉ có khi khởi động lại container (backend lên trong 15,4 s, 16 s lần đầu) |
| Luồng chính thật | 3 phiên ghi âm (EV/dot1-luong-chinh.md) | `SCORED`, audio trên S3 |
| Mail (cổng SMTP) | TCP connect từ EC2 trong 5 s | smtp.gmail.com 587 và 465 kết nối được; smtp.sendgrid.net 2525 và 587 kết nối được; smtp.gmail.com 25 không kết nối được |
| Mail tới hộp thư thật | `POST /api/auth/forgot-password` cho một tài khoản đã đăng ký, SMTP `smtp.gmail.com:587` (STARTTLS) | **đạt**: thư "Đặt lại mật khẩu InterviewAI" tới hộp thư (Giang xác nhận đã thấy), không có lỗi trong log; xem T28 bên dưới |

Tài khoản thử (`spike-*@example.invalid`) và dữ liệu thử (phiên, file S3, bản ghi audit) đã xoá sau khi kiểm; còn lại 2 tài khoản gốc.

## Đo thời gian khởi động và bộ nhớ
- Backend: `Started BackendApplication in 15.432 seconds` (sau khi Postgres healthy; 7 migration Flyway chạy trong dưới 2 s trên DB trống).
- Bộ nhớ lúc rảnh (`docker stats`): backend 427,5 MiB, Postgres 78,3 MiB, Caddy 24,5 MiB; tổng khoảng 530 MiB trên máy 1,9 GB (còn khoảng 820 MB khả dụng; có swap 2 GB). `JAVA_TOOL_OPTIONS=-XX:MaxRAMPercentage=60`.
- Chưa đo bộ nhớ đỉnh khi chấm đồng thời 3 phiên (đối chiếu C-4); `t3.small` đủ cho một người dùng thử.

## Kết luận
- **QĐ1:** đạt bằng proxy cùng origin (tương đương A, không sửa code, không cần CORS). T25 (CORS) không cần.
- **QĐ4 (mail):** **A đạt**: SMTP cổng 587 gửi được thư thật từ EC2 (Gmail, mật khẩu ứng dụng); không cần sửa mã nên **T28 (API HTTPS) không làm**. Lần thử đầu lỗi `AuthenticationFailedException` do mật khẩu ghi sai độ dài; sau khi ghi lại đúng thì gửi được. Chưa kiểm hạn mức (khoảng 500 thư/ngày) và việc thư vào Spam. Link trong thư: Giang thấy thư nhưng bản ghi này chưa chép lại đích của link; AC-12 phần link trỏ đúng URL công khai dựa trên cấu hình `FRONTEND_BASE_URL=https://$DOMAIN`.
- **AC-12:** bí mật chỉ ở `.env` trên máy chủ (quyền 600, không commit); `JWT_SECRET` và `POSTGRES_PASSWORD` tự sinh, không có mật khẩu mặc định.
- **AC-11:** URL HTTPS công khai chạy luồng chính và tải lại đường dẫn con; chưa có máy ngoài nhóm thử.

## Phát hiện trong lúc thử
1. Biến môi trường tuỳ chọn trong `.env` không tới backend vì compose chỉ chuyển các biến liệt kê; đã sửa bằng `env_file: .env`.
2. Đổi nhánh trên máy sang nhánh không có `deploy/` làm compose gốc chạy DB trống; dữ liệu thật vẫn nguyên ở volume `deploy_pgdata`. Đã ghi vào `docs/Trien_Khai.md` mục 7.
3. Timeout LLM 15 s và kiểm lỗi 8 s quá sát (PR #101).
4. `bootstrap-ec2.sh` thiếu buildx (đã thêm); cron cần `cronie` (Amazon Linux 2023 không có sẵn).
5. Chưa có job CI build image backend (AC-15 nói CI build được image): để dành.
