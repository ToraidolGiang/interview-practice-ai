# Triển khai (EC2 một máy)

Bản deploy chạy trên một máy EC2 bằng `docker compose`: Caddy (HTTPS, phục vụ frontend, chuyển `/api/*` sang backend), backend Spring Boot, Postgres 16. Audio lưu S3. Địa chỉ, tài khoản và trạng thái hiện tại: `docs/knowledge/infrastructure.md` (nơi cất, không ghi khoá).

## 1. Dựng máy mới (làm theo thứ tự)
1. Tạo EC2 Amazon Linux 2023, `t3.small` trở lên (2 GB RAM; backend dùng khoảng 430 MB, cả ba container khoảng 530 MB), ổ gp3 20 GB, Elastic IP. Security group: 80 và 443 mở mọi nơi, 22 chỉ cho IP của bạn. Có key pair để SSH.
2. SSH vào, chạy `deploy/bootstrap-ec2.sh` (cài docker, compose, buildx, git, swap 2 GB, clone repo). Chọn nhánh bằng biến `BRANCH` (mặc định `main`).
3. Tạo `~/app/deploy/.env` từ `deploy/.env.example` (mục 2). `bash deploy/write-env.sh` sinh sẵn `DOMAIN`, `POSTGRES_PASSWORD`, `JWT_SECRET`; các khoá còn lại bạn tự nhập vào file, không dán vào chat hay commit. Quyền file 600.
4. `cd ~/app/deploy && sudo docker compose up -d --build`. Lần đầu mất vài phút (build frontend và backend). Caddy tự xin chứng chỉ Let's Encrypt cho `DOMAIN` (dạng `<ip-gạch-ngang>.sslip.io`, ví dụ `13-215-109-160.sslip.io`); cần cổng 80 và 443 mở.
5. Kiểm: `https://<DOMAIN>/` 200; `https://<DOMAIN>/api/questions` trả 401 (chưa đăng nhập); `docker compose logs backend` có `Started BackendApplication`.
6. Tạo admin đầu tiên (mục 4), cài sao lưu (mục 5).

## 2. Biến môi trường (`deploy/.env`)
| Biến | Bắt buộc | Ý nghĩa |
|---|---|---|
| `DOMAIN` | Có | Tên miền trỏ về IP máy; Caddy xin chứng chỉ cho tên này; `FRONTEND_BASE_URL=https://$DOMAIN` được suy ra, dùng làm link trong mail đặt lại mật khẩu |
| `POSTGRES_PASSWORD` | Có | Mật khẩu Postgres. Đổi sau khi đã có dữ liệu sẽ làm backend mất kết nối (volume giữ mật khẩu cũ) |
| `JWT_SECRET` | Có | Khoá ký token; chuỗi ngẫu nhiên dài (`openssl rand -base64 48`). Đổi thì mọi người bị đăng xuất |
| `AI_PROVIDER` | Không | `gemini` (mặc định) hoặc `groq` |
| `GEMINI_API_KEY`, `GROQ_API_KEY` | Theo provider | Khoá AI; thiếu thì lượt chấm của provider đó lỗi |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Có | Khoá IAM user chỉ có quyền trên bucket audio (mục 3) |
| `AWS_REGION`, `AWS_S3_BUCKET` | Không | Mặc định `ap-southeast-1`, `interview-ai-audio-giang` |
| `AI_LLM_TIMEOUT`, `AI_CHECK_TIMEOUT`, `AI_LLM_THINKING_LEVEL` | Không | Mặc định `30s`, `15s`, `low` (lý do: `specs/20261210-hoan-thien-do-an/EV/dot1-luong-chinh.md`). `AI_LLM_THINKING_LEVEL=` để trống thì dùng mặc định của model |
| `SPRING_MAIL_HOST`, `_PORT`, `_USERNAME`, `_PASSWORD`, `MAIL_FROM` | Không | Chỉ đặt khi bật mail. Không đặt thì link đặt lại mật khẩu chỉ ghi ra log backend và người dùng không nhận được thư |

Backend tự đọc các biến này nhờ `env_file: .env` trong `deploy/docker-compose.yml`.

**Lưu ý `AI_LLM_THINKING_LEVEL`.** Giá trị mặc định `low` chỉ đúng với model Gemini dùng `thinkingLevel` (như `gemini-3.8-flash`; `minimal` bị từ chối). Nếu đổi `GEMINI_LLM_MODEL` sang model không hỗ trợ `thinkingLevel` (ví dụ dòng 2.5 dùng `thinkingBudget`), Gemini sẽ trả 400 cho mọi lượt chấm: đặt `AI_LLM_THINKING_LEVEL=` (để trống) trong `.env` rồi `docker compose up -d`. `AI_LLM_TIMEOUT` cũng áp dụng cho Groq (chung `ai.llm.timeout`). Biến cố định trong compose: `AUDIO_STORAGE=s3`, `DATABASE_URL`, `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`.

