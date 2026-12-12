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
