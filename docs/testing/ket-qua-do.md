# Kết quả đo hội đồng LLM và ablation 4 cấu hình (T33, AC-16, AC-17)

Ngày chạy: 2026-12-15. Nguồn số liệu: `data/eval/report.md` (đo 144 mẫu mỗi bên), `data/eval/ablation/<cấu hình>/results/gemini.jsonl`, bảng `data/eval/ablation/ablation_table.md` sinh bằng `scripts/eval/ablation_table.py` (không gọi API). Mọi số là **mức khớp** với một người chấm không chuyên (`nguoi_cham_1`), không phải độ chính xác theo chuyên gia.

## 1. Cấu hình đo
| Mục | Giá trị |
|---|---|
| Bộ đo | 144 mẫu, 100 mẫu có nhãn người chấm, 36 câu TECHNICAL (25 có nhãn người), 24 cụm câu hỏi |
| Số lỗi | Gemini 144/144 `OK`, Groq 144/144 `OK`; 0 `INVALID`, 0 `ERROR` |
| Model đã đo (từ cache) | Gemini chấm và kiểm lỗi `gemini-3.5-flash`; Groq `openai/gpt-oss-120b`; `prompt-v3`, `rubric-v1.0` |
| **Model đang deploy** | chấm `gemini-3.8-flash` (thinkingLevel low), kiểm lỗi `gemini-3-flash-preview`. **Khác model đã đo**: số liệu dưới đây là của `gemini-3.5-flash`, chưa đo lại cho model deploy |
| Số lần chạy | một lần (`repeat=1`): chưa đo độ lặp lại |

## 2. Ablation: Gemini so với người chấm, theo cấu hình
Cấu hình tích luỹ: mỗi cấu hình thêm một bước xử lý sau cùng một lượt chấm của LLM (thiết kế: `specs/20261204-bo-do-hoi-dong-llm/design-ablation.md`). Cả bốn dùng chung cache nên không tốn lượt gọi API mới (0 lượt HTTP).

| cấu hình | mẫu OK | mẫu có quote bị hạ | nội dung 0–100 (mọi loại): MAE [CI 95%] | Spearman | độ lệch TB | nội dung 0–100 (TECHNICAL, n = 25): MAE [CI] | CORRECTNESS: QWK [CI] (n = 25) |
|---|---|---|---|---|---|---|---|
| `direct` chấm thẳng | 144 | 0 | 5,764 [4,567; 7,153] | 0,966 | −0,931 | 7,111 [4,589; 11,111] | 0,944 [0,909; 0,979] |
| `points` + đối chiếu ý | 144 | 0 | 5,958 [4,669; 7,536] | 0,965 | −0,931 | 7,889 [4,630; 12,203] | 0,983 [0,952; 1,000] |
| `quote` + quote | 144 | 1 | 6,028 [4,739; 7,654] | 0,965 | −1,000 | 7,889 [4,630; 12,203] | 0,983 [0,952; 1,000] |
| `check` + kiểm lỗi (đầy đủ) | 144 | 1 | 6,125 [4,822; 7,705] | 0,964 | −1,097 | 8,278 [5,069; 12,553] | 0,975 [0,938; 1,000] |

### Cách đọc
1. **Bốn cấu hình khớp với người chấm gần như ngang nhau**: khoảng tin cậy 95% của MAE nội dung chồng lên nhau hoàn toàn (5,8 đến 6,1 điểm trên thang 100). Với bộ này **không kết luận được cấu hình nào khớp hơn**.
2. **Đối chiếu ý (`points`) là bước có tác động rõ nhất lên CORRECTNESS**: QWK 0,944 → 0,983. Nhưng mẫu chỉ 25 và khoảng tin cậy chồng lên nhau (0,909–0,979 và 0,952–1,000), nên đây là xu hướng, chưa phải bằng chứng.
3. **Quote và kiểm lỗi không làm tăng mức khớp** (MAE nội dung nhích lên 5,8 → 6,1; độ lệch trung bình nhích −0,9 → −1,1, tức chấm nghiêm hơn người chấm một chút). Giá trị của hai bước này là **độ an toàn** (không khen bằng chứng bịa, không bỏ sót lỗi kiến thức), thứ mà mức khớp trung bình trên 144 mẫu sạch không phản ánh: chỉ 1 mẫu Gemini có quote bị hạ, nên bộ này gần như không thử được quote validator. Cần bộ mẫu cố ý chứa quote bịa và lỗi kiến thức để đo đúng tác dụng.
4. Ở `direct`, LLM vẫn thấy danh sách ý tham chiếu trong prompt (chỉ bỏ việc dùng `points` tính lại điểm); đây không phải "LLM chưa từng thấy đáp án".

## 3. Hội đồng Gemini + Groq (trích từ `data/eval/report.md`)
- Gemini so với người chấm: QWK RELEVANCE 0,921, STRUCTURE 0,922, DEPTH 0,910; điểm nội dung MAE 6,1 [4,8; 7,7], Spearman 0,964.
- Groq so với người chấm: QWK RELEVANCE 0,883, STRUCTURE 0,822 (MAE 0,56); khớp thấp hơn Gemini ở STRUCTURE.
- Gemini so với Groq: QWK 0,889 / 0,861 / 0,911 (RELEVANCE/STRUCTURE/DEPTH), CORRECTNESS 0,974 (n = 36). Hai LLM đồng thuận với nhau **không chứng minh kết quả đúng**.
- Bộ cấu tạo (transcript máy ghép): Gemini phát hiện ý bị bỏ 30/30 và bắt hoán đổi 13/13; **recall có thể cao ảo**, không kết luận.

## 4. Giới hạn (bắt buộc đọc trước khi trích số)
1. Chuẩn so sánh là **một người chấm không chuyên**; không có độ đồng thuận người–người nên không có mức trần tham chiếu. `claude_blind` là LLM và là bên viết bộ gold, không độc lập.
2. Bộ gold là gold tổng hợp, không phải dữ liệu thi thật do chuyên gia chấm.
3. Cỡ mẫu nhỏ: nhóm theo loại câu n = 25; CORRECTNESS chỉ 25 mẫu có nhãn.
4. Model đã đo (`gemini-3.5-flash`) khác model deploy (`gemini-3.8-flash`); chưa đo lại.
5. Bản port Python (`scripts/eval`) lệch nguồn Java ở `GeminiLlmClient.java` do thêm `thinkingLevel` và timeout (PR #101). Ablation chạy với `--allow-stale-port`; thay đổi đó không chạm prompt, đối chiếu ý, quote hay kiểm lỗi (logic được ablation), nhưng cần chốt lại `SOURCE_PIN.md` sau khi đối chiếu tay.
6. Chạy một lần, LLM không tất định: chưa đo độ lặp lại.
7. Giá và hạn mức nhà cung cấp chưa xác minh nên không đưa chi phí.
8. Bước kế được khuyến nghị: người IT rà khoảng 30 câu lệch (`data/eval/review_list.csv`) và rà `reference_answer`.

## 5. Tái lập
```
PYTHONUTF8=1 python scripts/eval/cli.py run --providers gemini --ablation all --max-calls 5 --allow-stale-port   # đọc cache, 0 lượt HTTP
PYTHONUTF8=1 python scripts/eval/ablation_table.py
```
(Python có `requests`; trên máy này dùng `anaconda3/python`.)
