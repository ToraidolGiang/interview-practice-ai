# Phân tích ảnh hưởng: Bộ đo độ chính xác offline bằng hội đồng LLM

Phạm vi: task không đổi code production. Ảnh hưởng chính là (1) chạm gián tiếp tệp/CI hiện có, (2) nguồn lệch Java-Python, (3) rò rỉ khóa/dữ liệu và quota. Dựa trên explore.md; đọc thêm: ci.yml:1-20, .gitignore:14-50, application.yml (grep model), danh sách test Java.

## Điểm thay đổi gốc
| # | Thành phần | File/Symbol | Lý do phải đổi |
|---|---|---|---|
| C1 | Mã bộ đo mới | `scripts/eval/` (mới) | Port prompt/schema/công thức, runner, thống kê, báo cáo |
| C2 | Quy tắc git-ignore | `.gitignore` (đang `M` chưa commit) | Thêm `data/eval/cache/` (và phản hồi thô) |
| C3 | Đầu ra | `data/eval/` (mới) | report.md, metrics_*.csv, review_list.csv, synthetic/ |
| C4 | Tệp cấu hình đo | `scripts/eval/config.json`, `swaps.json` (mới) | Retry/timeout/đơn giá; danh sách hoán đổi viết tay |

## Ảnh hưởng lan truyền
| # | Thành phần bị ảnh hưởng | Loại | Bằng chứng | Rủi ro | Cần làm |
|---|---|---|---|---|---|
| I1 | `.gitignore` chỉ có `data/raw/` và `data/interim/review.csv`; `data/eval/` chưa bị ignore | config | .gitignore:18-19, :36-37 | **Cao** (cache phản hồi thô/transcript có thể bị `git add .`) | Thêm dòng `data/eval/cache/` vào .gitignore TRƯỚC khi chạy bất kỳ lệnh gọi API nào; kiểm bằng `git check-ignore -v data/eval/cache/x.jsonl`; vì .gitignore đang `M` chưa commit, chỉ thêm 1-2 dòng, không đụng phần Giang đã sửa |
| I2 | `.gitignore` đã chặn `.env` nhưng `.env.example` đang `M` | config | .gitignore:2; git status | Thấp | Bộ đo đọc `.env` ở gốc repo bằng parser tự viết; không in giá trị; test AC-3 quét `data/eval/` tìm giá trị khóa |
| I3 | `scripts/gold/metrics.py` tái dùng: có hàm `quadratic_weighted_kappa`, `spearman`, `mean_absolute_error`, `content_score`, `WEIGHTS`, `load_labels`, `load_gold` | code | metrics.py:25-30, 36, 71, 78, 82, 89-97 | TB | Không có `__init__.py` ở scripts/ hay scripts/gold/ -> import bằng `sys.path.insert(0, ROOT/"scripts"/"gold")` rồi `import metrics`; KHÔNG sửa file (AC-36). Kiểm trước khi code: `grep -n "__main__" scripts/gold/metrics.py` (import không được chạy `main()`) và xem cách test_metrics.py import để làm theo |
| I4 | `metrics.content_score` dùng round Python? | code | metrics.py:82-86 (chưa đọc thân hàm) | TB | Mở metrics.py:82-86 xác nhận làm tròn; nếu dùng `round()` banker thì viết lại hàm riêng HALF_UP ở scripts/eval, không sửa metrics.py; đối chiếu bằng test ví dụ ScoreCalculatorTest:93-107 |
| I5 | `data/gold/*` chỉ đọc; `gold_v1.jsonl` (144), `labels/nguoi_cham_1.jsonl` (100), `claude_blind.jsonl` (144) | data | explore.md:33-36 | Thấp | Mở tệp ở chế độ đọc; test kiểm `git diff --stat data/gold` rỗng; đầu ra tổng hợp ghi `syn-*` ở data/eval/synthetic, không vào data/gold |
| I6 | CI: `ci.yml` chỉ có job backend (Java 21) và frontend (Node 22), chạy trên push main và mọi pull_request; không có job Python/pytest, không quét `scripts/` | CI | ci.yml:3-8, :18, :47-48, :62 | Thấp | Không cần sửa CI (ngoài phạm vi). Ghi trong README scripts/eval cách chạy test cục bộ: `python -m unittest discover scripts/eval` (hoặc pytest nếu có); xác nhận pytest cài sẵn bằng `python -c "import pytest"` |
| I7 | Test Java không bị ảnh hưởng (không đổi backend) | test | AC-36 | Thấp | Chạy `git diff --stat -- backend docs/api scripts/gold` cuối task, kỳ vọng rỗng (lưu ý backend đã có thay đổi chưa commit từ trước, nên so với snapshot đầu task, không so với HEAD) |
| I8 | Working tree đang dirty: PromptBuilder, GeminiLlmClient, RubricConfig, ScoreResultWriter, 2 detector, `GroqKnowledgeErrorDetector` mới (untracked) | code | git status đầu phiên | **Cao** (nguồn port có thể đổi trong lúc làm) | Trước khi code: `git hash-object` / sha256 của PromptBuilder.java, GeminiLlmClient.java, GroqChat.java, RubricConfig.java ghi vào `scripts/eval/SOURCE_PIN.md`; `--check-sync` (AC-8/9) so lại các hash này |
| I9 | Data đầu ra chứa transcript gold (tổng hợp, không phải dữ liệu cá nhân) | data | requirements.md:99 | Thấp | review_list.csv và report được phép commit; cache thì không |

