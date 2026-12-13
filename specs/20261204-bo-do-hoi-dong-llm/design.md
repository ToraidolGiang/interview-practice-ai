# Thiết kế: Bộ đo độ chính xác offline bằng hội đồng LLM (Gemini + Groq)

## Tóm tắt giải pháp
Gói Python `scripts/eval/` (package `evalkit` + `cli.py`) port lại đường chấm của backend (prompt-v3/rubric-v1.0 working tree) thành các hàm thuần, gọi Gemini/Groq qua adapter theo kiểu port/adapter như backend, ghi mọi phản hồi thô vào cache JSONL (khóa có hash prompt), rồi phân tích offline: so hai provider, so với người/claude_blind, bootstrap CI theo cụm `question_id`, bộ cấu tạo (bỏ ý/hoán đổi) cho precision/recall, danh sách 30 câu lệch và `report.md` có khối Giới hạn. Không đụng `backend/`, `docs/api/`, `scripts/gold/`, `.gitignore` gốc. Test bằng `unittest` với provider giả, không mạng, không khóa. Bốn rủi ro Cao của impact.md có biện pháp ở mục "Biện pháp cho rủi ro Cao".

## Phương án đã cân nhắc
### Quyết định 1: dùng lại `scripts/gold/metrics.py`
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. `sys.path.insert` rồi `import metrics` (adapter mỏng `evalkit/stats/gold_bridge.py`) | Một nguồn QWK/MAE/spearman/WEIGHTS; metrics.py có guard `__main__` (metrics.py:199) nên import an toàn; `test_metrics.py:5-6` đã import phẳng cùng kiểu | Phụ thuộc tên module phẳng `metrics` (dễ va chạm tên); đổi chữ ký ở gold sẽ vỡ | **Chọn** |
| B. Sao chép QWK/MAE vào evalkit | Độc lập | Hai bản logic QWK, lệch ngầm; vi phạm "tái dùng" | Loại |
**Lý do:** điều kiện tái dùng của yêu cầu + test import hiện hữu. Giảm rủi ro va chạm: bridge chèn đường dẫn rồi kiểm `metrics.__file__` nằm dưới `scripts/gold`, và kiểm các hàm tồn tại (fail to khi lệch). `content_score` (metrics.py:82-86) KHÔNG làm tròn (trả float, có cap off_topic) nên dùng trực tiếp cho thang 0-100 phân tích; bản HALF_UP 1 chữ số của Java (`ScoreCalculator`) port riêng ở `port/score.py` cho điểm từng mẫu.

### Quyết định 2: khung test
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. `unittest` thư viện chuẩn | Khớp convention `scripts/gold/test_metrics.py:3`; không phụ thuộc; chạy `python -m unittest discover -s scripts/eval/tests` | Ít tiện ích (fixture, parametrize) | **Chọn** (dùng `subTest`) |
| B. pytest (đã có 9.1.1 trên máy này) | Gọn | Không chắc có ở máy khác/CI; lệch convention thư mục | Loại (vẫn chạy được: pytest chạy được test unittest) |

### Quyết định 3: kiểu chạy/cache
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. Cache JSONL theo lượt gọi, runner chỉ gọi khi miss; phân tích đọc cache | Tái lập, AC-2 resume tự nhiên, tách gọi/phân tích | Nhiều file nhỏ nếu một file; cần ghi append an toàn | **Chọn** (một file/provider `cache/<provider>.jsonl`, ghi append + flush mỗi dòng, nạp vào dict khi khởi động) |
| B. SQLite | Truy vấn | Thêm phức tạp, khó đọc bằng mắt | Loại |

