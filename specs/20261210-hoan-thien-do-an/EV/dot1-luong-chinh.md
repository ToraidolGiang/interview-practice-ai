# Đợt 1, T6: chạy luồng chính trên máy bằng giọng thật (AC-4, AC-10)

Ngày: 2026-12-12. Môi trường: `docker compose up` (backend + Postgres 16), frontend `npm run dev`, Chrome, micro thật, `AI_PROVIDER=groq`, `AUDIO_STORAGE=local`. Nguồn số liệu: truy vấn trực tiếp DB cục bộ (không ghi transcript).

## AC-4: ghi âm tiếng Việt, nộp, chấm
Kết quả: **4/4 phiên `SCORED` liên tiếp, 0 lỗi, 0 `FAILED`** (yêu cầu 3/3).

| Phiên | Loại câu | Thời lượng | Điểm tổng | Điểm tiêu chí | STT (ms) | LLM (ms) | Chấm xong |
|---|---|---|---|---|---|---|---|
| 645fbc5b | INTRO | 47 s | 66,3 | DEPTH 4, RELEVANCE 5, STRUCTURE 2 | 6095 | 4804 | 11,1 s |
| b0e4ccde | BEHAVIORAL | 49 s | 80,0 | DEPTH 4, RELEVANCE 5, STRUCTURE 4 | 2114 | 2940 | 5,2 s |
| d07cf324 | TECHNICAL | 57 s | 58,8 | CORRECTNESS 2, DEPTH 4, RELEVANCE 5, STRUCTURE 3 | 2863 | 5236 (2 lượt) | 9,1 s |
| 0cdf9701 | TECHNICAL (cùng câu) | 46 s | 56,3 | CORRECTNESS 3, DEPTH 3, RELEVANCE 4, STRUCTURE 3 | 1273 | 4948 (2 lượt) | 7,1 s |

- Model chấm: `openai/gpt-oss-120b` (Groq), `prompt-v3`, `rubric-v1.0`.
- Mỗi phiên đều có transcript, điểm từng tiêu chí kèm trích dẫn, WPM (175–210), số từ đệm (0–1), phản hồi, câu mẫu. Hai phiên TECHNICAL có 5 ý và 5 lỗi (lượt kiểm lỗi chạy).
- `tts_audio_key` rỗng ở cả 4 phiên (chưa sinh audio cho câu mẫu).
- Log backend: không có WARN/ERROR ngoài cảnh báo cấu hình dev (audio local, open-in-view).

## Vấn đề phát hiện
1. **STT (Groq) nghe sai thuật ngữ kỹ thuật** ở hai phiên TECHNICAL: tên lớp và ký hiệu độ phức tạp bị chép sai (ví dụ `O(n)`, `HashMap`, `get`), một số từ tiếng Việt chung bị chép nhầm. Điểm CORRECTNESS bị kéo xuống (2 và 3) dù nội dung nói đúng.
2. Phiên INTRO có STRUCTURE = 2 và 1 trích dẫn bị đánh `quote_invalid`, dù bài nói có cấu trúc rõ: nghi chấm khắt khe hoặc trích dẫn lệch do transcript.
3. Độ trễ chấm 5–11 s với bài 46–57 s (đạt).

## AC-10: sửa transcript và chấm lại
Kết quả: **đạt**. Thực hiện qua API trên tài khoản thử riêng (trình duyệt của người điều phối không đăng nhập tài khoản của Giang), dùng lại file ghi âm của phiên 0cdf9701 (câu HashMap), phiên mới 2338db72.

| Lượt | Transcript | Điểm tổng | RELEVANCE | STRUCTURE | DEPTH | CORRECTNESS | Thời gian |
|---|---|---|---|---|---|---|---|
| 1 (chấm từ STT) | STT gốc | 48,8 | 3 | 2 | 3 | 3 | 14,2 s |
| 2 (`/rescore`) | đã sửa đúng thuật ngữ | 83,8 | 5 | 5 | 4 | 4 | 8,1 s |