## Nguồn lệch Java-Python cần port và đối chiếu
| Thành phần | Java file:dòng | Cần port / ghi chú | Test Java làm ví dụ cố định cho AC-6 |
|---|---|---|---|
| SYSTEM_PROMPT, PROMPT_VERSION=prompt-v3, user prompt | PromptBuilder.java:19, :24-54, :57-75 (literal `\n` dòng 53; thẻ transcript -> " ") | Chép nguyên văn; hash SHA-256 chuẩn hóa xuống dòng | PromptBuilderTest.java (cần mở để lấy chuỗi mong đợi) |
| RUBRIC_VERSION=rubric-v1.0, trọng số | RubricConfig.java:18, :28-31 | Cũng nằm trong `%s` của system prompt; trọng số trùng metrics.WEIGHTS | RubricConfigTest.java |
| responseSchema Gemini | GeminiLlmClient.java:93-126 (gọi :50-68, parse :72) | criteria min=maxItems=số mã; points chỉ khi có ý; required offTopic, injectionSuspected, criteria, feedbackText[,points] | GeminiLlmClientTest.java, LlmPointsSchemaTest.java |
| Groq chat + toJsonSchema | GroqChat.java:29-52, :56-77; GroqLlmClient.java:47-51 | json_object, schema nhúng cuối system prompt, nullable -> ["string","null"], không reasoning_effort/max_tokens | GroqLlmAndCheckTest.java (untracked, mới) |
| ReferencePoints.parse | ReferencePoints.java:15-36 | regex tiền tố, tối đa 10 ý | ReferencePointsTest.java:13 (tiền tố), :20 (CRLF), :38 (tối đa 10) |
| LlmResultValidator | LlmResultValidator.java:41-160 (dòng 1-40 chưa đọc) | points đúng N, index 1..N; criteria đủ; điểm 1-5 | LlmResultValidatorTest.java |
| checkPoints hạ bậc, applyCorrectness, keepSupported, penalize, retry | LlmScorer.java:51-62, :68-76, :82-89, :92-104, :107-122; OneRetry | Hạ 1 bậc khi quote không supported; retry tối đa 2 lần | LlmScorerTest.java:199 (hạ bậc), :228 (keepSupported), :239 (penalize), :61/:69 (retry INVALID), :105-139 (quote > nửa) |
| QuoteValidator | QuoteValidator.java:53-66, :74-94, :100-106 | NFC + lower + `\p{L}\p{N}`; tách `\.{2,}|…`; >50% | QuoteValidatorTest.java:26-105 (dòng 39 dạng NFD/NFC, :80/:95/:100 nhiều mảnh) |
| CorrectnessCalculator | CorrectnessCalculator.java:30-50 | COVERED +1, PARTIAL +0.5, INCORRECT -0.5, -0.5/lỗi, 1+HALF_UP(4*cov) | CorrectnessCalculatorTest.java:44 (1/2 -> 3), :70-75 (full, 1 lỗi -> 5; 2 lỗi -> 4; 4 lỗi -> 3: ví dụ làm tròn), :65 (sàn 1), :56 |
| ScoreCalculator | ScoreCalculator.java:35-64 | w*(s-1)/4; offTopic -> min(total,30); HALF_UP 1 chữ số | ScoreCalculatorTest.java:33 (ví dụ OpenAPI 57,5 và 55,6), :77 (offTopic), :93 và :102 (HALF_UP .75 / dưới .5) |
| Detector kiểm lỗi Gemini | GeminiKnowledgeErrorDetector.java:36, :41-49, :116-126, :130-141, :143-154 | MAX_ERRORS=5, temp 0.1, thinking minimal | GeminiKnowledgeErrorDetectorTest.java |
| Detector Groq | GroqKnowledgeErrorDetector.java (64 dòng, chưa đọc) | Cần đọc đủ trước khi port (xem Q mở) | GroqLlmAndCheckTest.java |