## Biện pháp cho rủi ro Cao (impact.md)
- **R-I1 (ignore cache)**: `evalkit/safety.py: ensure_cache_ignored(out_dir)` tạo `data/eval/.gitignore` (nội dung `cache/` và `state.json`) TRƯỚC khi mở bất kỳ kết nối nào; runner gọi hàm này đầu tiên, và thoát lỗi nếu ghi không được. Không sửa `.gitignore` gốc (Q4=B). Nếu `git` có sẵn, `check-sync`/pilot chạy `git check-ignore` trên `cache/x.jsonl` và cảnh báo nếu không bị ignore (AC-15 hiểu gồm `.gitignore` lồng nhau). Test: ensure tạo đúng tệp, idempotent; nếu git có thì check-ignore khẳng định.
- **R-I8 (nguồn port đổi)**: `scripts/eval/SOURCE_PIN.md` ghi sha256 của PromptBuilder.java, GeminiLlmClient.java, GroqChat.java, GroqLlmClient.java, RubricConfig.java, LlmScorer.java, 2 detector, kèm ngày. `--check-sync` đọc nguồn Java: regex `PROMPT_VERSION`/`RUBRIC_VERSION`, trích khối SYSTEM_PROMPT (mô phỏng bỏ thụt lề text block), so hash với prompt Python; so hash file với SOURCE_PIN và cảnh báo (lệch file chưa chắc lệch logic, nên mức cảnh báo; lệch version/hash prompt -> mã thoát 3). Chạy `run` luôn gọi check-sync dạng không-thoát và đặt cảnh báo đầu báo cáo. Test dùng bản sao Java trong thư mục tạm.
- **R-S4 (quota)**: `run` không có `--max-calls` -> thoát mã 2 trước khi gọi. `CallBudget` đếm mọi HTTP request thật (retry hạ tầng và retry INVALID) trước khi gửi; chạm trần -> `BudgetExhausted`, runner dừng, ghi `state.json` {done, remaining, status:"chưa hoàn tất"}, rồi in. Pilot in ước lượng trần tính được theo công thức impact S4.
- **R-S1 (khóa)**: `evalkit/secrets.py`: `load_env()` đọc `.env` bằng parser riêng (không `os.environ` ghi đè), `redact(text, secrets)` thay mọi giá trị khóa (và dạng URL-encode) bằng `***`; mọi thông báo lỗi/exception đi qua `redact`; cache chỉ lưu {provider, model, kind, prompt_hash, key, response_body, usage, attempts, versions} và không bao giờ lưu header/URL; không dùng `repr(response.request)`. Test: đặt 2 khóa giả vào env, chạy pipeline giả có lỗi, quét toàn bộ `out_dir` + stdout/stderr bắt được bằng chuỗi khóa; test quét có tính cả thư mục tạm của test.

## Cấu trúc mô-đun (`scripts/eval/`)
```
scripts/eval/
  cli.py                  # argparse: pilot | run | check-sync | report | synth
  config.json             # retry/backoff/timeout/concurrency/đơn giá (trống)/cụm cấm/seed/số bootstrap
  swaps.json              # hoán đổi viết tay (ghi chú: schema ở dưới)
  SOURCE_PIN.md           # hash nguồn Java đã port (R-I8)
  README.md               # cách chạy, cách test, giới hạn
  evalkit/
    config.py             # nạp config.json -> dataclass; mặc định G5
    safety.py             # ensure_cache_ignored, UTF-8 console, đường dẫn
    secrets.py            # load_env, redact, require_keys (AC-4)
    port/                 # THUẦN, mỗi hàm có comment "Java: file:dòng"
      versions.py         # PROMPT_VERSION, RUBRIC_VERSION, WEIGHTS (rubric)
      prompt.py           # SYSTEM_PROMPT (nguyên văn, kể cả literal \n dòng 53), build(), strip transcript tag
      schema.py           # gemini_response_schema(), to_json_schema() (Groq), groq_system()
      reference_points.py # parse (<=10 ý)
      validator.py        # LlmResultValidator -> InvalidResult
      quote.py            # QuoteValidator (NFC, lower, category L/N, tách ..|…, >50%)
      correctness.py      # CorrectnessCalculator (Decimal HALF_UP)
      score.py            # ScoreCalculator (offTopic cap 30, HALF_UP 1 chữ số)
      scorer.py           # checkPoints hạ bậc, applyCorrectness, keepSupported, penalize, quote->2
      knowledge.py        # prompt/schema/parse của detector (Gemini + Groq), MAX_ERRORS=5
    providers/
      base.py             # Protocol LlmPort.complete(call: CallSpec) -> RawResponse ; CallSpec/RawResponse
      http.py             # post_with_backoff (retry 429/503/timeout, Retry-After, redact), đếm vào CallBudget
      gemini.py           # adapter Gemini (temperature 0.2, responseSchema; detector temp 0.1 thinking minimal)
      groq.py             # adapter Groq (json_object, schema nhúng, không reasoning_effort/max_tokens)
      fake.py             # provider giả cho test (kịch bản)
    cache.py              # ResponseCache (JSONL), cache_key(), refresh
    budget.py             # CallBudget, BudgetExhausted, state.json
    pipeline.py           # grade_sample(sample, provider, ...) = chấm + (TECHNICAL) kiểm lỗi, retry INVALID 1 lần
    runner.py             # chạy tập mẫu, concurrency, resume, thống kê INVALID/ERROR, --repeat
    pilot.py              # chọn mẫu (D2, seed), ước lượng token/chi phí, ngoại suy 144
    sync_check.py         # --check-sync
    stats/
      gold_bridge.py      # sys.path + import metrics; qwk/mae/spearman/content_score
      bootstrap.py        # CI percentile theo cụm question_id, đếm lần bỏ
      agreement.py        # bảng so sánh (tiêu chí x loại câu, 1-5 và 0-100), council, off_topic
      prf.py              # precision/recall
    synth/
      assemble.py         # ghép transcript từ ý gốc + override
      variants.py         # full / drop_i / swap_i từ swaps.json -> synthetic/*.jsonl
      evaluate.py         # nhãn kỳ vọng vs kết quả -> prf + báo động giả
    output/
      csvio.py            # CSV utf-8-sig
      review_list.py      # top-N lệch, bảng theo question_id và theo ý
      report.py           # report.md, khối Giới hạn, quét cụm cấm
  tests/                  # unittest; fixtures/ có bản sao Java mini cho sync
```
Ranh giới: `port/` thuần, không I/O, không import `providers`. `providers/` chỉ biết `CallSpec`->`RawResponse`. `pipeline` ghép port + provider + cache. `stats`/`output` chỉ đọc kết quả đã cache. Tương đương backend: `LlmClient` interface <-> `LlmPort`.