- `api_usages` của phiên: STT 1 lượt, LLM 4 lượt (chấm + kiểm lỗi, rồi chấm lại + kiểm lỗi): chấm lại **không gọi lại STT**, đúng thiết kế.
- `evaluation_attempts` có 2 dòng: chấm lại được tính vào hạn mức ngày.
- Điểm mới bám theo transcript đã sửa (transcript lưu đúng nội dung mới).
- Cùng một file ghi âm, lượt chấm đầu ra 48,8 còn phiên gốc của Giang ra 56,3: kết quả STT + LLM không hoàn toàn lặp lại giữa các lần chạy (độ lệch khoảng 7 điểm).
- Thông báo hết hạn mức ngày (`DAILY_LIMIT_EXCEEDED`, 429): chưa thử trực tiếp để tránh đốt quota Groq; đã có test `EvaluationDailyLimitTest` và `RescoreIntegrationTest`.

## Model chốt
`openai/gpt-oss-120b` trên Groq, chạy ổn 4/4 lần. Thử `responseSchema` và Gemini để so sánh: chưa làm (phụ thuộc quota, thuộc T31/T33).

---

# Chạy lại trên bản deploy EC2 (Gemini), 2026-12-14

Môi trường: https://13-215-109-160.sslip.io (EC2 t3.small Singapore, Caddy + backend + Postgres 16, `AUDIO_STORAGE=s3`), Chrome thật, micro thật, `AI_PROVIDER=gemini` (STT `gemini-3.5-transcribe`, chấm `gemini-3.8-flash`, kiểm lỗi `gemini-3-flash-preview`), `rubric-v1.0`, `prompt-v3`. Nguồn số liệu: truy vấn `practice_sessions`, `score_*`, `api_usages` trên Postgres của bản deploy và log backend. Không ghi transcript.
Kịch bản ghi âm: 3 lượt (đủ ý, STAR có từ đệm, cố tình sai một ý).

## AC-4
Kết quả: **3 phiên `SCORED`, nhưng chỉ 2/3 chạy thẳng**; lượt 3 lỗi `LLM_ERROR` ở lần chấm đầu, phải chấm lại thủ công mới `SCORED`. Chưa đạt "3/3 liên tiếp" theo nghĩa chặt.

| Phiên | Loại câu | Thời lượng | Điểm tổng | Nội dung | WPM | Từ đệm | Thời gian chấm |
|---|---|---|---|---|---|---|---|
| c410a805 | TECHNICAL | 39 s | 93,8 | 93,1 | 178 | 0 | 14,7 s |
| e239717a | BEHAVIORAL | 48 s | 90,0 | 88,9 | 151 | 1 | 11,0 s |
| cb1d6624 | TECHNICAL (cố tình sai) | 23 s | 35,0 | 29,2 | 232 | 0 | 14,1 s (sau chấm lại) |

- Lượt 1: 5/5 ý COVERED, CORRECTNESS 5. Lượt 3: ý 1 và 5 INCORRECT, ý 2 và 4 PARTIAL, ý 3 COVERED, CORRECTNESS 2.
- Không tiêu chí hay ý nào bị hạ vì quote sai (`quote_invalid` = false ở cả ba).
- Từ đệm lượt 2 đếm 1 trong khi người nói chủ ý 3: STT có thể bỏ từ đệm (hạn chế đã biết của rubric), chưa đủ mẫu để kết luận.
- Thời gian chấm ≤ 12 s: 1/3 lượt.

## Lỗi chặn luồng gặp phải
**Timeout LLM 15 s.** Lượt 3: hai lần gọi LLM chấm chính (lần đầu và lần thử lại tự động) đều dừng đúng 15,0 s (`api_usages.latency_ms` 15014 và 15002), pipeline báo `LLM_ERROR`. Cấu hình hiện tại: `ai.llm.timeout = 15s`, `ai.check.timeout = 8s` (`application.yml`, chưa có biến môi trường). Các lần chấm chính thành công mất 9,3 / 12,4 / 13,2 / 10,7 s.
**Lượt kiểm lỗi kiến thức bị bỏ qua do timeout 8 s.** Hai lần (lượt 3 và lần chấm lại AC-10) lần gọi kiểm dừng đúng 8,0 s, log `Bỏ qua kiểm lỗi kiến thức`; lượt 1 kiểm xong 4,2 s. Hệ quả: lượt 3 có lời nói sai nhưng `score_errors` rỗng, điểm CORRECTNESS 2 đến từ đối chiếu ý, không từ kiểm lỗi.

