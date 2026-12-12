# Review: Bộ đo độ chính xác offline bằng hội đồng LLM (vòng 1)

Kết luận: **REQUEST_CHANGES** (BLOCKER 0, MAJOR 1, MINOR 2, NIT 1).
Người ghi file: Orchestrator, chép từ báo cáo của reviewer (reviewer dùng 14 lượt tool-use, không sửa mã, không gọi API, không đọc khóa).
Gốc đường dẫn: `scripts/eval/`.

## Phát hiện

### F1 [MAJOR] (độ tin cậy 85) — Run "hoàn tất" dù mọi mẫu ERROR
- Bằng chứng: `evalkit/runner.py:96-105` và `cli.py:186-195`. `complete` chỉ xét `len(done) < len(tasks)`; kết quả `ERROR_*` vẫn vào `done`.
- Kịch bản: khóa sai -> mọi mẫu `ERROR_HTTP_401` -> `state.complete=true`, `reason=None`, exit 0, CLI không cảnh báo. Báo cáo (`output/report.py:193-194`) có nhắc, nhưng người chạy/CI chỉ nhìn mã thoát.
- Đề xuất: cảnh báo ERROR ở `cli.py:187`, thêm cờ `has_errors` vào state, cân nhắc mã thoát riêng (chốt với người duyệt).

### F2 [MINOR] (80-85) — Provider dừng vì hạn mức ngày bỏ qua mẫu đã có trong cache
- Bằng chứng: `evalkit/runner.py:54-55`. Khi provider dừng vì daily quota, `work()` thoát trước khi tra cache, nên mẫu đã có sẵn trong cache bị bỏ khỏi `results`/báo cáo của lần chạy đó (chạy lại vẫn bù được).
- Đề xuất: kiểm cache trước khi bỏ qua, hoặc ghi rõ là chủ ý.

### F3 [MINOR] (80) — Chỉ 429 đặt pause chung; 503 có Retry-After thì không
- Bằng chứng: `evalkit/providers/http.py:92-94` + `evalkit/pacing.py:146-159`. 503 có Retry-After chỉ làm luồng gọi tự ngủ; luồng khác (concurrency>1) vẫn gửi và tiêu ngân sách.
- Đề xuất: dùng cùng cơ chế pause cho 503 có Retry-After.

### F4 [NIT] — Khoảng trắng lạ
- `evalkit/runner.py:97`: khoảng trắng lạ giữa hai biểu thức nối trên một dòng.

## Trả lời các điểm soát
- (a) `pacing.py:149-151` nhận diện hạn mức ngày bằng chuỗi con (không phân biệt hoa thường) trên 300 ký tự đầu thân 429 + heuristic Retry-After > 600s. 'tpd'/'rpd' ngắn có thể trùng ngẫu nhiên nhưng chưa thấy thân 429 thật nào trùng nên không chấm >= 80. Nếu nhầm: provider bị coi cạn quota cả phiên (`daily_exhausted` không tự phục hồi), có cờ CHƯA HOÀN TẤT. Mẫu sửa được ở `config.py:27`.
- (b) Hai chờ không cộng dồn: `pause_until = now + min(ra, cap)` và `sleep(min(ra, cap))` cùng mốc, cap lấy từ pacer (`http.py:65`).
- (c) Đúng: xem F1.
- (d) Comment 'Java: file:dòng' đã đối chiếu đúng: CorrectnessCalculator.java 18-19, 30-50, 31-33, 34-36, 46, 47-48, 49; QuoteValidator.java 69-71, 74-94, 96-98, 100-106. Công thức CORRECTNESS/HALF_UP và chuẩn hóa quote khớp Java. Chưa kiểm: Java `toLowerCase(Locale.ROOT)` vs Python `str.lower()` có thể khác với vài ký tự đặc biệt như 'İ'.
- (e) `report.py` có danh sách cụm cấm (:30-31), chặn ghi (:397), cảnh báo ở :47 và :59; không thấy cụm khẳng định quá mức.