## Hợp đồng nội bộ
- `CallSpec{provider, model, kind: "grade"|"check", system, user, schema, temperature, attempt, repeat}`; `RawResponse{body_text, usage{in,out}, http_calls}`.
- **Khóa cache** = sha256 của JSON chuẩn hóa (sorted) của `(provider, model, kind, system, user, schema, temperature, prompt_version, rubric_version, attempt, repeat)`. Hash prompt = sha256(system) lưu riêng (AC-7). `attempt` (1|2) để lần INVALID thứ hai không đè lần đầu; `repeat` cho `--repeat K`.
- **Dòng cache** (`cache/<provider>.jsonl`, UTF-8): `{key, sample_id, provider, model, kind, prompt_version, rubric_version, system_sha256, attempt, repeat, http_calls, usage, response_body, ts}`. Kết quả HTTP lỗi hạ tầng sau hết retry KHÔNG vào cache (chạy lại sẽ thử lại), chỉ ghi vào `state.json`/kết quả `ERROR_<mã>`.
- Kết quả mẫu (`results/<provider>.jsonl`, dựng lại được từ cache nên đây là artifact phân tích): `{id, status: OK|INVALID|ERROR_<mã>, criteria, offTopic, injectionSuspected, points, errors, quoteInvalid, downgradedToTwo, correctness, total, attempts}`.
- `swaps.json`: `[{"question_id","point_index","original","replacement","note"}]`; chỉ thay chuỗi đúng; không thấy `original` trong transcript ghép -> bỏ qua và báo.
- `synthetic/*.jsonl`: `{id:"syn-<qid>-<kind>[-<i>]", question_id, question_type:"TECHNICAL", question, reference_answer, transcript, expected:{missing:[i], swapped:[i], full:bool}, source:{question_id, point_index, kind}}`.
- Mã thoát: 0 ok, 2 tham số/khóa/thiếu `--max-calls`, 3 bản port lệch, 4 chưa hoàn tất (hết ngân sách).

