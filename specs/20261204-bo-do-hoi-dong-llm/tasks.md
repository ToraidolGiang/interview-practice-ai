# Tasks: Bộ đo hội đồng LLM (Gemini + Groq)
Test chung: `python -m unittest discover -s scripts/eval/tests -t scripts/eval` (chỉ chạy file test của WP khi làm). Tham chiếu Java ở `backend/src/main/java/com/example/interviewpractice/` (viết tắt `J/`). DoD chung: test của WP pass, lint sạch, không ngoài `scripts/eval/` (+ `data/eval/.gitignore`), không in khóa.
Quy tắc wave: WP cùng wave chạy song song, không chung file và không phụ thuộc nhau; mỗi WP ở wave sau mọi WP nó phụ thuộc. Bảng đối chiếu (WP, wave, phụ thuộc) ở cuối file.

## Wave 1 (nền; không chung file)
- [x] T1: Nền: package, config, safety, secrets, base port, README khung, `data/eval/.gitignore`
  - Files: scripts/eval/cli.py (khung, chỉ subcommand rỗng), scripts/eval/config.json, scripts/eval/evalkit/{__init__,config,safety,secrets}.py, scripts/eval/evalkit/providers/{__init__,base}.py, scripts/eval/README.md, scripts/eval/tests/{__init__,test_safety,test_secrets}.py
  - Đọc trước: scripts/gold/test_metrics.py:1-12; .gitignore:14-50 (chỉ để biết, không sửa); .env.example:8-25; design.md mục "Biện pháp R-I1, R-S1", "Hợp đồng nội bộ"
  - Phụ thuộc: —
  - AC: AC-3, AC-4, AC-15, AC-35 (console UTF-8), AC-36
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: `python -m unittest scripts/eval/tests/test_safety.py scripts/eval/tests/test_secrets.py` (qua discover -p)
  - DoD: `ensure_cache_ignored` idempotent; `redact` che khóa + dạng URL-encode; `require_keys` báo provider thiếu (AC-4, test_secrets); `load_env` không in giá trị

- [x] T2: Port calculators thuần + ví dụ cố định
  - Files: evalkit/port/{__init__,versions,reference_points,quote,correctness,score}.py, tests/test_port_calculators.py, tests/test_port_quote.py
  - Đọc trước: J/service/scoring/CorrectnessCalculator.java:30-50; QuoteValidator.java:53-106; ScoreCalculator.java:35-64; ReferencePoints.java:15-36; các test Java: CorrectnessCalculatorTest:44-75, ScoreCalculatorTest:33-107, QuoteValidatorTest:26-105, ReferencePointsTest:13-38
  - Phụ thuộc: —
  - AC: AC-5 (một phần), AC-6
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_port_calculators, test_port_quote
  - DoD: Decimal HALF_UP (không dùng round()); quote: category L/N, NFC trước lower, đ/Đ, NFD, `..`/`…`, rỗng; mọi hàm có comment `Java: file:dòng`; mỗi test ghi `Java test: file:dòng`

## Wave 2 (phụ thuộc Wave 1; không chung file)
- [x] T3: Port prompt, schema, validator, scorer flow, detector lỗi kiến thức
  - Files: evalkit/port/{prompt,schema,validator,scorer,knowledge}.py, tests/test_port_prompt_schema.py, tests/test_port_scorer.py, tests/test_port_knowledge.py
  - Đọc trước: J/service/ai/PromptBuilder.java:19-75; GeminiLlmClient.java:93-126; GroqChat.java:29-77; LlmResultValidator.java:1-160; LlmScorer.java:51-122; GeminiKnowledgeErrorDetector.java:36-154 và GroqKnowledgeErrorDetector.java (64 dòng)
  - Phụ thuộc: T2 (import `port/correctness`, `port/quote`, `port/reference_points`; chỉ import, không sửa)
  - AC: AC-5, AC-7 (hash prompt), AC-12 (phần thuần), AC-13 (schema)
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_port_prompt_schema, test_port_scorer, test_port_knowledge
  - DoD: SYSTEM_PROMPT nguyên văn kể cả literal `\n`; schema Gemini/Groq khớp; checkPoints/keepSupported/penalize theo LlmScorerTest:199,228,239,105-139; ghi hằng version
  - Ghi chú: nếu thấy T3 vượt ngân sách, tách `knowledge.py` sang T3b ở wave sau T3 (T3b không chung file với WP cùng wave của nó; T5 phải thêm phụ thuộc T3b nếu dùng)