## Điểm tốt đã kiểm
- Khóa API: `http.py` không giữ header, lỗi tạo bằng `from None` chỉ lấy tên kiểu ngoại lệ, snippet qua redact; redact che dạng thô, quote, quote_plus; `cache.put` redact cả dòng JSON; lỗi hạ tầng không vào cache; `safe_cell` redact mọi ô CSV.
- An toàn đường dẫn: `resolve_inside` chặn traversal; tên provider kiểm bằng regex; `.gitignore` của out_dir luôn có `cache/` và `state.json`.
- CSV injection: `safe_cell` thêm `'` cho ô bắt đầu bằng `= + - @ \t \r`.
- Cache JSONL chịu dòng hỏng (skipped_lines), xuống dòng khi dòng cuối cụt, ghi qua lock, khóa cache tất định.
- Ngân sách: mỗi lượt retry gọi `budget.acquire()` trước khi gửi (`http.py:72`) nên đếm đúng cả retry.
- Pacer: trạng thái theo luồng dùng `threading.local`, `settle` luôn chạy trong `finally` (`pacing.py:176`), cửa sổ trượt dùng lock.
- `gold_bridge.py` kiểm đường dẫn `metrics.__file__` chống import nhầm module trùng tên.
- Bootstrap vector hóa bằng numpy (2000 lần, theo cụm, seed cố định), không rủi ro thời gian; nếu AC yêu cầu 'Python thuần' thì numpy là phụ thuộc, chưa đối chiếu lại AC này.
- `pipeline.py` lấy chỉ số ý từ `p.position`; không thấy lỗi lệch 0/1-based ở các đoạn đã đọc.

## Chưa xác minh (reviewer chạm trần tool-use) — KHÔNG được coi là đã duyệt
- File chưa đọc: `port/score.py`, `port/scorer.py`, `port/validator.py`, `sync_check.py`, `providers/gemini.py`, `providers/groq.py`, `pilot.py`, `output/review_list.py`, `stats/agreement.py`; `report.py` và `cli.py` chỉ đọc qua grep.
- Chưa đối chiếu từng AC (37), WP (15) và `impact.md`.
- Chưa kiểm cách provider truyền khóa (Gemini có thể để khóa trong URL query; đường lỗi đã redact và HttpError không in URL, nhưng chưa đọc `gemini.py`).
- Chưa kiểm chứng việc không đổi mã production Java: `git status` cho thấy `backend/` có file đã sửa nhưng thuộc nhánh Groq/Gemini, không phải task này; chưa đối chiếu ranh giới.
- Chưa kiểm ngoại lệ không phải `HttpError` thoát từ port trong `work()`: nếu có, `f.result()` có thể làm run dừng mà không ghi `state.json`.

---

# Vòng 2 (reviewer mới) — APPROVE CÓ ĐIỀU KIỆN
Người ghi file: Orchestrator, chép từ báo cáo reviewer (17 lượt tool-use, vượt trần 15; phần B và C chưa đủ).

## Trạng thái vòng 1 (đã xác nhận trong mã)
| Mã | Trạng thái | Bằng chứng |
|---|---|---|
| F1 | ĐÃ SỬA | runner.py:116-120 (has_errors, error_counts); cli.py:195-206 (cảnh báo từng provider, cảnh báo mạnh khi mọi mẫu ERROR, mã thoát vẫn 0/4); test_cli.py:130-152 bắt được lỗi cũ, không lộ khóa |
| F2 | ĐÃ SỬA | runner.py:24-31, 57-58, 69-71 (_CacheOnlyPort); test_runner_pacing.py:194-208 (done==1, results chỉ chứa s2); assert port.n<=2 yếu nhưng hai assert còn lại đủ bắt lỗi cũ |
| F3 | ĐÃ SỬA | http.py:94-95, pacing.py:146-152; 3 test ở test_pacing.py:295-305 |
| F4 | ĐÃ SỬA | runner.py:97 |
| E2 | ĐÃ SỬA | review_list._crit (:39-49); test_review_list.py:126 |