## Thay đổi chi tiết, khớp AC
- **Cấu hình (G5, G6)**: `config.json` giữ retry 3, backoff [2,4,8]s, timeout 60, concurrency 2, `prices` rỗng, `forbidden_phrases`, `bootstrap{n:2000,seed:20261204}`, `pilot{n:5}`. Ai sửa: Giang sửa tay file này (chưa có UI; ngoài phạm vi, G10).
- **Pilot (AC-1, D2)**: 4 TECHNICAL khác `question_id` + 1 khác loại, chọn bằng `random.Random(seed)`; in số lượt, token thật theo provider, ngoại suy x(144/5) có hiệu chỉnh theo tỷ lệ TECHNICAL, chi phí chỉ khi có giá ("chưa xác minh bảng giá"). Phát hiện 404 model thì dừng, không đổi model.
- **Hội đồng (G4)**: trung bình hai provider từng tiêu chí, HALF_UP (Decimal) trước khi tính content_score; mẫu INVALID/ERROR bị loại khỏi cặp (D8) và đếm.
- **Báo cáo (AC-33..35)**: khối "Giới hạn" là hằng văn bản trong `output/report.py` (không tắt được); mọi bảng in n và CI; `forbidden_phrases` quét sau khi dựng, lỗi nếu gặp. CSV `utf-8-sig`; báo cáo UTF-8; dòng thời gian tách riêng một dòng để so byte (AC-16).
- **Danh sách lệch (AC-30..32, G9)**: lệch = tổng |chênh| qua tiêu chí; sắp giảm dần, hòa -> TECHNICAL trước (G9) rồi theo id; `--top-n` mặc định 30; cột trống "nhận xét người IT"; nhãn "không có reference_answer"; bảng theo `question_id` và theo ý (tỷ lệ bất đồng verdict).
- **Bộ cấu tạo (AC-25..29, D5-D7)**: `assemble` ghép mỗi ý thành câu nói đơn giản (mẫu câu cố định), `override.json` (`{question_id: {point_index: text}}`, tùy chọn) thay thế; `variants` sinh full / drop_i / swap_i (swap chỉ khi có mục trong swaps.json, thiếu -> danh sách "ý không kiểm được hoán đổi"). Đánh giá: P/R "MISSING đúng ý bỏ" mức ý; P/R "bắt hoán đổi" = errors có quote trùng đoạn thay HOẶC verdict ý đó != COVERED, báo hai tiêu chí riêng; báo động giả trên bản full. CI theo `question_id`. Báo cáo ghi AC-29 và rủi ro recall ảo.