Lưu ý port: round HALF_UP bằng `decimal.Decimal.quantize(ROUND_HALF_UP)` hoặc `floor(x+0.5)` cho giá trị không âm, không dùng `round()`; `\p{L}\p{N}` bằng `unicodedata.category(c)[0] in "LN"` hoặc module `regex`, vì `\w` của Python gồm cả `_`; đ/Đ: `str.lower()` Python và `toLowerCase(Locale.ROOT)` đều cho đ; dấu tổ hợp NFD phải NFC trước khi lower (test QuoteValidatorTest:39).

## Rủi ro lộ khóa/dữ liệu, quota, chi phí
| # | Rủi ro | Bằng chứng | Mức | Cần làm |
|---|---|---|---|---|
| S1 | Khóa lọt vào cache/log/thông báo lỗi (Gemini dùng header `x-goog-api-key`, Groq Bearer; URL không chứa khóa) | GeminiLlmClient.java:50-68; GroqChat.java:29-52 | Cao nếu code ẩu | Không bao giờ lưu request headers vào cache; cache chỉ lưu {provider, model, prompt hash, response body, usage}; hàm `redact()` thay giá trị khóa bằng `***` trong mọi chuỗi lỗi/exception trước khi in; test AC-3/AC-15 quét `data/eval/` + stdout/stderr bắt giữ tìm hai giá trị khóa giả đặt vào env |
| S2 | Phản hồi thô chứa transcript và có thể chứa phần LLM "lặp" prompt | cache AC-14 | TB | Cache ở `data/eval/cache/` được ignore (I1); báo cáo/CSV chỉ chứa trích đoạn tối thiểu cho 30 câu lệch |
| S3 | Traceback in ra có thể chứa biến môi trường (nếu dùng thư viện in cả request) | requests exceptions chứa URL | TB | Bắt exception, in loại + mã HTTP + redact, không in `repr(request)` |
| S4 | Vượt quota/429 giữa chừng, đốt lượt | explore.md:40 (hạn mức chưa xác minh) | Cao | Q2=A: `--max-calls` bắt buộc cho chạy đầy đủ (thoát lỗi nếu thiếu); đếm cả retry hạ tầng; ước lượng tối thiểu: 144 mẫu x 2 provider x (1 chấm + TECHNICAL thêm 1 kiểm lỗi) x tối đa 2 (retry INVALID) + chạy cấu tạo ~ 6x(1+5+≤5) = ≤66 mẫu x 2 provider x 2 bước; ghi con số tính được vào output pilot |
| S5 | Chi phí không biết | bảng giá chưa xác minh | TB | Chỉ báo token thật từ `usage` (Gemini `usageMetadata`, Groq `usage`); đơn giá do Giang điền vào config.json |
| S6 | Cache khóa hash(provider,model,prompt,schema) bị vô hiệu khi prompt working tree đổi (I8) -> phải gọi lại tốn quota | AC-14 | TB | Chốt SOURCE_PIN trước khi chạy đầy đủ; không chỉnh prompt giữa pilot và chạy thật |

## Việc phải kiểm trước khi code
| # | Việc | Lệnh/hành động cụ thể | Kết quả hiện tại |
|---|---|---|---|
| P1 | Phiên bản Python và thư viện | `python --version`; `python -c "import requests,numpy,scipy"`; `python -c "import pytest"` | Python 3.14.6 (đã chạy); requests/numpy/scipy OK theo explore.md:39; pytest chưa kiểm |
| P2 | Model Gemini/Groq | Giá trị mặc định trong application.yml: Gemini llm-model `gemini-3.8-flash` (:44), check `gemini-3-flash-preview` (:61), Groq llm/check `openai/gpt-oss-120b` (:49-50), STT `gemini-3.5-transcribe`. `.env` có thể ghi đè (GEMINI_LLM_MODEL, GROQ_LLM_MODEL...): bộ đo đọc `.env` và in tên model (không in khóa). Chưa xác minh các model này còn tồn tại; pilot (5 mẫu) là bước xác minh đầu tiên, gặp 404 model thì dừng, không đổi model | Chưa xác minh |
| P3 | Khóa có mặt | Chỉ kiểm có/không (`bool(os.environ.get(...))`), AC-4 | `.env` có cả hai khóa (explore.md:28) |
| P4 | Đọc nốt phần chưa đọc trước khi port | LlmResultValidator.java:1-40; GroqKnowledgeErrorDetector.java (64 dòng); PromptBuilderTest, LlmScorerTest (ví dụ) | Chưa |
| P5 | Rubric v1.0 vs docs v1.1 | Chỉ ghi nhận: code = rubric-v1.0 (RubricConfig.java:18), HUONG_DAN_CHAM.md nhắc v1.1. Không điều tra thêm; báo cáo ghi version của code | Ghi nhận (Q1=A) |
| P6 | Mã hóa console Windows | Đặt `sys.stdout.reconfigure(encoding="utf-8")`, `open(..., encoding="utf-8")`, CSV `utf-8-sig` (AC-35) | Cần làm |