- [x] T6: Thống kê: bridge metrics, bootstrap theo cụm, precision/recall
  - Files: evalkit/stats/{__init__,gold_bridge,bootstrap,prf}.py, tests/test_bootstrap.py, tests/test_prf.py
  - Đọc trước: scripts/gold/metrics.py:25-100; scripts/gold/test_metrics.py:1-30
  - Phụ thuộc: T1
  - AC: AC-21, AC-22 (hàm cờ n), AC-28 (hàm prf), AC-37
  - UI: không
  - Ngân sách: ≤ 25 tool-use
  - Test phạm vi: test_bootstrap, test_prf
  - DoD: CI suy biến khi tất cả khớp; seed lặp lại; đếm lần bỏ khi QWK None; bridge kiểm `metrics.__file__`

- [x] T7: Bộ sinh kiểm thử cấu tạo + swaps.json
  - Files: scripts/eval/swaps.json, evalkit/synth/{__init__,assemble,variants}.py, tests/test_synth.py
  - Đọc trước: data/gold/gold_v1.jsonl (6 reference_answer TECHNICAL, dùng grep/python lọc); port/reference_points.py (T2); design.md "Bộ cấu tạo", D5-D7
  - Phụ thuộc: T2
  - AC: AC-25, AC-26, AC-27
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_synth
  - DoD: swaps.json chỉ chứa hoán đổi chắc chắn (đọc 30 ý, không bịa); id `syn-`; không ghi vào data/gold (AC-27, test_synth); ý thiếu mục -> báo "không kiểm được hoán đổi"; override.json

## Wave 3 (phụ thuộc Wave 1-2; không chung file)
- [x] T4: Provider adapters, http backoff, provider giả
  - Files: evalkit/providers/{http,gemini,groq,fake}.py, evalkit/budget.py, tests/test_providers.py, tests/test_http_backoff.py
  - Đọc trước: providers/base.py (T1); J/service/ai/GeminiLlmClient.java:48-72; GroqChat.java:29-52; application.yml:38-63; design.md "Hợp đồng nội bộ"
  - Phụ thuộc: T1, T3 (schema)
  - AC: AC-2 (đếm), AC-3, AC-11, AC-13
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_providers, test_http_backoff
  - DoD: HTTP đếm qua `CallBudget` trước khi gửi; backoff đọc Retry-After; sleep tiêm được; lỗi qua `redact`; không lưu header

- [x] T8: `--check-sync`
  - Files: evalkit/sync_check.py, scripts/eval/SOURCE_PIN.md, tests/test_sync_check.py, tests/fixtures/ (bản sao Java mini)
  - Đọc trước: J/service/ai/PromptBuilder.java:19-54; RubricConfig.java:18; impact.md I8 và "Nguồn lệch"
  - Phụ thuộc: T3
  - AC: AC-8, AC-9
  - UI: không
  - Ngân sách: ≤ 25 tool-use
  - Test phạm vi: test_sync_check
  - DoD: SOURCE_PIN.md ghi sha256 các file nguồn lúc làm (bước đầu tiên, trước mọi chỉnh nguồn); mô phỏng bỏ thụt lề text block; version lệch hoặc hash prompt lệch -> mã 3

- [x] T10: Phân tích so sánh (agreement, hội đồng, tỷ lệ theo provider)
  - Files: evalkit/stats/agreement.py, tests/test_agreement.py
  - Đọc trước: stats/{gold_bridge,bootstrap}.py (T6); scripts/gold/metrics.py:25-100; design.md G4, D8
  - Phụ thuộc: T6
  - AC: AC-18, AC-19, AC-20, AC-21 (áp dụng), AC-22, AC-23, AC-24
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_agreement
  - DoD: lát tiêu chí x loại x thang (1-5 và 0-100); n dưới mỗi bảng; n<30 -> cờ "mẫu nhỏ, không kết luận", không từ "tốt/kém"; hàng claude_blind vs nguoi_cham_1 trên mẫu chung; test riêng cho AC-19 (Gemini/Groq/hội đồng HALF_UP vs nguoi_cham_1, n=100) và AC-20 (vs claude_blind n=144 + hàng claude_blind vs nguoi_cham_1)