## Pacing theo hạn mức (WP T15, bổ sung sau pilot thật; Giang đã duyệt thêm)
**Vì sao:** pilot cho thấy Groq giới hạn 8000 token/phút (header), một lượt chấm ~3500 token (vào ~1500, ra ~2000), kiểm lỗi ~1000; gemini-3.5-flash 16-22s/lượt tối giản nên timeout 60s + concurrency 2 gây TIMEOUT/429; trần `--max-calls` gợi ý bị phình do retry 429. Hạn mức NGÀY (TPD/RPD) của Groq và mọi hạn mức Gemini: **CHƯA XÁC MINH**, chỉ là giá trị cấu hình, không khẳng định.
- **Cấu hình** `config.json: limits.<provider>.{tokens_per_minute, requests_per_minute, concurrency, timeout_seconds}` + `limits_common: {chars_per_token, est_output_tokens{grade,check}, retry_after_cap_seconds, daily_retry_after_seconds, daily_patterns[]}`. Mặc định nằm trong `config.py` (thiếu khóa thì dùng mặc định): groq `tpm=8000` (thấy ở header), gemini `timeout=120`, `concurrency=1` mỗi provider, rpm/tpm không biết = `null` = không giãn theo đại lượng đó; `chars_per_token=3` (tiếng Việt, thô), `est_output_tokens` grade 2000 / check 1000, `daily_patterns=["per day","TPD","RPD","daily","requests per day","tokens per day"]` (so khớp không phân biệt hoa thường trên thân 429 đã redact). Khóa cũ `retry/backoff_seconds/timeout_seconds/concurrency` toàn cục vẫn hợp lệ; `limits.<provider>.*` ghi đè nếu có.
- **Pacer** (`evalkit/pacing.py`, `Pacer(limits, clock=time.monotonic, sleep=time.sleep)`): cửa sổ trượt 60s theo token và theo request. `reserve(est)` chờ tới khi `token_trong_cửa_sổ + est <= tpm` và `request+1 <= rpm`; lượt có est > tpm thì cho đi một mình khi cửa sổ rỗng (không kẹt mãi). Ước lượng TRƯỚC: `ceil((len(system)+len(user))/chars_per_token) + est_output[kind]`. `settle(reservation, usage)` SAU: thay est bằng `in+out` thật (usage thiếu thì giữ est). `on_rate_limited(retry_after, body)`: khớp `daily_patterns` hoặc `Retry-After > daily_retry_after_seconds` (mặc định 600) thì đặt cờ `daily_exhausted` và ném `DailyQuotaExceeded(provider)` (không retry); ngược lại đặt `pause_until = now + retry_after` cho provider đó, mọi luồng cùng provider chờ qua pause. **Trần Retry-After**: `http.py` hiện `MAX_RETRY_AFTER=60`; nâng thành cấu hình `retry_after_cap_seconds` mặc định 65 (đủ một cửa sổ phút); giá trị lớn hơn ngưỡng ngày coi là hạn mức ngày.
- **Điểm gắn**: `PacedPort` bọc `LlmPort` (ngoài `UsageRecorder` của pilot): `complete()` = `reserve` -> gọi -> `settle`; đặt thread-local `pacing.current()` để `post_with_backoff` (http.py) gọi `pacer.before_attempt()` (chờ pause/slot, cả lượt retry) NGAY TRƯỚC `budget.acquire()` và `pacer.on_rate_limited(...)` khi 429. Nhờ vậy thời gian chờ pacing nằm ngoài `timeout` (chỉ áp lên `transport()`), và mọi lượt retry hạ tầng vẫn qua `budget.acquire` nên vẫn đếm vào `--max-calls`. Phương án thay thế (tiêm pacer qua tham số adapter gemini/groq) sạch hơn nhưng phải sửa thêm 2 adapter; chọn thread-local vì mỗi luồng chỉ có một lượt gọi tại một thời điểm.
- **Runner**: mỗi provider một hàng việc riêng, chạy tuần tự theo `concurrency` của provider (mặc định 1); HAI provider chạy song song (mỗi provider một `ThreadPoolExecutor`). `DailyQuotaExceeded` làm provider đó ngừng nhận việc mới (provider kia tiếp tục), `state.json = {complete:false, reason:"daily_quota:<provider>"}` (nối bằng "," nếu nhiều lý do, kể cả `budget_exhausted`), mã thoát 4; chạy lại sau nhờ cache. Chữ ký `runner.run(..., limits=None, pacers=None)` giữ tương thích (không truyền = hành vi cũ, concurrency toàn cục). `cli.py`/`pilot.py` dựng `pacers` từ `cfg.limits`.
- **Pilot/CLI**: in "thời gian ước tính tối thiểu cho N mẫu" = `max` theo provider của `(token ngoại suy / tokens_per_minute, lượt ngoại suy / requests_per_minute, tổng độ trễ quan sát / concurrency)`, chỉ tính đại lượng có giới hạn hoặc số đo; không có giới hạn nào thì in "không xác định (chưa có hạn mức)". Sửa trần `--max-calls` gợi ý: `UsageRecorder` tách `http_base` (một lượt cho mỗi `complete()`) khỏi `http_retry` (lượt thừa do 429/503/timeout); `extrapolate` chỉ ngoại suy `http_base`; trần = `ceil(base*1.3) + 10 + ceil(base*retry_allowance)` với `pilot.retry_allowance` mặc định 0.1 (cố định, KHÔNG theo tỷ lệ retry quan sát); in riêng dòng "retry quan sát: X lượt (không đưa vào ngoại suy)".
- **An toàn**: state/log/cache không chứa khóa/header (thân 429 qua `redact` trước khi so khớp/ghi); test quét.

## Dữ liệu & migration
Không có migration. `data/gold` chỉ đọc. Đầu ra: `data/eval/{report.md, metrics_*.csv, review_list.csv, synthetic/, results/, cache/, state.json, .gitignore}`; chỉ `cache/` và `state.json` ignore.

## Bảo mật · Hiệu năng · Đồng thời
- Khóa: xem R-S1; `.env` không ghi đè môi trường; khóa chỉ qua header (`x-goog-api-key`, Bearer), không bao giờ vào URL/log.
- Hiệu năng: concurrency mặc định 2 (ThreadPoolExecutor), ghi cache qua lock; không có mục tiêu thời gian. Bootstrap 2000 lần x nhiều bảng: dùng numpy theo chỉ số cụm, ước vài giây.
- Đồng thời: `CallBudget` có lock, kiểm trước mỗi request; ghi append tuần tự dưới lock để khỏi hỏng dòng; đọc cache bỏ qua dòng cuối cụt (crash giữa chừng).
- Path traversal: `--out-dir` chuẩn hóa, không ghi ngoài thư mục đó.