## Luồng nghiệp vụ liên quan
- Luồng chấm: transcript -> LlmScorer (PromptBuilder -> LlmClient -> validator -> checkPoints -> QuoteValidator -> CorrectnessCalculator -> ScoreCalculator). Bộ đo mô phỏng ngoài backend, không gọi lại backend.
- Luồng chuẩn vàng: build_gold.py -> gold_v1.jsonl -> import_ratings.py -> labels -> metrics.py. Bộ đo chỉ đọc đầu ra.

## Tương thích ngược & dữ liệu cũ
- Không có migration, không đổi API. `data/gold/*` bất biến. `data/eval/` là thư mục mới; không xung đột `data/raw`, `data/interim`.
- Cache cũ mất hiệu lực khi prompt/model/schema đổi (có chủ đích, hash trong khóa).
- Lệch ngầm đã biết: Python không phát hiện sửa nội dung prompt nếu hash khối SYSTEM_PROMPT trích bằng regex không khớp định dạng text block Java (`"""`, indent stripping); `--check-sync` cần mô phỏng quy tắc bỏ thụt lề của Java text block.

## Vùng thiếu test (cần bổ sung)
- Không có test Python nào cho hội đồng LLM; cần theo AC-37: fake HTTP cho AC-2/10/11/14, bootstrap suy biến, precision/recall ví dụ tay.
- Chưa có test nào xác nhận bản Python khớp Java trên đầu vào thật; bù bằng ví dụ cố định ở bảng trên (copy giá trị mong đợi từ test Java, ghi `Java test: file:dòng`).
- Chưa có kiểm chứng Groq `json_object` + `gpt-oss-120b` tuân thủ schema (đo qua AC-24).
- `--check-sync` trích khối text block: cần test với bản sao tệp Java trong thư mục tạm (không đọc tệp thật trong test để test không đổi theo working tree).

## Nguyên nhân gốc (Bug)
Không áp dụng.

## Câu hỏi mở
### Q4
- **ID**: Q4
- **Vị trí**: I1, .gitignore đang `M`
- **Bối cảnh**: .gitignore có thay đổi chưa commit từ trước task; task cần thêm `data/eval/cache/`. Thêm vào cùng tệp sẽ lẫn vào thay đổi chưa commit của Giang.
- **Phương án**: A) thêm 1 dòng `data/eval/cache/` vào .gitignore hiện tại, Giang tự tách commit · đơn giản; B) tạo `data/eval/.gitignore` riêng nội dung `cache/` · không chạm .gitignore gốc, đảo ngược dễ
- **Đề xuất**: B — **Lý do**: AC-36 muốn diff tối thiểu và tránh trộn với thay đổi dở dang; `.gitignore` lồng nhau có hiệu lực ngay.
- **Nếu chọn sai**: A: diff .gitignore lẫn thay đổi cũ (chỉ rối commit). B: AC-15 nói "nằm trong `.gitignore`" cần hiểu gồm tệp lồng nhau.
- **Mức chặn**: không
- **Thuật ngữ**: `.gitignore` lồng nhau = tệp .gitignore đặt trong thư mục con, chỉ áp dụng cho thư mục đó.

### Q5 (tự trả lời được, ghi để theo dõi)
- Hạn mức/giá, model còn tồn tại, hành vi gpt-oss-120b với json_object: chỉ pilot xác minh được; không chặn thiết kế.

## Chưa xác minh
- Thân `metrics.content_score` (làm tròn); cách test_metrics.py import metrics; `pytest` có sẵn không.
- Giá trị thật trong `.env` (cố ý không đọc khóa); model thật được dùng.
- PromptBuilderTest/LlmScorerTest chưa mở, nên chuỗi mong đợi cụ thể cần lấy khi implement.
- Có các lớp ghi tệp khác (ScoreResultWriter đang `M`) liên quan đường chấm hay không: không thuộc phạm vi port, chưa đọc.

## Tri thức cần cập nhật
- docs: HUONG_DAN_CHAM.md nhắc rubric-v1.1, code là rubric-v1.0 (chưa xác minh bên đúng).
