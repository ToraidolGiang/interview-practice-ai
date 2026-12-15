# Hạ tầng (không ghi khoá, mật khẩu, token)

Cập nhật 2026-12-14. Nguồn: đọc trực tiếp AWS Console/CloudShell và Render Dashboard bằng tài khoản của Giang.

## AWS (tài khoản ToraidolGiang, region ap-southeast-1)
| Mục | Giá trị | Ghi chú |
|---|---|---|
| Bucket audio | `interview-ai-audio-giang` | Tạo 2026-11-04. Block all public access: bật đủ 4 mục; không có bucket policy; Bucket owner enforced; không lifecycle (đúng D4); đã có vài file audio thử |
| IAM user | `interview-ai` | 1 access key Active (tạo 2026-11-04). Secret nằm ở `.env` local (gitignore) và phải tự dán vào biến môi trường Render |
| Quyền | inline policy `interview-ai-s3-policy` | Chỉ `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` trên `arn:aws:s3:::interview-ai-audio-giang/*`. Delete cần vì `S3AudioStorage` có `deleteObject` |
| Biến backend | `AWS_REGION`, `AWS_S3_BUCKET`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AUDIO_STORAGE=s3` | Mặc định `application.yml`: region ap-southeast-1, storage s3 |

Chưa kiểm: chi phí S3 thực tế; mã hoá mặc định của bucket.

## EC2 (bản deploy thử, 2026-12-14; Singapore)
| Mục | Giá trị | Ghi chú |
|---|---|---|
| Máy | `t3.small` (2 vCPU, 2 GB), Amazon Linux 2023, gp3 20 GB, tên `interview-ai` | Chạy liên tục khoảng 15–17 USD/tháng; dừng instance thì chỉ còn tiền ổ đĩa và Elastic IP không gắn |
| Địa chỉ | Elastic IP `13.215.109.160`, tên miền `13-215-109-160.sslip.io` | Chứng chỉ Let's Encrypt do Caddy tự xin và gia hạn; HTTPS bắt buộc để trình duyệt cho ghi âm |
| Security group | `interview-ai-web`: 80 và 443 mở cho mọi nơi; 22 chỉ cho IP của Giang `/32` | Đổi mạng thì phải thêm IP mới vào cổng 22 |
| SSH | `ssh -i ~/.ssh/aws-keypair.pem ec2-user@13.215.109.160` | Key pair `aws-keypair`, file `.pem` nằm ở máy Giang |
| IAM role của máy | `interview-ai-ec2`: `AmazonSSMManagedInstanceCore` và đọc `/interview-ai/*` của SSM Parameter Store | Chưa dùng Parameter Store; `deploy/write-env.sh` hỗ trợ nếu muốn đổi sang cách đó |
| Triển khai | `~/app/deploy`: `docker compose up -d --build` (Caddy, backend, Postgres 16) | Mã nguồn lấy từ nhánh `main` (PR #102 đã merge). Cài đặt máy: `deploy/bootstrap-ec2.sh` |
| Bí mật | `~/app/deploy/.env` (quyền 600, không commit) | `DOMAIN`, `POSTGRES_PASSWORD`, `JWT_SECRET` tự sinh; khoá AI và AWS do Giang nhập tay |

Đã kiểm (2026-12-14): `GET /` 200 qua HTTPS hợp lệ, đường dẫn con SPA 200, `/api/*` qua proxy trả 401 khi chưa đăng nhập, backend áp 7 migration và khởi động 16 giây, khoá S3 mới ghi, đọc, xoá được object trong bucket.
Đã kiểm thêm (2026-12-14/15): ghi âm và chấm điểm bằng AI thật (3 phiên), upload 9,9 MB qua Caddy, tải CSV admin, tạo admin đầu tiên, sao lưu và khôi phục thử Postgres. Chi tiết: `specs/20261210-hoan-thien-do-an/EV/spike-deploy.md`.
Chưa kiểm: gửi mail quên mật khẩu (chưa có SMTP), hành vi sau khi khởi động lại máy.
Sao lưu Postgres: cron hằng ngày 02:17 giờ VN, 7 bản xoay vòng ở `s3://interview-ai-audio-giang/backups/`; xem `docs/Trien_Khai.md` mục 5.

Access key IAM: key cũ (tạo 2026-11-04) đã vô hiệu hoá (Inactive) ngày 2026-12-14; key mới tạo cùng ngày đang dùng. Chưa xoá key cũ.

## Render
Không dùng nữa cho dự án này: workspace chỉ có `tido_contract` của dự án khác.

## Tạo admin đầu tiên (đã làm 2026-12-14)
1. Đăng ký tài khoản qua giao diện (đăng ký chỉ nhận role `CANDIDATE`).
2. Đổi **cả hai** nơi, vì quyền nạp từ `user_roles` (V6), không từ cột `users.role`:
   `UPDATE users SET role='ADMIN' WHERE email='...';` và
   `UPDATE user_roles SET role_id=(SELECT id FROM roles WHERE code='ADMIN') WHERE user_id=(SELECT id FROM users WHERE email='...');`
3. Quyền có hiệu lực ở request kế tiếp, không cần đăng nhập lại.
Chỉ đổi `users.role` thì giao diện cho vào trang admin nhưng API trả 403 (đã gặp). `design.md` của task hoàn thiện đồ án ghi cách tạo admin chỉ có bước `users.role`, cần sửa theo mục này.
Giao diện `/admin/users` và vỏ QUẢN TRỊ (PR #23, #98) đã merge vào `main` và có trên bản deploy từ 2026-12-15.

## Lưu ý khi cập nhật bản deploy (rút ra 2026-12-14)
- Thư mục `~/app` trên EC2 phải ở nhánh có thư mục `deploy/` (hiện `main`). Chuyển sang nhánh dựa trên `main` khi `deploy/` chưa được merge sẽ dùng nhầm `docker-compose.yml` gốc: project `app`, DB trống (user `postgres`) mà không báo lỗi. Dữ liệu thật nằm ở volume `deploy_pgdata` và không mất nếu quay về `deploy/` rồi `docker compose up -d`.
- Cập nhật mã: `git fetch`, checkout nhánh deploy, `cherry-pick` hoặc merge commit cần thiết, rồi `cd deploy && docker compose build backend && docker compose up -d`.
- Cấu hình chấm điểm chỉnh qua `.env` (backend đọc nhờ `env_file`): `AI_LLM_TIMEOUT` (mặc định 30s), `AI_CHECK_TIMEOUT` (15s), `AI_LLM_THINKING_LEVEL` (low).

## Tài khoản demo (tạo 2026-12-15, bản deploy chính thức)
| Email | Role | Dùng để |
|---|---|---|
| `demo.admin@interview-practice.local` | ADMIN | demo trang quản trị (câu hỏi, người dùng, thống kê, xuất CSV) |
| `demo.candidate@interview-practice.local` | CANDIDATE | demo luồng thí sinh; có sẵn 4 phiên đã chấm (điểm 93,8 / 86,3 / 38,8 / 8,8) |

- Mật khẩu **không nằm trong repo**: nằm ở `~/demo-accounts.txt` trên EC2 (quyền 600), đọc bằng `ssh ... 'cat ~/demo-accounts.txt'`. Đổi mật khẩu sau buổi bảo vệ hoặc khi cần bằng chức năng quên mật khẩu (mail thật chỉ gửi được tới hộp thư có thật; địa chỉ `.local` không nhận được thư).
- Quyết định (Giang, 2026-12-15): **không dọn database**, giữ lịch sử các phiên thử; tài khoản `giabg0305@gmail.com` (admin thật) và 3 phiên T6 vẫn còn.
- Phiên 8,8 điểm: bản ghi local dùng cho câu TECHNICAL không khớp nội dung nên điểm thấp; có thể dùng minh hoạ "trả lời lạc đề".