## Tương thích ngược, rollout & rollback
Công cụ nội bộ mới, không ảnh hưởng ai. Rollback = xóa `scripts/eval/` và `data/eval/`. Không cờ tính năng.

## Chiến lược test (AC → test)
Chạy: `python -m unittest discover -s scripts/eval/tests -t scripts/eval`. Mọi test không mạng/không khóa (AC-37).
| AC | Loại | Vị trí | Ghi chú |
|---|---|---|---|
| AC-1 | unit | tests/test_pilot.py | provider giả trả usage; ngoại suy; không giá -> chỉ token |
| AC-2 | unit | tests/test_runner_budget.py | trần N tính cả retry; state "chưa hoàn tất"; chạy lại không gọi lại |
| AC-3 | unit + quét | tests/test_secrets.py, test_output_scan.py | redact; quét out_dir/log không có khóa giả |
| AC-4 | unit | tests/test_cli.py | thiếu 1 khóa -> mã 2, 0 request |
| AC-5 | unit | tests/test_port_prompt_schema.py, test_port_*.py | literal `\n`, thẻ transcript, schema Gemini/Groq; thân hàm có comment `Java:` (kiểm bằng regex quét mã) |
| AC-6 | unit | tests/test_port_calculators.py, test_port_quote.py | ví dụ cố định: CorrectnessCalculatorTest:44,65,70-75; ScoreCalculatorTest:33,77,93,102; QuoteValidatorTest:26-105 (NFD, đ/Đ, `..`/`…`, >50%, rỗng); ghi `Java test: file:dòng` |
| AC-7 | unit | tests/test_pipeline.py | dòng cache và kết quả có version + system_sha256 |
| AC-8, AC-9 | unit | tests/test_sync_check.py | bản sao Java tạm: đổi version/nội dung prompt -> mã 3 |
| AC-10 | unit | tests/test_pipeline.py | sai schema -> thử 1 lần -> INVALID, đếm |
| AC-11 | unit | tests/test_http_backoff.py | 429+Retry-After, 503, timeout; hết lượt -> ERROR_<mã>; đếm vào budget; sleep được tiêm giả |
| AC-12 | unit | tests/test_pipeline.py, test_port_knowledge.py | chỉ TECHNICAL; keepSupported; ≤5; phần tử thiếu trường |
| AC-13 | unit | tests/test_providers.py | body request dựng bởi adapter (fake session): temperature, responseSchema, json_object, không reasoning_effort/max_tokens; tên model vào kết quả |
| AC-14 | unit | tests/test_cache.py | khóa gồm provider/model/prompt/schema; không gọi khi có cache; `--refresh` |
| AC-15 | unit | tests/test_safety.py, test_output_scan.py | `.gitignore` lồng nhau; git check-ignore nếu có git; quét cache không có khóa |
| AC-16 | unit | tests/test_report_deterministic.py | chạy phân tích hai lần, so byte trừ dòng thời gian |
| AC-17 | unit | tests/test_runner_budget.py, test_report.py | `--repeat 2` khóa khác nhau; báo cáo nêu "một lần chạy" |
| AC-18..20 | unit | tests/test_agreement.py | bộ dữ liệu nhỏ biết trước, các lát tiêu chí x loại x thang |
| AC-21 | unit | tests/test_bootstrap.py | tất cả khớp -> CI suy biến; cùng seed lặp lại; lần bỏ khi QWK None; theo cụm |
| AC-22 | unit | tests/test_agreement.py | n<30 -> cờ, không từ "tốt/kém" |
| AC-23, AC-24 | unit | tests/test_agreement.py | off_topic, injectionSuspected, tỷ lệ INVALID/ERROR/quoteInvalid/hạ về 2 |
| AC-25..27 | unit | tests/test_synth.py | full/drop/swap; id `syn-`; không ghi vào data/gold; override |
| AC-26 | unit | tests/test_synth.py | ý thiếu mục hoán đổi -> bỏ qua + báo; tất định |
| AC-28 | unit | tests/test_prf.py, test_synth_eval.py | ví dụ tay precision/recall; báo động giả |
| AC-29, AC-33..35 | unit | tests/test_report.py | khối Giới hạn đủ mục; cụm cấm; mọi số có n và CI; BOM CSV; UTF-8 |
| AC-30..32 | unit | tests/test_review_list.py | thứ tự, hòa, đủ cột, nhãn không có reference_answer, theo ý |
| AC-36 | script | WP cuối | `git diff --stat` so với snapshot đầu task cho backend, docs/api, scripts/gold, .gitignore |