**Ba biến kết nối database.** `DATABASE_URL` là JDBC URL không chứa đăng nhập: `jdbc:postgresql://db:5432/interview`. Tên đăng nhập và mật khẩu nằm ở `SPRING_DATASOURCE_USERNAME` và `SPRING_DATASOURCE_PASSWORD`. Chuỗi dạng `postgres://user:pass@host/db` của nhà cung cấp khác không dùng thẳng được; phải tách ra ba biến.

## 3. S3 và IAM
- Bucket riêng cho audio, bật đủ 4 mục Block Public Access, không bucket policy, không lifecycle tự xoá (audio thuộc về luyện tập của người dùng). Thư mục `backups/` trong cùng bucket chứa bản sao lưu Postgres (mục 5).
- IAM user chỉ có `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject` trên `arn:aws:s3:::<bucket>/*`. Không cấp quyền liệt kê hay quản trị. Đổi khoá: tạo khoá mới, ghi vào `.env`, `docker compose up -d`, kiểm upload, rồi vô hiệu khoá cũ và chỉ xoá khi chắc chắn.
- Máy chạy với role `interview-ai-ec2` (SSM và đọc `/interview-ai/*`); nó không có quyền S3, nên cả backend lẫn script sao lưu dùng khoá IAM user trong `.env`.

## 4. Tạo admin đầu tiên
1. Đăng ký tài khoản bằng giao diện (đăng ký chỉ tạo role `CANDIDATE`). Mật khẩu do người làm đặt, không nằm trong repo.
2. Nâng quyền: phải đổi **cả hai** bảng vì quyền nạp từ `user_roles`, không từ `users.role`:
```
cd ~/app/deploy
sudo docker compose exec -T db psql -U interview -d interview -c "UPDATE users SET role='ADMIN' WHERE email='<email>'; UPDATE user_roles SET role_id=(SELECT id FROM roles WHERE code='ADMIN') WHERE user_id=(SELECT id FROM users WHERE email='<email>');"
```
3. Có hiệu lực ở request kế tiếp. Chạy lại không tạo thêm tài khoản (chỉ đổi role của tài khoản đã có). Chỉ đổi `users.role` thì giao diện cho vào trang admin nhưng API trả 403.

## 5. Sao lưu và khôi phục
- **Cài (một lần):** `bash ~/app/deploy/backup-postgres.sh --install-cron`. Cron chạy 19:17 UTC (02:17 giờ VN) mỗi ngày; cần `cronie` đã cài và `crond` đang chạy (`sudo dnf install -y cronie && sudo systemctl enable --now crond`). Log: `/var/log/interview-backup.log`.
- **Cách hoạt động:** `pg_dump` nén gzip vào `/var/backups/interview/pg-<Mon..Sun>.sql.gz`, rồi chép lên `s3://<bucket>/backups/pg-<thứ>.sql.gz`. Tên theo thứ trong tuần nên giữ 7 bản xoay vòng, tự ghi đè sau 7 ngày. Dump nhỏ hơn 1000 byte bị coi là hỏng và không ghi đè bản cũ.
- **Chạy tay (nên làm trước ngày demo và sau buổi người dùng thử):** `bash ~/app/deploy/backup-postgres.sh`. Dump chứa dữ liệu người dùng thử: không commit, không công khai.
- **Khôi phục thử vào database tạm (không đụng dữ liệu thật):**
```
cd ~/app/deploy
sudo docker compose exec -T db psql -U interview -d postgres -c "create database restore_test"
sudo gzip -dc /var/backups/interview/pg-Mon.sql.gz | sudo docker compose exec -T db psql -U interview -d restore_test -v ON_ERROR_STOP=1 -q
sudo docker compose exec -T db psql -U interview -d restore_test -c "select count(*) from users"
sudo docker compose exec -T db psql -U interview -d postgres -c "drop database restore_test"
```
- **Khôi phục thật (mất dữ liệu hiện tại, cần người có thẩm quyền đồng ý):** `docker compose stop backend`; lấy dump từ S3 nếu mất ổ (`aws s3 cp s3://<bucket>/backups/pg-<thứ>.sql.gz .` với khoá từ `.env`); `drop database interview` rồi `create database interview`; nạp dump như trên vào `interview`; `docker compose start backend`; kiểm đăng nhập admin và tài khoản demo.
- Mất cả máy: dựng máy mới (mục 1), tải dump từ S3, khôi phục như trên. Audio vẫn nằm ở S3 nên không mất.

