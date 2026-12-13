# Việc làm tiếp (ghi ngày 2026-12-05)

## Trạng thái
- Bộ đo `scripts/eval/` xong 15/15 WP, review 3 vòng, 290/290 test, check-sync = 0. CHƯA commit (Giang tự gõ /ship).
- Đo thật dở dang: Groq 84/144 OK rồi cạn hạn mức NGÀY (exit 4); Gemini 0/144 (429 liên tục, nghi khóa hết quota).
- F7-F9 (sync_check, MINOR) bỏ qua có chủ đích; F10 đã sửa.
- Giang đã giao quyền "duyệt tối ưu" cho các quyết định của task này.

## Mai làm (theo thứ tự)
1. Chạy tiếp Groq (60 mẫu còn lại), từ gốc repo, Git Bash:
   `PYTHONUTF8=1 python scripts/eval/cli.py run --providers groq --max-calls 250`
   Nếu exit 4 (daily_quota) thì dừng, chờ hồi, KHÔNG lặp lệnh.
2. Kiểm khóa/quota Gemini ở Google AI Studio (billing, hạn mức model gemini-3.5-flash). Khi có quota:
   `GEMINI_LLM_MODEL=gemini-3.5-flash GEMINI_CHECK_MODEL=gemini-3.5-flash python scripts/eval/cli.py run --providers gemini --max-calls <gợi ý>`
3. Sau khi đủ 144 mẫu: `synth` -> `run --input data/eval/synthetic/synthetic.jsonl --max-calls N` -> `report`.
4. Bảng ablation (chấm thẳng / +đối chiếu ý / +quote / +kiểm lỗi): cần thiết kế cấu hình chạy, chưa làm.
5. Soạn CLAUDE.md gốc nháp (khung: mục tiêu, bản đồ thư mục, lệnh chạy/test và bẫy Windows, quy ước, điều AI không được làm, quyết định đã chốt, con trỏ docs/knowledge/). Không chép nội dung docs/knowledge. Tách backend/frontend/scripts-eval CLAUDE.md nếu gốc >120 dòng.
6. Dàn slide buổi 4 (chủ đề: quy trình code, đọc hiểu, phân tích, đánh giá code).

## Phân công đã đề xuất
- Giang: hoàn tất đo, ablation, bài đọc hiểu code (scorer hạ bậc quote, CORRECTNESS HALF_UP), trình bày quy trình devteam.
- Tuấn Anh (xác nhận tài khoản git là AnhVuu215?): merge PR nhánh docs/thiet-ke-ui-ux (UI/UX v0.2, chưa vào main), viết/chỉnh CLAUDE.md, xử lý mục 9 (frontend lệch Figma), bài đánh giá code, nhờ người IT rà ~30 đáp án trong review_list.csv.
- Vũ: TTS bằng Web Speech API.

## Cần Giang xác nhận
- AnhVuu215 là ai; file md "prompt sinh Figma" nằm đâu (repo chỉ có tài liệu UI/UX v0.2, không có file prompt).
- Hạn nộp/bảo vệ để xếp ưu tiên (chưa biết ngày).

## Lưu ý
- Python: dùng Git Bash (không dùng python PowerShell). Test: `PYTHONUTF8=1 python -I -m unittest discover -s scripts/eval/tests -t scripts/eval`. CLI không dùng -I. mvnw chạy từ PowerShell.
- Báo cáo chỉ nói "mức khớp/nhất quán", không nói "chính xác" (chưa có chuẩn chuyên gia).
- Ngoài phạm vi, chưa commit: mã Groq + LocalAudioStorage backend, AGENTS.md, docs/api.
