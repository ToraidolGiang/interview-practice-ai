# Việc làm tiếp (ghi ngày 2026-12-14, tối)

## Trạng thái hiện tại
- **Bản deploy EC2** https://13-215-109-160.sslip.io chạy nhánh `feature/deploy-ec2` (+ commit tối ưu của #101 đã cherry-pick). Chi tiết hạ tầng: `docs/knowledge/infrastructure.md`; quy trình: `docs/Trien_Khai.md`. SSH: `/c/Windows/System32/OpenSSH/ssh.exe -i ~/.ssh/aws-keypair.pem ec2-user@13.215.109.160`.
- Chạy được: đăng nhập, ghi âm, chấm bằng Gemini (`gemini-3.8-flash`, thinking low, timeout 30 s/15 s), audio S3, tạo admin (`giabg0305@gmail.com`), mail quên mật khẩu qua Gmail SMTP (`giang1111100@gmail.com`, đã nhận thư thật), sao lưu Postgres cron 02:17 giờ VN lên `s3://interview-ai-audio-giang/backups/` (đã khôi phục thử).
- Key AWS cũ `...PCF47MIA` đã **xoá**; còn key mới `...CORM7PZS` (Active, dùng ở EC2; `.env` local Giang đã cập nhật).

## PR đang mở (chưa merge, chờ Tuấn Anh review)
| PR | Nội dung |
|---|---|
| #99 | sửa `applyCorrectness`/penalize (T40/T11) |
| #100 | `docs/bao-ve/doc-hieu-code.md`, `Closes #67` |
| #101 | thinkingLevel low + timeout 30 s/15 s |
| #102 | bộ triển khai EC2 + `Trien_Khai.md` + sao lưu + hạ tầng |
| #103 | CI build image backend |
Thứ tự merge gợi ý: #23 → #97/#98 → #101 → #102 → #103; sau đó deploy lại EC2 để có `/admin/users`. Nhánh `worktree-ke-hoach-hoan-thien` (EV T6, T23, plan) đã push, chưa có PR.

## Đã đóng/ghi nhận hôm nay
- T6 (#33): EV đã ghi (AC-10 đạt; AC-4 2/3 chạy thẳng, lượt 3 timeout nay đã sửa). Còn **commit/đóng #33** sau khi Giang chốt model (Gemini hay Groq).
- T23 (#50) EV xong; T24 (#51) `Trien_Khai.md` xong (chờ merge #102 rồi đóng bằng `Closes`).
- T25 (#52) và T28 (#55) đã đóng (không cần).
- T31 (#58): Groq 144/144 và Gemini 144/144 `OK` trong `data/eval/results` (đã commit trước đó). Phần "gửi ~30 đáp án `review_list.csv` cho người IT rà" còn mở; cần Giang gửi người.

## Mai làm (theo thứ tự)
1. Hỏi Giang: Tuấn Anh đã review PR chưa; nếu #101/#102 đã merge thì `git pull` trên EC2 và deploy (đúng nhánh có `deploy/`, xem `Trien_Khai.md` mục 7).
2. **T27 (#54)** deploy chính thức: Giang đã đồng ý dùng EC2 hiện tại làm bản chính thức, nhưng **dọn DB (xoá phiên thử, giữ admin + tài khoản demo) chưa làm**; làm ngay trước T34/ngày bảo vệ, chạy sao lưu tay trước. Tạo tài khoản demo có phiên đã chấm.
3. **T34 (#61)**: đã đo 2026-12-15, 14/14 `SCORED`, trung vị 8,25 s, lớn nhất 11,4 s (`EV/dot3-do-tre-14-mau.md`). Chỉ có 6 bản ghi khác nhau (lặp lại). Còn làm: nếu muốn đủ 14 bản ghi riêng thì Giang ghi thêm ≥ 8 bản và chạy lại (script mẫu trong lịch sử phiên; dùng `POST /answer` rồi `POST /evaluate`, hỏi trạng thái mỗi giây). Cổng 22 của EC2 đã mở cho IP `113.185.49.152/32` (rule `sgr-045951f2bfb1b3f45`); gỡ khi không dùng.
4. **T33 (#60)** ablation: dữ liệu 144 mẫu đã có; cần thiết kế cấu hình chạy 4 mức (chấm thẳng / +đối chiếu ý / +quote / +kiểm lỗi), xem `specs/20261204-bo-do-hoi-dong-llm/NEXT.md` mục 4.
5. Sửa `design.md` (cách tạo admin cần cả `users.role` và `user_roles`).
6. CI: thêm build image frontend (`deploy/Dockerfile.web`) khi #102 merge.
7. T36 (#63), T41 (#68): chờ T35 của Tuấn Anh. T40 (#67): chờ review #99/#100.

## Lưu ý/bẫy đã gặp
- EC2 `~/app` phải ở nhánh có `deploy/`; đổi nhầm sang nhánh dựa trên `main` thì compose gốc chạy DB trống (dữ liệu thật ở volume `deploy_pgdata`, không mất).
- `docker compose exec -T` nuốt stdin của script SSH: thêm `</dev/null`.
- `.env` trên EC2: mỗi khoá một dòng; chạy lệnh ghi nhiều lần tạo dòng trùng (xem `Trien_Khai.md` mục 9).
- Mật khẩu/khoá: không dán vào chat; người dùng tự nhập (Gmail app password, key AWS). Lệnh ghi bí mật chạy ở PowerShell riêng của Giang, không dùng `!` trong Claude Code.
- Gmail SMTP giới hạn ~500 thư/ngày; thư có thể vào Spam.
- Chi phí: `t3.small` chạy liên tục ~15–17 USD/tháng; dừng instance khi không dùng.
- `git commit`: không thêm dòng Co-Authored-By/Generated with Claude (CLAUDE.md dự án).

## Cập nhật 2026-12-15 (cuối ngày)
- **T27 xong**: bản chính thức = `main` ff43773 trên EC2; tài khoản demo `demo.admin@…` và `demo.candidate@…` (@interview-practice.local), mật khẩu ở `~/demo-accounts.txt` trên EC2. Giang quyết định **không dọn DB**.
- **T33 xong (PR #109)**: ablation 4 cấu hình, bảng mức khớp; kết luận: bốn cấu hình khớp ngang nhau (CI chồng), đối chiếu ý tác động rõ nhất lên CORRECTNESS; model đã đo gemini-3.5-flash khác model deploy.
- **T34**: đã đo (6 bản ghi lặp lại), đóng cùng #104.
- **Còn mở**: #99 (chờ Tuấn Anh duyệt lại), #104/#106/#107/#108/#109 (chờ review), T31 (gửi ~30 câu cho người IT rà), T36 và T41 (chờ T35). Bản port Python lệch `GeminiLlmClient.java`: cần chốt lại `SOURCE_PIN.md` sau khi đối chiếu tay.
- Cổng 22 EC2 đang mở cho IP `42.112.94.68/32`; IP động, cân nhắc SSM Session Manager rồi đóng cổng.