## 6. Đổi database sang nơi khác (8 bước)
Dùng khi chuyển Postgres ra ngoài máy (ví dụ RDS) hoặc sang máy khác.
1. `pg_dump` database đang chạy (mục 5, chạy tay).
2. Khôi phục thử vào một Postgres khác (local hoặc database tạm), chạy backend trỏ vào đó và đăng nhập được.
3. Người có thẩm quyền đồng ý xoá database cũ.
4. Xoá database cũ (hoặc giữ đến khi bước 8 xong nếu còn chỗ).
5. Tạo database mới; ghi ngày tạo (và ngày hết hạn nếu có) vào `docs/knowledge/infrastructure.md`.
6. Khôi phục từ dump vào database mới.
7. Đổi `DATABASE_URL` (JDBC URL, không kèm đăng nhập), `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`; với RDS còn phải sửa mục `db` trong `docker-compose.yml`; rồi deploy tay (mục 7).
8. Kiểm đăng nhập admin và tài khoản demo, thử một phiên luyện tập.

## 7. Deploy tay và rollback
- Không có CD tự động: không có Auto-Deploy, mọi lần cập nhật làm tay (đủ cho đồ án; CI chỉ kiểm build và test).
- **Cập nhật:** `cd ~/app && git fetch && git checkout main && git pull (nhánh `main` đã có `deploy/`)`; `cd deploy && sudo docker compose build backend && sudo docker compose up -d`. Đổi mã frontend thì build cả `web`: `sudo docker compose build && sudo docker compose up -d`. Thư mục `~/app` phải ở nhánh có `deploy/`; nhánh không có nó sẽ dùng nhầm `docker-compose.yml` gốc với DB trống (đã gặp 2026-12-14). Nếu gặp, quay lại nhánh có `deploy/` và `up -d`: dữ liệu thật nằm ở volume `deploy_pgdata`.
- **Trước khi cập nhật:** chạy sao lưu tay.
- **Rollback mã:** ghi lại commit đang chạy (`git rev-parse --short HEAD`) trước khi cập nhật; sự cố thì `git checkout <commit cũ>`, build và `up -d`.
- **Lưu ý migration:** Flyway chỉ tiến, không lùi. Nếu bản mới đã thêm migration thì rollback mã **không** lùi schema; phải khôi phục dump trước khi cập nhật (mục 5, khôi phục thật) rồi chạy bản mã cũ.
- Xem log: `sudo docker compose logs -f backend`.

## 8. Giới hạn đã biết
- Một máy, một Postgres: máy hỏng thì dựa vào sao lưu (tối đa mất 1 ngày dữ liệu).
- Mail quên mật khẩu đã bật qua Gmail SMTP (cổng 587), đã gửi và nhận thư thật ngày 2026-12-14 (xem mục 9). Từ EC2 cổng 587, 465 và 2525 ra ngoài được; cổng 25 bị chặn. Gmail giới hạn khoảng 500 thư mỗi ngày; thư có thể rơi vào Spam.
- `t3.small` tính tiền theo giờ chạy; dừng instance khi không dùng và nhớ Elastic IP gắn vào máy dừng vẫn tính phí.
- Chưa kiểm khởi động lại máy (`restart: unless-stopped` và `crond` tự lên).

## 9. Bật mail quên mật khẩu (Gmail SMTP)
1. Tài khoản Gmail gửi thư bật xác minh 2 bước, vào https://myaccount.google.com/apppasswords tạo mật khẩu ứng dụng (16 ký tự, Google hiện một lần; mất thì xoá rồi tạo lại).
2. Ghi vào `deploy/.env` trên máy chủ (người có tài khoản tự nhập, không dán vào chat, không commit): `SPRING_MAIL_HOST=smtp.gmail.com`, `SPRING_MAIL_PORT=587`, `SPRING_MAIL_USERNAME=<gmail gửi>`, `SPRING_MAIL_PASSWORD=<mật khẩu ứng dụng>`, `MAIL_FROM=<cùng gmail>`. `MAIL_FROM` phải trùng tài khoản đăng nhập SMTP.
3. Mỗi khoá chỉ nên có một dòng trong `.env`; chạy lệnh ghi nhiều lần sẽ tạo dòng trùng (compose lấy dòng cuối). Kiểm: `grep -c '^SPRING_MAIL_PASSWORD=' .env` phải ra 1. Dọn trùng giữ dòng cuối: `tac .env | awk -F= '!seen[$1]++' | tac > .env.new && mv .env.new .env && chmod 600 .env`.
4. `sudo docker compose up -d --force-recreate backend`, rồi gửi yêu cầu quên mật khẩu cho một tài khoản đã đăng ký và kiểm hộp thư. Lỗi `AuthenticationFailedException` trong `docker compose logs backend` nghĩa là sai tên đăng nhập hoặc mật khẩu ứng dụng.
5. Không đặt các biến này thì link đặt lại mật khẩu chỉ ghi ra log (không gửi được cho người dùng).