## AC-10: sửa transcript và chấm lại
Kết quả: **đạt**, làm trên giao diện (tài khoản Giang), phiên c410a805: bỏ câu nói ý 4 (số đặc trưng tối đa) khỏi transcript, bấm "Lưu & chấm lại".

| Lượt | Điểm tổng | Nội dung | Ý 4 | Thời gian | Model |
|---|---|---|---|---|---|
| 1 (STT gốc) | 93,8 | 93,1 | COVERED | 14,7 s | gemini-3.8-flash |
| 2 (đã sửa) | 75,0 | 72,2 | MISSING | 10,7 s (chấm) | gemini-3.8-flash |

Nhận xét AI nêu đúng phần thiếu (`max_features`). Lần chấm lại không gọi STT (`api_usages` không có dòng STT mới). Lượt kiểm lỗi của lần này cũng timeout 8,0 s.

## Khảo sát độ trễ (đo trực tiếp từ EC2, request tương đương, schema đơn giản hoá)
`gemini-3.8-flash`, 4 lần mỗi cấu hình, đầu ra ~950 token:

| Cấu hình | Thời gian từng lần (ms) | Trung vị | Token suy nghĩ |
|---|---|---|---|
| Mặc định (như mã hiện tại, không `thinkingConfig`) | 8009, 7048, 10310, 7948 | 8,0 s | 310–507 |
| `thinkingLevel: low` | 7939, 4836, 7029, 7865 | 7,4 s | 0 |
| `thinkingLevel: minimal` | HTTP 400 "MINIMAL is not supported" | không dùng được | |
| `gemini-3-flash-preview` + minimal (model kiểm lỗi, cùng đầu ra lớn) | 17484, 12730, 13770, 12191 | 13,3 s | 0 |

Biến thể không có `sampleAnswer` (~800 token ra): mặc định 5808, 8313, **26199**, 8270 (trung vị 8,3 s); `low` 5409, 4426, 13249, 5817 (trung vị 5,6 s).
Giới hạn: n = 4 mỗi ô, schema và prompt đơn giản hơn bản thật (trong ứng dụng thật quan sát 9–15 s, cao hơn 7–10 s đo ở đây; chưa rõ nguyên nhân), một thời điểm, một vùng, chưa đo kiểm lỗi bằng đúng prompt. Chỉ dùng để chọn hướng, không để cam kết số.

## Sau tối ưu (PR #101: thinkingLevel low, timeout chấm 30 s, kiểm lỗi 15 s), 2026-12-14
Chấm lại phiên cb1d6624 (lượt 3, lời nói sai) trên bản deploy mới, transcript giữ nguyên, chỉ thêm câu "Em xin cảm ơn." để nút lưu bật:
- Lượt chấm chính 9,3 s, lượt kiểm lỗi 2,6 s, **không timeout**, trạng thái `SCORED`.
- Lượt kiểm lỗi giờ ghi được 1 lỗi kiến thức (độ sâu càng lớn thì mô hình càng đơn giản; thực tế càng phức tạp và dễ quá khớp); trước đó `score_errors` rỗng. Điểm 35,0 → 38,8 (có thêm trừ lỗi hợp lý, nội dung 29,2 → 33,3; phần chênh còn do LLM chấm lại không tất định).
Giới hạn: một lần chấm, chưa đủ để kết luận độ trễ trung vị; cần T34 (14 mẫu).

## Model chốt (2026-12-15, Giang quyết định)
**Gemini là provider chính (`gemini-3.8-flash`, thinkingLevel low), Groq (`openai/gpt-oss-120b`) là phụ** (đổi bằng `AI_PROVIDER=groq` trong `deploy/.env` rồi `docker compose up -d`). Căn cứ: lần chạy EC2 ở trên (AC-10 đạt, kiểm lỗi hoạt động sau PR #101) và bộ đo 144 mẫu mỗi bên (`data/eval/results`). Chưa đo độ trễ 14 mẫu (T34).
