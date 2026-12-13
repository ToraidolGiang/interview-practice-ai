# Bộ đo độ chính xác offline bằng hội đồng LLM
status: awaiting-gate-3
type: feature
created: 2026-12-04
level: standard
risk: normal — công cụ offline trong scripts/eval/, không đổi code production, API, schema hay phân quyền; chỉ dùng khóa API có sẵn trong .env (không in ra)

## Tóm tắt
Bộ đo offline: chạy 144 mẫu gold qua Gemini và Groq, tính QWK/MAE/độ lệch giữa hai bên, so với 100 nhãn người (nguoi_cham_1) và claude_blind kèm khoảng tin cậy bootstrap; sinh bộ kiểm thử "đúng theo cấu tạo" cho verdict/errors; xuất ~30 câu lệch để người IT rà reference_answer. Báo cáo chỉ khẳng định khớp người không chuyên và hội đồng LLM, không phải đúng theo chuyên gia.

## Usage
| Bước | Agent | Model | Token | Tool-use | Thời gian |
|---|---|---|---|---|---|

Tri thức: chưa cập nhật — chạy /devteam:learn <task-id> theo đợt
Số vòng: test-fix 0 · review-fix 0 · DESIGN_ISSUE 0

## Nhật ký quyết định
- 2026-12-04 — Tạo task, level standard, risk normal — Giang yêu cầu
- 2026-12-04 — Không dùng Claude làm giám khảo chạy mới; hội đồng chỉ Gemini + Groq. claude_blind.jsonl sẵn có vẫn dùng làm điểm so sánh — Giang chốt. Có chạy thử ~5 mẫu để ước lượng token trước khi chạy cả bộ
- 2026-12-04 — Cổng 1 duyệt: Q1=A (port working tree prompt-v3/rubric-v1.0), Q2=A (--max-calls bắt buộc truyền khi chạy đủ), Q3=A (transcript tổng hợp ghép tự động + file override); D1–D8, G1–G10 giữ nguyên — Giang duyệt
- 2026-12-04 — Impact xong (4 rủi ro Cao R-I1, R-I8, R-S4, R-S1 xử lý trong thiết kế). Q4=B: tạo data/eval/.gitignore riêng, không sửa .gitignore gốc — Giang duyệt
- 2026-12-04 — Cổng 2 duyệt (14 WP, 7 wave; wave đã sắp lại theo phụ thuộc; bảng truy vết AC-1..37 trong design.md) — Giang duyệt. Bắt đầu Wave 1 (T1, T2)
- 2026-12-04 — Wave 1 DONE (T1 15 test, T2 43 test; unittest discover 58/58). Ghi chú: chạy CLI bằng python scripts/eval/cli.py (không -I); data/eval/.gitignore tạo lúc chạy
- 2026-12-04 — Wave 2 DONE (T3 72 test gộp port, T6 18, T7 12; unittest discover 117/117). Kiểm độc lập: SYSTEM_PROMPT bản Python trùng từng ký tự (2954 ký tự) với PromptBuilder.SYSTEM_PROMPT chạy thật (dump bằng reflection từ backend/target/classes). Lưu ý: comment 'Java: file:dòng' trong validator/scorer/knowledge là số dòng ước lượng — check-sync (T8) phải băm nội dung, không dựa số dòng. point_index tính từ 0 (T7). Hoán đổi được 13/30 ý, 49 biến thể
- 2026-12-04 — Wave 3 DONE (T4 21 test, T8 13, T10 8, T11 6, T12 8). SOURCE_PIN.md đã chốt (prompt-v3/rubric-v1.0) và check-sync mã 0. Quy ước chỉ số ý: kết quả chấm points[].index đếm TỪ 1 (như LLM); point_index trong swaps/biến thể T7 đếm TỪ 0. T11 lệch quy ước -> giao sửa. Thêm small_n=30, review_top_n=30 vào config.json/config.py. Mã thoát CLI: 0 ok, 2 lỗi vận hành/tham số/khóa/thiếu max-calls/thiếu pin, 3 port lệch, 4 chưa hoàn tất
- 2026-12-04 — Wave 3 kiểm: unittest 174/174, scripts/gold và data/gold không đổi, chưa có data/eval (chưa gọi API). Bắt đầu Wave 4 (T5)
- 2026-12-04 — Wave 4 DONE (T5: cache 8, pipeline 11, runner_budget 9; unittest 202/202). Ghi chú: ERROR không đặt state.complete=false, chỉ đếm — báo cáo phải nêu số ERROR theo provider. Bắt đầu Wave 5 (T9)
- 2026-12-04 — Wave 5 DONE (T9: pilot 7, cli 10; unittest 219/219). Giả định T9 cần Giang rà: định dạng config.prices {provider:{input_per_1m,output_per_1m}}; biên an toàn trần lượt gọi = 1.3x + 10; pilot mặc định max-calls = mẫu x provider x 4; --limit lấy N mẫu đầu. Bắt đầu Wave 6 (T13)
- 2026-12-04 — Wave 6 DONE (T13: report 12, deterministic 2, output_scan 7; unittest 240/240). Pilot thật (5 mẫu, 36/40 lượt, mặc định backend lỗi 503 nên dùng GEMINI_LLM_MODEL=GEMINI_CHECK_MODEL=gemini-3.5-flash — Giang duyệt): Groq OK 4/5 (1 lỗi 429), token 7044 vào/7988 ra; Gemini ERROR 5/5 (429 x4, TIMEOUT x1). Thăm dò model Gemini lúc đó: 3.8-flash, 3-flash-preview, 3.1-flash-lite = 503; 3.7-flash = 429; 2.5-flash = 404; 3.5-flash = 200 nhưng 16-22s cho prompt tối giản (timeout 60s dễ vỡ). Groq header: 8000 token/phút, 1000 request (cửa sổ chưa xác minh) -> ~3.5k token/lượt chấm = chỉ ~2 lượt/phút; ngoại suy 144 mẫu ~400k token Groq nên cần pacing >=~50 phút. Trần --max-calls 1204 gợi ý bị phóng đại bởi retry 429, chưa tin được
- 2026-12-05 — Giang duyệt thêm WP T15 (pacing theo hạn mức): Wave 7; T14 xuống Wave 8. Giả định cần rà: groq tpm 8000 (từ header), hạn mức ngày Groq và mọi hạn mức Gemini chưa xác minh (null), gemini timeout 120s, concurrency 1/provider, chars_per_token=3, token ra ước 2000/1000, mẫu nhận diện hạn mức ngày, Retry-After trần 65s, retry allowance 0.1
- 2026-12-05 — T15 DONE (pacing; unittest 277/277), T14 DONE (README hoàn thiện; kiểm phạm vi: không file lạ, scripts/gold và data/gold không đổi, data/eval/cache được ignore, khớp 'AIza'/'gsk_' chỉ là 2 chuỗi giả ở test_secrets.py và khóa thật không có trong file nào khác). Cả 15 WP xong. Bắt đầu Bước 6-7: tester + reviewer song song
- 2026-12-05 — Tester: PASS offline (279/279, 36/37 AC có test; AC-36 không kiểm bằng test, đã kiểm bằng lệnh phạm vi T14). Reviewer vòng 1: REQUEST_CHANGES (F1 MAJOR: run 'hoàn tất' dù mọi mẫu ERROR; F2,F3 MINOR; F4 NIT) — lưu ý reviewer chưa đọc nhiều file. Bắt đầu review-fix vòng 1 (F1-F4 + E2). Quyết định mặc định: F1 chỉ cảnh báo + cờ has_errors trong state, KHÔNG thêm mã thoát mới (giữ hợp đồng 0/2/3/4); đưa ra Cổng 3 để Giang chốt
- 2026-12-05 — FIX1 DONE (F1-F4,E2; unittest 286/286). Reviewer vòng 2: APPROVE có điều kiện; mới F5 MINOR (ngoại lệ lạ làm run chết không ghi state), F6 NIT; chưa đọc sync_check/pilot/agreement + 28 AC. Bắt đầu review-fix vòng 2 (F5,F6) song song với reviewer ngắn
- 2026-12-05 — Review vòng 3: APPROVE phần được giao; F7-F9 (sync_check) và F10 (agreement KeyError phòng thủ) đều MINOR, chưa sửa, chờ Giang chốt ở Cổng 3
- 2026-12-05 — FIX2 DONE (F5 ERROR_INTERNAL + dừng khi OSError, F6; unittest 289/289). Tới Cổng 3
- 2026-12-05 — F10 sửa (290/290). Giang giao quyền duyệt tối ưu. Pilot lại: Groq 5/5, Gemini 0/5 (429 ổn định). Chạy đủ với Groq riêng: 84/144 OK rồi cạn hạn mức ngày (exit 4). Còn 60 mẫu Groq + toàn bộ Gemini chờ hạn mức hồi; chạy lại 'run --providers groq --max-calls 250' để tiếp tục từ cache. F7-F9 bỏ qua (MINOR)
- 2026-12-05 — Ghi NEXT.md cho ngày mai
