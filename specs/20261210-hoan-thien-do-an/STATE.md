# STATE 20261210-hoan-thien-do-an  (cập nhật: 2026-12-12)
mục tiêu: "lên kế hoạch hoàn thiện đồ án; triển khai tất cả công việc của Giang (plan-giang.md, issue #28-#68)"
duyệt: hỏi từng cổng (Giang đã duyệt ship T1 và đưa data/eval lên repo, trừ cache)
bước hiện tại: implementing — đã xong T1, T3, T8, T12, T15-T19, T30, T42-T44 và CD/JaCoCo; T6 cần giọng thật; T23 cần Giang đồng ý; Tuấn Anh: #84-#87, #41
số vòng: test-fix 0/3 · review-fix 0/2 · agent 31/40 (trần đã nâng lên 40)
chỗ kẹt: không
đã xong: T1 (#69-#71), T3 (#75), T8 (#74), T12 (#72), T17 (#73) đã merge vào main; CI xanh (447 test backend). #70 có 1 MAJOR đã sửa, 3 MINOR chờ Tuấn Anh
đang dở: không
việc tiếp theo cho Giang: T8 (#35) sau khi #69 merge; T3 (#31) + T23 (#50); T6 (#33); T17 (#44), T12 (#38); T31 (#58) khi quota Groq hồi
quyết định đã chốt: D1–D8; còn 3–8 tuần; Render free + S3; mọi PR review chéo (SLA phản hồi đầu ≤1 ngày làm việc); 6 chỗ chờ nhau đã gỡ (tasks.md, commit 6e341aa); audio tạm AUDIO_STORAGE=local, S3 sau (Giang 2026-12-12); tham số tìm kiếm người dùng là `q` theo design
chờ con người: Giang duyệt nâng trần agent; Tuấn Anh review lại #69-#75 (sau merge); Giang đồng ý trước deploy lần đầu (T23/T27), xoá database, thao tác tốn tiền; audio tạm lưu local, S3 cập nhật sau (ảnh hưởng T23/T27: đĩa Render miễn phí không bền)
môi trường: `python` trên PATH (msys64) bị Application Control chặn. Dùng /c/Users/Admin/anaconda3/python (có requests) để chạy scripts/eval; AppData/Local/Python/bin/python thiếu requests. mvnw chạy từ PowerShell.
lệnh tiếp theo: /devteam:feature 20261210-hoan-thien-do-an
