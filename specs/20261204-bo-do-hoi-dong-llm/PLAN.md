# Kế hoạch triển khai (lập 2026-12-05)

Nguyên tắc: việc không tốn API làm trước; việc phụ thuộc quota đặt sau cổng chặn; không chạy lặp khi exit 4; không tự commit.

## Đợt A — Không phụ thuộc quota (làm ngay)
| WP | Việc | Đầu ra | Xong khi |
|---|---|---|---|
| A1 | Giang kiểm billing/quota Gemini (AI Studio, model gemini-3.5-flash) | Quyết định G: có quota / không | Ghi vào STATE.md |
| A2 | Nháp CLAUDE.md gốc (mục tiêu, bản đồ thư mục, lệnh + bẫy Windows, quy ước, điều AI không được làm, quyết định đã chốt, con trỏ docs/knowledge) | CLAUDE.md nháp ≤120 dòng | Giang duyệt; không chép nội dung docs/knowledge |
| A3 | Thiết kế ablation 4 cấu hình: chấm thẳng / +đối chiếu ý / +quote / +kiểm lỗi (cờ bật-tắt, số lượt gọi ước tính) | design-ablation.md | Có bảng cấu hình và ngân sách lượt gọi |
| A4 | Dàn slide buổi 4 (quy trình code, đọc hiểu, phân tích, đánh giá) | Dàn ý + 2 bài đọc hiểu (scorer hạ bậc quote, CORRECTNESS HALF_UP) | Giang duyệt dàn ý |

## Đợt B — Đo thật (cổng chặn: hạn mức hồi)
| WP | Việc | Lệnh | Điều kiện dừng |
|---|---|---|---|
| B1 | Groq 60 mẫu còn lại | `PYTHONUTF8=1 python scripts/eval/cli.py run --providers groq --max-calls 250` | exit 4 → dừng, chờ hồi, không lặp |
| B2 | Gemini 144 mẫu (nếu A1 = có quota) | `GEMINI_LLM_MODEL=gemini-3.5-flash GEMINI_CHECK_MODEL=gemini-3.5-flash python scripts/eval/cli.py run --providers gemini --max-calls <gợi ý>` | 429 liên tục → chuyển nhánh dự phòng |
| B2' | Dự phòng không có Gemini | Báo cáo hội đồng 1 provider (Groq) + claude_blind, ghi rõ giới hạn | Giang chốt chấp nhận |
| B3 | `synth` → `run --input data/eval/synthetic/synthetic.jsonl --max-calls N` → `report` | data/eval/report.md | Báo cáo chỉ nói "mức khớp/nhất quán"; nêu số ERROR theo provider |
| B4 | Chạy ablation theo A3 (sau B1–B3, trên tập con nếu quota hẹp) | Bảng ablation | Có số liệu 4 cấu hình |

## Đợt C — Đóng task và bàn giao
| WP | Việc |
|---|---|
| C1 | Cổng 3: Giang chốt (F7–F9 bỏ qua, nhánh Gemini/dự phòng); cập nhật STATE.md → done |
| C2 | `/devteam:learn week` (quá 7 ngày) và cập nhật docs/knowledge qua doc-keeper |
| C3 | Tách commit 3 nhóm, Giang tự gõ `/ship`: (1) scripts/eval + data/eval/.gitignore + specs; (2) backend Groq + LocalAudioStorage + test + config; (3) docs/api + AGENTS.md + CLAUDE.md |
| C4 | Gửi `review_list.csv` (~30 đáp án) cho người IT rà |

## Song song (người khác)
- Tuấn Anh: merge PR UI/UX v0.2, mục 9 (frontend lệch Figma), bài đánh giá code.
- Vũ: TTS bằng Web Speech API.

## Thứ tự
A1 → (A2 ∥ A3 ∥ A4) → B1 → B2/B2' → B3 → B4 → C1 → C2 → C3 → C4.
B1/B2 là các bước chờ ngoài; trong lúc chờ làm A2–A4.

## Rủi ro
| Rủi ro | Giảm thiểu |
|---|---|
| Gemini không có quota | Nhánh B2', ghi giới hạn vào báo cáo |
| Hạn mức ngày Groq cạn tiếp | Chạy theo cache, mỗi ngày một lượt, không lặp |
| Ablation vượt quota | Chạy trên tập con (small_n=30) |
| Chưa biết hạn nộp | Giang cho ngày để xếp lại ưu tiên (A2, A4 lên trước nếu gấp) |