- [x] T11: Danh sách lệch + bảng theo question_id/ý
  - Files: evalkit/output/{__init__,csvio,review_list}.py, tests/test_review_list.py
  - Đọc trước: data/gold/labels/*.jsonl (1 dòng mỗi file); port/reference_points.py; design.md G9
  - Phụ thuộc: T2, T6 (chỉ dạng kết quả mẫu theo "Hợp đồng nội bộ")
  - AC: AC-30, AC-31, AC-32, AC-35 (CSV BOM)
  - UI: không
  - Ngân sách: ≤ 25 tool-use
  - Test phạm vi: test_review_list
  - DoD: đúng top-N, sắp giảm dần, hòa -> TECHNICAL rồi id; cột trống nhận xét; nhãn "không có reference_answer" (AC-31); bảng theo ý có tỷ lệ bất đồng verdict (AC-32); CSV có BOM

- [x] T12: Đánh giá bộ cấu tạo (precision/recall, báo động giả)
  - Files: evalkit/synth/evaluate.py, tests/test_synth_eval.py
  - Đọc trước: synth/variants.py (T7); stats/{prf,bootstrap}.py (T6); design.md AC-28
  - Phụ thuộc: T6, T7
  - AC: AC-28, AC-29 (dữ liệu cho báo cáo)
  - UI: không
  - Ngân sách: ≤ 25 tool-use
  - Test phạm vi: test_synth_eval
  - DoD: P/R mức ý cho drop và swap (hai tiêu chí riêng); báo động giả trên bản full; CI theo question_id; ghi n

## Wave 4
- [x] T5: Cache + runner + pipeline chấm 1 mẫu
  - Files: evalkit/{cache,pipeline,runner}.py, tests/test_cache.py, tests/test_pipeline.py, tests/test_runner_budget.py
  - Đọc trước: design.md "Khóa cache", "Dòng cache"; port/scorer.py (T3); budget.py (T4)
  - Phụ thuộc: T3, T4
  - AC: AC-2, AC-7, AC-10, AC-12, AC-14, AC-17 (repeat), AC-24 (đếm thô)
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_cache, test_pipeline, test_runner_budget
  - DoD: retry INVALID đúng 1 lần; resume không gọi lại; `--refresh`; INVALID/ERROR đếm, không bỏ im lặng; dòng cache ghi version + system_sha256

## Wave 5
- [x] T9: Pilot + CLI `pilot`/`run`/`check-sync` nối đủ
  - Files: evalkit/pilot.py, scripts/eval/cli.py, tests/test_pilot.py, tests/test_cli.py
  - Đọc trước: cli.py khung (T1); runner.py, pipeline.py (T5); sync_check.py (T8); design.md "Pilot", "Mã thoát"
  - Phụ thuộc: T1, T4, T5, T8
  - AC: AC-1, AC-2 (thiếu `--max-calls` -> mã 2), AC-4, AC-8, AC-17
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_pilot, test_cli
  - DoD: `ensure_cache_ignored` gọi trước request đầu; thiếu khóa dừng trước mọi request; ngoại suy 144 và in trần lượt gọi; không có giá thì chỉ token

## Wave 6
- [x] T13: Báo cáo markdown, khối Giới hạn, quét cụm cấm, CLI `report`/`synth`
  - Files: evalkit/output/report.py, scripts/eval/cli.py (thêm subcommand), tests/test_report.py, tests/test_report_deterministic.py, tests/test_output_scan.py
  - Đọc trước: output/review_list.py (T11); stats/agreement.py (T10); synth/evaluate.py (T12); design.md "Báo cáo", AC-33..35
  - Phụ thuộc: T9, T10, T11, T12
  - AC: AC-15, AC-16, AC-17, AC-29, AC-33, AC-34, AC-35, AC-3 (quét đầu ra)
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_report, test_report_deterministic, test_output_scan
  - DoD: khối Giới hạn đủ mục (AC-33); cụm cấm quét được (AC-34, test_output_scan); cảnh báo lệch bản port ở đầu; mọi số có n và CI; byte-identical trừ dòng thời gian (AC-16); báo cáo UTF-8 (AC-35); quét thư mục đầu ra không thấy khóa giả

## Wave 7
- [x] T15: Pacing theo hạn mức (pacer, limits theo provider, hai provider song song, ước tính thời gian, sửa trần gợi ý)
  - Files: TẠO evalkit/pacing.py, tests/test_pacing.py, tests/test_runner_pacing.py. SỬA (file của WP đã DONE, phải chạy lại test của chúng): evalkit/config.py + scripts/eval/config.json (T1; thêm `limits`, `limits_common`, `pilot.retry_allowance`), evalkit/runner.py (T5), evalkit/providers/http.py (T4; chỉ móc `pacing.current()` trước `budget.acquire()`, `on_rate_limited` khi 429, trần Retry-After theo cấu hình), evalkit/pilot.py (T9), scripts/eval/cli.py (T9/T13; chỉ dựng `pacers` từ `cfg.limits`)
  - Đọc trước: providers/http.py:44-91; runner.py:1-80; config.py:1-44; pilot.py:20-50 và 74-129; budget.py:1-35; design.md "Pacing theo hạn mức", "Hợp đồng nội bộ"
  - Phụ thuộc: T4, T5, T9 (đều DONE)
  - AC: AC-2, AC-3 (phủ thêm); giãn token/phút, song song 2 provider, ước tính thời gian = bổ sung ngoài AC, do R-S4/pilot
  - UI: không
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: test_pacing (clock/sleep giả, không ngủ thật: giãn đúng theo tpm và rpm, hiệu chỉnh usage thật, pause theo Retry-After, nhận diện hạn mức ngày -> DailyQuotaExceeded, null = không giãn, lượt vượt tpm đi một mình, cấu hình thiếu khóa dùng mặc định); test_runner_pacing (hai provider chạy song song, daily_quota -> state.json {complete:false, reason:"daily_quota:<provider>"} + mã 4 + provider kia vẫn xong, retry vẫn đếm budget, state/log/cache không chứa khóa/header, thời gian ước tính tối thiểu và trần gợi ý không cộng retry 429). Hồi quy BẮT BUỘC chạy lại: test_providers, test_http_backoff, test_runner_budget, test_pipeline, test_cache, test_pilot, test_cli, test_secrets (config chưa có test riêng, phủ bằng test_pacing)
  - DoD: code + test pass, lint sạch; hành vi mặc định cũ không đổi khi không truyền `limits`; mọi lượt retry vẫn qua `CallBudget.acquire`; thời gian chờ pacing không làm timeout HTTP; không gọi API thật, không in khóa; không ngoài phạm vi

## Wave 8
- [x] T14: Kiểm cuối phạm vi và dọn
  - Files: scripts/eval/README.md (hoàn thiện cách chạy: pilot -> `run --max-calls`, test), không thêm mã khác
  - Đọc trước: design.md "Chiến lược test"; git status
  - Phụ thuộc: T13, T15
  - AC: AC-36, AC-37
  - UI: không
  - Ngân sách: ≤ 15 tool-use
  - Test phạm vi: toàn bộ `unittest discover` của scripts/eval (suite nhỏ, offline); `git diff --stat -- backend docs/api scripts/gold .gitignore` so với snapshot đầu task = rỗng; `git check-ignore -v data/eval/cache/x.jsonl`
  - DoD: README nêu rõ ranh giới chạy thật (cần khóa, `--max-calls`) và cảnh báo giới hạn; không còn tệp ngoài phạm vi

## Bảng đối chiếu (WP, wave, phụ thuộc)
| WP | Wave | Phụ thuộc |
|---|---|---|
| T1 | 1 | — |
| T2 | 1 | — |
| T3 | 2 | T2 |
| T6 | 2 | T1 |
| T7 | 2 | T2 |
| T4 | 3 | T1, T3 |
| T8 | 3 | T3 |
| T10 | 3 | T6 |
| T11 | 3 | T2, T6 |
| T12 | 3 | T6, T7 |
| T5 | 4 | T3, T4 |
| T9 | 5 | T1, T4, T5, T8 |
| T13 | 6 | T9, T10, T11, T12 |
| T15 | 7 | T4, T5, T9 |
| T14 | 8 | T13, T15 |
Kiểm: 15 WP; mỗi WP ở wave lớn hơn mọi phụ thuộc của nó. Chung file giữa các wave khác nhau (cli.py: T1/T9/T13/T15; config.py, http.py, runner.py, pilot.py: T15 sửa file của T1/T4/T5/T9; README: T1/T14) tuần tự nên hợp lệ; trong cùng wave không có file chung.