### Bảng truy vết AC -> WP/test (từng AC)
| AC | WP | File test |
|---|---|---|
| AC-1 | T9 | tests/test_pilot.py |
| AC-2 | T4 (đếm), T5, T9 (thiếu --max-calls -> mã 2), T15 (retry vẫn đếm budget khi có pacing; mã 4 + daily_quota) | tests/test_runner_budget.py, test_http_backoff.py, test_cli.py |
| AC-3 | T1, T4, T13, T15 (không khóa/header trong state/log) | tests/test_secrets.py, test_output_scan.py |
| AC-4 | T1, T9 | tests/test_secrets.py, test_cli.py |
| AC-5 | T2, T3 | tests/test_port_calculators.py, test_port_quote.py, test_port_prompt_schema.py, test_port_scorer.py |
| AC-6 | T2 | tests/test_port_calculators.py, test_port_quote.py |
| AC-7 | T3, T5 | tests/test_port_prompt_schema.py, test_pipeline.py |
| AC-8 | T8, T9 | tests/test_sync_check.py, test_cli.py |
| AC-9 | T8 | tests/test_sync_check.py |
| AC-10 | T5 | tests/test_pipeline.py |
| AC-11 | T4 | tests/test_http_backoff.py |
| AC-12 | T3, T5 | tests/test_port_knowledge.py, test_pipeline.py |
| AC-13 | T3, T4 | tests/test_port_prompt_schema.py, test_providers.py |
| AC-14 | T5 | tests/test_cache.py |
| AC-15 | T1, T13 | tests/test_safety.py, test_output_scan.py |
| AC-16 | T13 | tests/test_report_deterministic.py |
| AC-17 | T5, T9, T13 | tests/test_runner_budget.py, test_report.py |
| AC-18 | T10 | tests/test_agreement.py |
| AC-19 | T10 (bổ sung DoD: test riêng) | tests/test_agreement.py |
| AC-20 | T10 (bổ sung DoD: test riêng) | tests/test_agreement.py |
| AC-21 | T6, T10 | tests/test_bootstrap.py, test_agreement.py |
| AC-22 | T6, T10 | tests/test_agreement.py |
| AC-23 | T10 | tests/test_agreement.py |
| AC-24 | T5 (đếm thô), T10 | tests/test_runner_budget.py, test_agreement.py |
| AC-25 | T7 | tests/test_synth.py |
| AC-26 | T7 | tests/test_synth.py |
| AC-27 | T7 (bổ sung DoD: không ghi vào data/gold) | tests/test_synth.py |
| AC-28 | T6, T12 | tests/test_prf.py, test_synth_eval.py |
| AC-29 | T12, T13 | tests/test_synth_eval.py, test_report.py |
| AC-30 | T11 | tests/test_review_list.py |
| AC-31 | T11 (bổ sung DoD: nhãn không có reference_answer) | tests/test_review_list.py |
| AC-32 | T11 (bổ sung DoD: bảng theo ý) | tests/test_review_list.py |
| AC-33 | T13 | tests/test_report.py |
| AC-34 | T13 (bổ sung DoD: quét cụm cấm) | tests/test_output_scan.py, test_report.py |
| AC-35 | T1 (console), T11 (CSV BOM), T13 (báo cáo UTF-8) | tests/test_review_list.py, test_report.py |
| AC-36 | T1, T14 | script `git diff --stat` ở T14 |
| AC-37 | T6, T14 | tests/test_bootstrap.py, test_prf.py; chạy cả suite offline ở T14 |
Mọi AC đã có WP; AC-19, 20, 27, 31, 32, 34 được ghi rõ vào DoD của WP tương ứng (AC-35 đã nằm sẵn trong T1/T11/T13).