## Phát hiện mới
- **F5 [MINOR]** (80) runner.py:64-82, 89-95: ngoại lệ ngoài {HttpError, InvalidResult, ValueError, BudgetExhausted, DailyQuotaExceeded} (ví dụ OSError từ cache.put khi đầy đĩa, RecursionError từ json.loads với JSON lồng cực sâu) làm run chết mà không ghi state.json và results/*.jsonl; các tác vụ còn lại trong hàng đợi vẫn chạy hết và tiêu ngân sách (finally shutdown(wait=True)); cli.py:183 chỉ bắt OSError/ValueError nên hiện traceback. Cache đã ghi nên chạy lại vẫn tiếp tục. Đề xuất: trong work() bắt Exception còn lại, đánh dấu mẫu ERROR_INTERNAL và dừng khi gặp lỗi hạ tầng; hoặc cancel các future còn lại khi f.result() ném.
- **F6 [NIT]** (80) port/scorer.py:67: BudgetExhausted và DailyQuotaExceeded là Exception nên except Exception của score() nuốt chúng rồi gọi fetch(2). Hiện vô hại (lượt hai ném lại cùng lỗi) trừ khi có cache hit ở attempt 2. Đề xuất: cho hai lớp kế thừa BaseException hoặc bọc bằng _Abort như HttpError.

## Đã đọc, không có phát hiện chặn
gemini.py:53 (khóa ở header x-goog-api-key, không trong URL/query), groq.py:53 (Bearer), http.py:78-82 (lỗi chỉ in tên kiểu, `from None`), port/validator.py, port/score.py (Decimal ROUND_HALF_UP, không dùng round()), port/scorer.py (hạ bậc quote như Java), port/knowledge.parse, output/review_list.py (index 1-based nhất quán, sắp xếp tất định, safe_cell).

## CHƯA kiểm (không được coi là đã duyệt)
sync_check.py, pilot.py, stats/agreement.py; report.py và các test ngoài hàm test F-mã chỉ đọc một phần; chưa so Java theo file:dòng cho ScoreCalculator/LlmScorer; AC-3, AC-7, AC-8, AC-13, AC-21, AC-24, AC-33 và 28 AC còn lại chưa có kết luận; chưa kiểm ranh giới không đổi mã Java production ở vòng này.

---

# Vòng 3 (reviewer bổ sung) — APPROVE phần được giao
Người ghi file: Orchestrator, chép từ báo cáo reviewer (12 lượt tool-use).

## Phát hiện mới
- **F7 [MINOR]** (80) sync_check.py:62: find('"""') cắt text block sớm nếu prompt Java có chuỗi `\"""`. Prompt hiện tại không có. Đề xuất: bỏ qua `"""` đứng sau `\`.
- **F8 [MINOR]** (80) sync_check.py:90: mô phỏng .formatted chỉ thay `%s`; nếu prompt Java có `%%` sẽ báo lệch giả (lệch về phía báo động, an toàn).
- **F9 [MINOR]** (80) sync_check.py:179-181: trích SYSTEM_PROMPT ra None (đổi tên hằng) thì không báo riêng; hash file PromptBuilder.java vẫn bắt lệch. Đề xuất: in cảnh báo.
- **F10 [MINOR]** (60, Orchestrator xác minh trong mã) stats/agreement.py:152-153 gọi gold_bridge.content_score, truy cập label["scores"][code] cho mọi tiêu chí trong WEIGHTS; một cặp thiếu tiêu chí gây KeyError làm hỏng cả báo cáo. Validator hiện bắt buộc đủ tiêu chí cho kết quả OK nên rủi ro thấp; nhãn người/claude_blind chưa kiểm đủ tiêu chí. Đề xuất: chỉ tính 0-100 cho cặp đủ tiêu chí + test.

## Đạt
sync_check.py (hash CRLF/LF, mã 0/2/3, không gọi write_pin, đường dẫn Java cố định); pilot.py (mẫu tất định, ngoại suy tách theo loại, trần gợi ý đúng công thức, 404 -> mã 2, không in tiền khi thiếu giá, usage None); stats/agreement.py (QWK/MAE/Spearman từ metrics.py, None khi mẫu số 0, hội đồng (a+b+1)//2, off_topic OR, chỉ lấy OK + đếm loại, bias pred-ref, small_n từ config, bootstrap theo cụm seed cố định).

## Bảng AC
AC-24 xác nhận. AC-8, AC-13, AC-21: xác nhận một phần/cấu hình. AC-3, AC-7, AC-33: một phần. AC-34: CHƯA kiểm.

## Còn chưa kiểm
So công thức với ScoreCalculator.java/LlmScorer.java (vòng 2 đã khớp theo comment Java); report.py ngoài các đoạn đã đọc; ranh giới không đổi Java production (đã kiểm bằng lệnh git ở T14); AC-34 chi tiết.
