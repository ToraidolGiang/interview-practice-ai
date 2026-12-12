## Góc nhìn: hiện trạng liên quan tới bộ đo độ chính xác offline cho chấm điểm LLM
### Điểm vào
- scripts/gold/metrics.py:171 main(); CLI `--ref --pred(lặp) --split calibration|holdout|all`; chỉ dùng thư viện chuẩn.
- Backend chấm: LlmScorer.score(request, transcript) — backend/.../service/ai/LlmScorer.java:41 (cần LlmClient bean + validator + QuoteValidator + CorrectnessCalculator; không có main/CLI offline).
- Dựng prompt: PromptBuilder.build(...) — PromptBuilder.java:57.
### Luồng thực thi (chấm một mẫu, cần tái tạo ở Python)
1. PromptBuilder: system = SYSTEM_PROMPT (PromptBuilder.java:24-54, `%s`=rubric-v1.0, RubricConfig.java:18; PROMPT_VERSION prompt-v3 :19). User prompt (:59-73): "Loại câu hỏi: T", "Các tiêu chí cần chấm: [RELEVANCE, STRUCTURE, ...]" (List<Code>.toString), "Câu hỏi: ...", nếu TECHNICAL có ý: "Các ý của đáp án tham chiếu (đối chiếu từng ý, index bắt đầu từ 1):\n1. ...", cuối `<transcript>..</transcript>` (thẻ transcript trong nội dung thay bằng " "). Lưu ý dòng 53 có literal `\n` trong text block (không phải xuống dòng thật) — sao chép nguyên văn.
2. ReferencePoints.parse (ReferencePoints.java:15-36): tách theo dòng, bỏ tiền tố `^\s*(?:[-*•–]|\d{1,2}[.)])\s*`, bỏ dòng rỗng, tối đa 10 ý.
3. Gemini: POST /v1beta/models/{model}:generateContent, header x-goog-api-key, body systemInstruction + contents + generationConfig{temperature=ai.llm.temperature (0.2), responseMimeType=application/json, responseSchema} — GeminiLlmClient.java:50-68; schema GeminiLlmClient.java:93-126 (criteria minItems=maxItems=số mã; points minItems=maxItems=số ý, chỉ khi có ý; required offTopic,injectionSuspected,criteria,feedbackText[,points]; sampleAnswer nullable không required). Kết quả = candidates[0].content.parts[0].text (:72).
4. Groq: GroqChat.complete (GroqChat.java:29-52): POST {base}/chat/completions, Bearer, response_format=json_object, system = SYSTEM_PROMPT + "\n\nChỉ trả về MỘT đối tượng JSON hợp lệ, đúng JSON Schema sau, không kèm văn bản nào khác:\n" + schema; schema đổi qua toJsonSchema (type viết thường, nullable -> ["string","null"]) :56-77. Cùng schema/ prompt như Gemini (GroqLlmClient.java:47-51). Không gửi reasoning_effort/max_tokens.
5. LlmResultValidator (LlmResultValidator.java:41-160): points phải đúng N phần tử, index 1..N không trùng, verdict thuộc enum; criteria đủ/đúng mã loại câu, score nguyên 1-5, không trùng; offTopic/injectionSuspected boolean; sai -> INVALID_RESULT.
6. LlmScorer.scoreOnce (:51-62): checkPoints :92-104 — verdict COVERED/PARTIAL mà quote không "supported" thì hạ 1 bậc (COVERED->PARTIAL, PARTIAL->MISSING), quoteInvalid=true; applyCorrectness :107-122 ghi đè điểm CORRECTNESS = CorrectnessCalculator.score(points, errorCount); QuoteValidator.check: tiêu chí score>=3 mà quote không hợp lệ -> hạ về 2 (QuoteValidator.java:53-66); invalid*2 > số tiêu chí -> ném lỗi, OneRetry thử lại 1 lần (tối đa 2 lần gọi).
7. QuoteValidator.isValid (:74-94): normalize = NFC + lowercase + mọi ký tự không phải \p{L}\p{N} thành khoảng trắng + trim (:100-106); tách quote bằng `\.{2,}|…`; bỏ mảnh <3 từ nếu còn mảnh dài; hợp lệ khi >50% mảnh là chuỗi con của transcript đã chuẩn hóa; quote null/rỗng = không hợp lệ.
8. CorrectnessCalculator.score (CorrectnessCalculator.java:30-50): sum = COVERED +1, PARTIAL +0.5, INCORRECT -0.5, MISSING 0; trừ 0.5*errorCount; coverage = max(0, sum/N); điểm = 1 + round_HALF_UP(4*coverage).
9. Lỗi kiến thức (chỉ TECHNICAL có ý): GeminiKnowledgeErrorDetector.SYSTEM_PROMPT :41-49; userPrompt :130-141 ("Câu hỏi: ...", "Gợi ý kiến thức chuẩn:\n- ..." mỗi ý, `<transcript>`); schema :143-154 {errors:[{quote,explanation}]}; temperature 0.1, thinkingLevel minimal (application.yml:62), model gemini-3-flash-preview (:61), MAX_ERRORS=5 (:36), bỏ phần tử thiếu trường/quote rỗng (:116-126). Sau đó LlmScorer.keepSupported :68-76 (chỉ giữ lỗi có quote nằm trong transcript) rồi penalize :82-89 (tính lại CORRECTNESS với errorCount). GroqKnowledgeErrorDetector.java (64 dòng, chưa đọc chi tiết) dùng GroqChat + check-model.
10. ScoreCalculator.calculate (ScoreCalculator.java:35-64): points = w*(s-1)/4; không Delivery: total = content = Σ w(s-1)/4 *100/Σw; offTopic -> min(total,30); làm tròn 1 chữ số HALF_UP. Python tương đương đã có: metrics.content_score (metrics.py:82-86).
### Pattern & quy ước
- Lớp tính điểm là lớp thuần (không I/O) -> dễ port; client HTTP tách interface LlmClient (LlmClient.java, 12 dòng) nên có thể gọi LlmScorer offline bằng test Spring/Mockito với client giả hoặc client thật (không có sẵn main/runner; chưa tìm thấy). Mọi comment/message bằng tiếng Việt. Khóa API qua header, không log.
- Trọng số: RubricConfig.java:28-31 (BEHAVIORAL 20/30/40; SITUATIONAL 25/25/40; TECHNICAL 15/15/25/35; INTRO 25/30/35) trùng WEIGHTS ở metrics.py:25-30.
### Phụ thuộc & nơi dùng chung
- GeminiLlmClient.responseSchema (static, package-private) được GroqLlmClient dùng lại; SYSTEM_PROMPT là package-private static (test cùng package truy cập được). TRANSCRIPT_TAG regex lặp ở PromptBuilder và detector.
### Rủi ro / điểm dễ vỡ
- Port Python có 2 bản logic (prompt, schema, quote, công thức) -> lệch khi backend đổi PROMPT_VERSION (hiện prompt-v3, file đang M trong git: PromptBuilder, GeminiLlmClient, RubricConfig, ScoreResultWriter chưa commit). Nên ghi hash/phiên bản prompt vào kết quả đo.
- Java String.toLowerCase(ROOT)/Normalizer vs Python .lower()/unicodedata: gần giống nhưng đ/Đ, tổ hợp dấu cần kiểm; `\p{L}\p{N}` ≠ `\w` của Python (dùng regex module hoặc lọc bằng unicodedata.category).
- Round HALF_UP của Java vs round() banker's của Python (dùng decimal/ floor(x+0.5)).
- Retry: backend gọi tối đa 2 lần; bộ đo cần mô phỏng để số liệu "tỷ lệ INVALID_RESULT" khớp.
- Groq json_object không ép schema -> tỷ lệ vi phạm schema cao hơn; thời gian chờ HTTP backend 15s (application.yml:54-56) — bộ đo nên đặt timeout riêng.
- Bảo mật: .env tồn tại với GEMINI_API_KEY và GROQ_API_KEY đã đặt (chỉ kiểm có/không; không in giá trị).
### Lệch giữa tri thức và code
- HUONG_DAN_CHAM.md nhắc rubric-v1.1 còn RubricConfig.RUBRIC_VERSION = rubric-v1.0 (RubricConfig.java:18) — chưa xác minh docs/business.
- README gold nói "chấm 100 câu": khớp (rating_set True = 100). nguoi_cham_1.jsonl 100 dòng.
### Phần 1 — scripts/gold hiện có (tái dùng)
- metrics.py: có quadratic_weighted_kappa :36 (thang 1-5 cố định, None nếu mẫu số 0), spearman :71, mean_absolute_error :78, length_baseline_qwk :126, content_score :82, load_labels/load_gold :89-97, select_items :100, validate :111, report :143. KHÔNG có bootstrap CI, không có Cohen/QWK nhiều rater, không có precision/recall. --pred đầu tiên mới được chấm điểm, các --pred còn lại chỉ tính độ lặp lại (:164-167). Có test_metrics.py (127 dòng). import_ratings.py (71 dòng): CSV -> labels; build_gold.py (212 dòng): source/*.jsonl -> gold_v1.jsonl + rater.html/sheet (chưa đọc kỹ).
- gold_v1.jsonl: trường id, split, rating_set, question_id, question_type, position, level, question, reference_answer, transcript, word_count. 144 dòng = 24 câu hỏi x 6 trả lời (5 mức + 1 đối chứng). calibration 96 (rating_set: 13/loại=52; 44 không chấm), holdout 48 (12/loại, đều rating_set).
- labels/*.jsonl: {"id","scores":{RELEVANCE,STRUCTURE,DEPTH[,CORRECTNESS]},"off_topic":bool,"rater"}; thang 1-5; claude_draft thêm target_tier, note. nguoi_cham_1: 100 dòng, 8 off_topic=true (off_topic <=> RELEVANCE=1 theo HUONG_DAN_CHAM.md). claude_blind & claude_draft: 144 dòng. Tiêu chí: TECHNICAL có thêm CORRECTNESS, các loại khác 3 tiêu chí (metrics.py:25-30). DELIVERY bỏ.
- TECHNICAL: 36 mẫu (6 câu hỏi x 6), cả 36 có reference_answer; mỗi cái đúng 5 dòng gạch đầu dòng "- ..." (dạng ReferencePoints.parse tách được). Chỉ 6 reference_answer khác nhau -> bộ kiểm thử "đúng-theo-cấu-tạo" có tối đa 6x5=30 ý gốc (chưa đọc văn bản ngoài mẫu DNS: A/CNAME/MX/PTR/SOA).
### Phần 3 — cấu hình
- .env.example: GROQ_API_KEY (:12), GEMINI_API_KEY (:19), tuỳ chọn AI_PROVIDER, GROQ_STT/LLM/CHECK_MODEL, GEMINI_BASE_URL/STT/LLM/CHECK_MODEL (:8-25). application.yml:38-63: gemini base https://generativelanguage.googleapis.com, llm-model mặc định gemini-3.8-flash, check-model gemini-3-flash-preview; groq base https://api.groq.com/openai/v1, llm/check model openai/gpt-oss-120b; llm.temperature 0.2; llm.timeout 15s; check.timeout 8s.
- Python 3.14.6 (anaconda); import requests, numpy, scipy đều OK.
- Quota/giới hạn tốc độ của Gemini/Groq: chưa thấy trong docs (grep chỉ ra giới hạn ngày 20 lượt/user, 429 nội bộ — Ban_Giao_Tien_Do_20261119.md:49).
### File then chốt
1. backend/.../service/ai/PromptBuilder.java:24-75
2. backend/.../service/ai/GeminiLlmClient.java:48-126
3. backend/.../service/ai/LlmScorer.java:51-123
4. backend/.../service/scoring/QuoteValidator.java:53-106
5. backend/.../service/scoring/CorrectnessCalculator.java:30-50
6. backend/.../service/ai/GeminiKnowledgeErrorDetector.java:41-154
7. backend/.../service/ai/GroqChat.java:29-77
8. scripts/gold/metrics.py:36-168
9. backend/.../service/scoring/ReferencePoints.java:15-36; ScoreCalculator.java:35-64
10. backend/src/main/resources/application.yml:38-63
## Chưa xác minh
- Có test Spring nào đã gọi LlmScorer với client giả (gợi ý cách chạy offline) — chưa grep src/test.
- Nội dung LlmResultValidator dòng 1-40, GroqKnowledgeErrorDetector, build_gold.py, import_ratings.py, 5 ý của 5 câu TECHNICAL còn lại.
- Model Gemini mặc định (gemini-3.8-flash) có hỗ trợ responseSchema/temperature như mô tả; quota thực tế của khóa trong .env; hành vi gpt-oss-120b với json_object.
- Gemini detector dùng thinkingLevel; Groq detector có tham số tương đương không.
- Lệch rubric-v1.0 vs v1.1; thay đổi chưa commit của prompt-v3 có phải bản chốt không.