> T15 (pacing, R-S4/pilot) phủ thêm AC-2 và AC-3 như hai dòng trên; phần giãn theo token/phút, hai provider song song, thời gian ước tính là **bổ sung ngoài AC, do R-S4/pilot** (không gán số AC mới). Test: tests/test_pacing.py, tests/test_runner_pacing.py.

## Rủi ro còn lại
- Prompt Java đổi nội dung mà không đổi version và định dạng text block lạ: check-sync có thể bỏ sót (giới hạn ghi báo cáo).
- Groq `json_object` + gpt-oss-120b có thể INVALID nhiều -> n hợp lệ nhỏ; chỉ pilot mới biết. Model chưa xác minh tồn tại.
- Transcript máy ghép -> recall thổi phồng; n≤30 ý -> CI rộng.
- Hạn mức/giá chưa xác minh; pilot 5 mẫu ngoại suy thô.

## Câu hỏi mở
Không có BLOCKING.

## Giả định cần xác nhận
| Giá trị | Chỗ trong code | Ai xác nhận / sửa ở đâu |
|---|---|---|
| Retry 3, backoff 2/4/8s, timeout 60s, concurrency 2 (G5) | `config.json` | Giang, sửa file |
| Bootstrap 2000, seed 20261204, CI 95% percentile (G3) | `config.json`, cờ CLI | Giang |
| Hội đồng = trung bình 2 bên HALF_UP (G4) | `stats/agreement.py`, cờ | Giang |
| Pilot 5 mẫu: 4 TECHNICAL + 1 khác (D2) | `config.json: pilot` | Giang |
| Lệch = tổng |chênh|, hòa ưu TECHNICAL (G9) | `output/review_list.py` | Giang / người IT |
| Mẫu câu ghép transcript tổng hợp (D5) | `synth/assemble.py` | Giang; file override |
| Danh sách cụm cấm | `config.json: forbidden_phrases` | Giang |
| Ngưỡng "mẫu nhỏ" n<30 (AC-22) | `config.json` | Giang |
| Đơn giá token rỗng (G6) | `config.json: prices` | Giang điền, chưa có UI |
| `limits.groq.tokens_per_minute=8000` (T15) | `config.json: limits`, mặc định `config.py` | Giang; thấy ở header Groq; hạn mức NGÀY (TPD/RPD) CHƯA XÁC MINH |
| Gemini rpm/tpm/ngày = null (chưa xác minh); `limits.gemini.timeout_seconds=120`, `concurrency=1` | `config.json: limits` | Giang điền khi tra bảng hạn mức Gemini; chưa có UI sửa |
| `chars_per_token=3`, `est_output_tokens` grade 2000 / check 1000 (T15) | `config.json: limits_common` | Giang; pacer tự hiệu chỉnh bằng usage thật sau mỗi lượt |
| `daily_patterns`, `daily_retry_after_seconds=600`, `retry_after_cap_seconds=65` (T15) | `config.json: limits_common` | Giang; chữ thông điệp 429 của nhà cung cấp chưa xác minh |
| `pilot.retry_allowance=0.1` (phụ cấp retry cho trần --max-calls gợi ý) (T15) | `config.json: pilot` | Giang |
| Mã thoát 2/3/4 | `cli.py` | không cần |
| Model theo `.env`/yml (G7), chưa xác minh tồn tại | `config`/`.env` | Giang, pilot kiểm |

## Tự phản biện
- R1: Port lệch Java âm thầm -> ví dụ cố định, check-sync (version + hash prompt + SOURCE_PIN), báo cáo ghi giới hạn.
- R2: Cache khóa có `attempt`/`repeat` nhưng nếu đổi `config` không đổi prompt thì dùng lại cache: chủ ý, ghi README.
- R3: Import `metrics` phẳng va chạm tên: bridge kiểm `__file__`.

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
Chưa tra (không cần; không chọn thư viện mới). Chưa xác minh: giá/hạn mức, model.

## Kiểm tra rủi ro
- Chạm hợp đồng công khai: không · Schema/migration dữ liệu: không · Tiền/bảo mật/phân quyền: có (khóa API, quota/chi phí) · Lõi dùng chung nhiều module/client: không
- Khuyến nghị `risk: normal`: công cụ offline tách biệt, không chạm production; rủi ro Cao đã có biện pháp cụ thể và test.
