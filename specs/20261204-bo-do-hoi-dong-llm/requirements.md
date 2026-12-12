# Yêu cầu: Bộ đo độ chính xác offline bằng hội đồng LLM (Gemini + Groq)

## Bối cảnh & vấn đề
- Hệ thống chấm: LLM chấm từng tiêu chí (có quote), server tính điểm (`LlmScorer.java:41`, `ScoreCalculator.java:35-64`). Chưa có cách đo định lượng độ chính xác ngoài `scripts/gold/metrics.py` (chỉ QWK/MAE/spearman, không CI, không precision/recall, một bộ pred).
- Backend không có runner offline (explore.md mục Điểm vào) nên bộ đo phải port lại prompt/schema/công thức sang Python.
- Chuẩn so sánh hiện có: `nguoi_cham_1.jsonl` (1 người, không chuyên, 100 nhãn) và `claude_blind.jsonl` (144 nhãn). Không có chuyên gia, không có trần người–người.
- Người dùng cuối: Giang (chủ dự án) và người IT rà `reference_answer`.

## Mục tiêu
Biết, kèm khoảng tin cậy, (1) hai provider có nhất quán với nhau không, (2) khớp bao nhiêu với người không chuyên và với claude_blind, (3) phần verdict/errors bắt được lỗi cấu tạo đến đâu, (4) những câu nào nên nhờ người IT rà reference_answer. Không đổi code production.

## Phạm vi
- Mã trong `scripts/eval/` (Python, chỉ thư viện chuẩn + `requests`/`numpy`/`scipy` đã có), tái dùng `scripts/gold/metrics.py` (QWK, MAE, spearman, content_score).
- Chạy 144 mẫu `data/gold/gold_v1.jsonl` qua Gemini và Groq theo đúng đường chấm của backend (kể cả bước kiểm lỗi kiến thức cho TECHNICAL).
- Chạy thử ~5 mẫu ước lượng token/chi phí; cờ `--max-calls`.
- Bộ kiểm thử cấu tạo từ `reference_answer` (TECHNICAL: 6 câu x 5 ý).
- Báo cáo markdown + CSV, danh sách ~30 câu lệch.

## Ngoài phạm vi
- Chạy Claude mới làm giám khảo (đã chốt); claude_blind chỉ là điểm so sánh.
- Sửa prompt/rubric/code backend, sửa gold, sửa nhãn, sửa reference_answer.
- Xác định reference_answer có đúng theo chuyên gia hay không; bộ cấu tạo chỉ đo khả năng phát hiện.
- Chấm DELIVERY / âm thanh / STT.
- Tích hợp CI, giao diện, bảng giá chính thức, tối ưu chi phí.

## User stories
- US-1: Là chủ dự án, tôi muốn ước lượng token/chi phí và giới hạn số lượt gọi trước khi chạy cả bộ để không đốt quota.
- US-2: Là chủ dự án, tôi muốn chạy 144 mẫu qua Gemini và Groq (đúng đường chấm backend) để có điểm hai bên.
- US-3: Là chủ dự án, tôi muốn QWK/MAE/độ lệch giữa hai provider và so với người/claude_blind kèm CI, theo tiêu chí và loại câu.
- US-4: Là chủ dự án, tôi muốn bộ kiểm thử cấu tạo (bỏ ý, hoán đổi khái niệm) để đo precision/recall của verdict và errors.
- US-5: Là người IT, tôi muốn danh sách ~30 câu hai bên lệch nhau để rà reference_answer.
- US-6: Là chủ dự án, tôi muốn kết quả tái lập và báo cáo trung thực về giới hạn để không kết luận quá mức.

## Tiêu chí nghiệm thu

### Chạy thử, giới hạn, an toàn (US-1)
- AC-1 (US-1): Given chế độ `--pilot` (mặc định 5 mẫu, có seed), When chạy, Then in số lượt gọi, token vào/ra thực đo (từ trường usage của API) theo provider, ngoại suy cho 144 mẫu, và chi phí ước lượng theo bảng đơn giá nằm trong file cấu hình (ghi rõ "chưa xác minh bảng giá"); không có đơn giá thì chỉ in token.
- AC-2 (US-1): Given `--max-calls N`, When số lượt gọi HTTP thật (tính cả retry) chạm N, Then dừng gọi mới, ghi trạng thái "chưa hoàn tất" cùng số mẫu còn lại, lưu phần đã chạy; chạy lại cùng lệnh tiếp tục từ cache mà không gọi lại mẫu đã có.
- AC-3 (US-1): Given chạy bất kỳ chế độ nào, Then khóa API chỉ đọc từ biến môi trường/`.env`, không xuất hiện trong log, cache, báo cáo, CSV, thông báo lỗi (có test quét thư mục đầu ra không chứa giá trị khóa); header/URL có khóa bị che khi in lỗi.
- AC-4 (US-1): Given thiếu khóa của một provider, When chạy, Then báo rõ provider nào thiếu và dừng trước khi gọi bất kỳ API nào (không chạy nửa vời một bên).

### Port đúng đường chấm (US-2)
- AC-5 (US-2): Given port Python, Then có mô-đun riêng cho: dựng prompt (system + user, thẻ transcript thay bằng " ", literal `\n` ở PromptBuilder dòng 53 sao nguyên văn), schema (Gemini `responseSchema`, Groq `toJsonSchema`), `ReferencePoints.parse` (≤10 ý, bỏ tiền tố), validator kết quả, `checkPoints` hạ bậc quote, `QuoteValidator`, `CorrectnessCalculator`, `ScoreCalculator`; mỗi hàm ghi comment `Java: file:dòng`.
- AC-6 (US-2): Given port, Then có test đối chiếu với ví dụ cố định lấy từ giá trị đã biết của Java (nên trích từ test Java hiện có hoặc tính tay có ghi nguồn): CorrectnessCalculator (COVERED +1, PARTIAL +0.5, INCORRECT -0.5, trừ 0.5/lỗi, 1+round HALF_UP(4*coverage), ví dụ x.5 phải lên, không dùng round() banker's), ScoreCalculator (offTopic -> min 30, làm tròn 1 chữ số HALF_UP), QuoteValidator (NFC + lowercase + ký tự không phải \p{L}\p{N} thành khoảng trắng, tách `\.{2,}|…`, >50% mảnh, quote rỗng = không hợp lệ; có ca tiếng Việt có dấu, đ/Đ, dấu tổ hợp NFD).
- AC-7 (US-2): Given mỗi lần chạy, Then báo cáo và mỗi dòng cache ghi `PROMPT_VERSION` và `RUBRIC_VERSION` mà bản Python đã port (hiện đối chiếu: prompt-v3 / rubric-v1.0 tại PromptBuilder.java:19, RubricConfig.java:18), kèm hash SHA-256 của system prompt đã dựng.
- AC-8 (US-2): Given hằng `PROMPT_VERSION`/`RUBRIC_VERSION` trong Java đổi khác bản đã port, When chạy lệnh kiểm `--check-sync`, Then lệnh đọc 2 hằng từ nguồn Java bằng regex và thoát mã khác 0 kèm thông báo "bản port lệch"; chạy chính thức cũng cảnh báo to ở đầu báo cáo. (Chỉ phát hiện lệch phiên bản, không phát hiện sửa nội dung prompt mà quên tăng version — ghi giới hạn này trong báo cáo.)
- AC-9 (US-2): Given `--check-sync`, Then ngoài version còn so hash của khối SYSTEM_PROMPT trích từ PromptBuilder.java (chuẩn hóa xuống dòng) với hash prompt Python; lệch -> cảnh báo.
- AC-10 (US-2): Given mỗi mẫu, When gọi LLM trả JSON sai schema/INVALID_RESULT, Then thử lại đúng 1 lần (tối đa 2 lần gọi như backend); sau đó ghi mẫu là INVALID và đếm vào "tỷ lệ INVALID_RESULT" theo provider, không bỏ mẫu im lặng.
- AC-11 (US-2): Given lỗi tạm thời (HTTP 429/503, timeout), When gọi, Then retry có backoff tăng dần (đọc `Retry-After` nếu có) tối đa số lần cấu hình; hết lượt -> ghi mẫu "ERROR_<mã>" và tiếp tục mẫu khác; các retry hạ tầng này tính vào `--max-calls` và tách khỏi retry INVALID_RESULT trong thống kê. Timeout của bộ đo riêng (mặc định cao hơn 15s backend), cấu hình được.
- AC-12 (US-2): Given mẫu TECHNICAL có reference_answer, Then thực hiện thêm bước kiểm lỗi kiến thức (prompt + schema `{errors:[{quote,explanation}]}`, tối đa 5 lỗi, bỏ phần tử thiếu trường), giữ lại chỉ lỗi có quote nằm trong transcript (`keepSupported`), rồi tính lại CORRECTNESS với errorCount; mẫu không TECHNICAL không gọi bước này.
- AC-13 (US-2): Given mỗi provider, Then dùng đúng cấu hình backend: Gemini (temperature 0.2, responseSchema; model lấy từ `.env`/`application.yml`) và Groq (json_object, schema nhúng trong system prompt, không reasoning_effort/max_tokens); tên model thật đã dùng được ghi vào báo cáo.

### Tái lập & cache (US-6)
- AC-14 (US-6): Given mỗi phản hồi thô (kèm provider, model, hash prompt, loại gọi: chấm/kiểm lỗi, số lần thử, usage), Then ghi vào cache `data/eval/cache/` (JSONL, một dòng/lượt gọi), khóa cache = hash(provider, model, prompt, schema); chạy lại không gọi API khi có cache; `--refresh` buộc gọi lại.
- AC-15 (US-6): Given thư mục cache, Then nằm trong `.gitignore` (không commit), có test/quét xác nhận không chứa khóa API; báo cáo và CSV tổng hợp (không chứa transcript đầy đủ ngoài mức cần cho 30 câu lệch) được phép commit.
- AC-16 (US-6): Given cùng cache + cùng `--seed` (mặc định 20261204), When chạy lại bước phân tích, Then báo cáo giống từng byte (trừ dòng thời gian), gồm bootstrap CI và việc chọn mẫu pilot/biến thể.
- AC-17 (US-6): Given LLM không tất định, Then báo cáo ghi rõ: kết quả là một lần chạy, chưa đo độ lặp lại; tùy chọn `--repeat K` (mặc định 1) để chạy lại và báo độ lặp lại như `metrics.py:164-167`.

### Chỉ số hội đồng và so sánh (US-3)
- AC-18 (US-3): Given điểm Gemini và Groq trên 144 mẫu, Then báo QWK, MAE, độ lệch trung bình có dấu (Gemini−Groq), tỷ lệ khớp tuyệt đối và lệch ≤1 điểm, theo từng tiêu chí (RELEVANCE, STRUCTURE, DEPTH, CORRECTNESS) và theo loại câu (BEHAVIORAL, SITUATIONAL, TECHNICAL, INTRO), cả ở thang tiêu chí 1-5 và điểm nội dung `content_score` 0-100.
- AC-19 (US-3): Given `nguoi_cham_1` (100 nhãn, `rating_set` True), Then báo cùng bộ chỉ số (QWK/MAE/lệch có dấu) cho: Gemini vs người, Groq vs người, trung bình hội đồng (làm tròn HALF_UP, nêu rõ quy tắc) vs người; chỉ tính trên 100 mẫu có nhãn, nêu n dưới mỗi bảng.
- AC-20 (US-3): Given `claude_blind` (144 nhãn), Then báo tương tự cho Gemini, Groq, hội đồng vs claude_blind, và thêm hàng claude_blind vs nguoi_cham_1 (trên 100 mẫu chung) làm điểm tham chiếu.
- AC-21 (US-3): Given mọi số liệu ở AC-18..20, Then kèm khoảng tin cậy bootstrap 95% (percentile, mặc định 2000 lần lấy mẫu lại, seed cố định); bootstrap lấy lại mẫu theo câu hỏi (cụm 6 câu trả lời cùng `question_id`), không theo từng mẫu, vì 6 câu trả lời cùng câu hỏi không độc lập; ghi cách chọn này vào báo cáo. Khi QWK không xác định (mẫu số 0) trong lần lấy mẫu, bỏ lần đó và báo số lần bỏ.
- AC-22 (US-3): Given nhóm nhỏ (n < 30, ví dụ TECHNICAL có 36 mẫu / 6 câu hỏi, nhóm theo tiêu chí x loại câu), Then đánh dấu "mẫu nhỏ, CI rộng, không kết luận" và không in diễn giải kiểu "tốt/kém" cho nhóm đó; CI chứa cả giá trị rất thấp và rất cao thì nói thẳng là không phân biệt được.
- AC-23 (US-3): Given off_topic, Then báo thêm độ khớp cờ offTopic của từng provider với nhãn người (8 mẫu off_topic=true; nêu n rất nhỏ) và tỷ lệ injectionSuspected.
- AC-24 (US-3): Given báo cáo, Then có mục tỷ lệ theo provider: INVALID_RESULT, ERROR, quote bị hạ bậc (quoteInvalid), tiêu chí bị hạ về 2 vì quote không hợp lệ.

### Bộ kiểm thử đúng-theo-cấu-tạo (US-4)
- AC-25 (US-4): Given 6 reference_answer TECHNICAL (mỗi cái 5 ý, tối đa 30 ý gốc), When sinh bộ kiểm thử, Then tạo cho mỗi câu: (a) 1 bản "đầy đủ" (transcript = ghép đủ các ý gốc diễn đạt thành câu nói), (b) biến thể "bỏ ý i" cho từng i (nhãn đúng: ý i = MISSING, các ý còn lại không MISSING), (c) biến thể "hoán đổi khái niệm" cho từng ý có thể hoán (nhãn đúng: errors có ≥1 mục, và/hoặc verdict ý đó không COVERED).
- AC-26 (US-4): Given biến thể hoán đổi, Then quy tắc sinh kiểm được và tất định: dùng danh sách hoán đổi viết tay `scripts/eval/swaps.json` (cặp khái niệm/giá trị -> khái niệm/giá trị sai, mỗi mục có `question_id`, `point_index`, chuỗi gốc, chuỗi thay); bản sinh tự động chỉ thay chuỗi theo danh sách; ý nào chưa có mục hoán đổi thì bỏ qua và báo "ý không kiểm được hoán đổi" (không bịa). Số ý có/không có mục hoán đổi ghi trong báo cáo.
- AC-27 (US-4): Given biến thể sinh ra, Then lưu `data/eval/synthetic/*.jsonl` (id có tiền tố `syn-`, nhãn kỳ vọng, nguồn `question_id/point_index/kiểu`), tách hẳn khỏi gold_v1 (không ghi đè, không lẫn vào AC-18..20); văn bản transcript tổng hợp viết bằng quy tắc ghép từ ý gốc, có tùy chọn người rà/viết lại (file override) — mặc định đề xuất D5.
- AC-28 (US-4): Given kết quả LLM trên bộ cấu tạo, Then báo theo provider: precision/recall của "MISSING đúng ý bỏ" (verdict, mức ý), precision/recall của "bắt lỗi hoán đổi" (errors có quote nằm trong đoạn đã hoán, hoặc verdict ý đó không COVERED; nêu riêng hai tiêu chí), và tỷ lệ báo động giả trên bản "đầy đủ" (errors khác rỗng, ý bị báo MISSING); kèm bootstrap CI theo câu hỏi; ghi n (≤30 ý) và cảnh báo CI rộng.
- AC-29 (US-4): Given kết luận bộ cấu tạo, Then báo cáo ghi rõ: kiểm tra này chỉ cho biết LLM phát hiện được thay đổi so với reference_answer; nếu reference_answer sai thì phát hiện "đúng" vẫn phản ánh sai; không dùng làm bằng chứng reference_answer đúng.

### ~30 câu lệch (US-5)
- AC-30 (US-5): Given điểm hai provider, Then xuất `data/eval/review_list.csv` gồm đúng 30 mẫu (tham số `--top-n`, mặc định 30) xếp theo độ lệch giảm dần (tổng |chênh| qua các tiêu chí; hòa -> theo id), mỗi dòng có: id, question_id, loại câu, câu hỏi, điểm hai bên theo tiêu chí, lệch, verdict từng ý hai bên, errors hai bên, nhãn người (nếu có), claude_blind, cột trống "nhận xét người IT".
- AC-31 (US-5): Given danh sách, Then ưu tiên TECHNICAL có reference_answer (người IT rà reference_answer); báo cáo có bảng tóm tắt theo `question_id`: câu nào gom nhiều mẫu lệch, ý nào (index) hai bên bất đồng verdict nhiều nhất, kèm trích ý đó trong reference_answer. Câu hỏi không thuộc TECHNICAL (không có reference_answer) vẫn được xếp nhưng gắn nhãn "không có reference_answer".
- AC-32 (US-5): Given mỗi `question_id` TECHNICAL, Then CSV/mục riêng liệt kê theo ý: tỷ lệ hai bên bất đồng verdict, để người IT rà ở mức ý chứ không chỉ mức mẫu.

### Báo cáo trung thực (US-6)
- AC-33 (US-6): Given chạy xong, Then sinh `data/eval/report.md` (tiếng Việt) và CSV số liệu `data/eval/metrics_*.csv`; đầu báo cáo có khối "Giới hạn" gồm tối thiểu: chuẩn so sánh là 1 người không chuyên (không có độ đồng thuận người–người, nên không có trần để nói "tốt/kém"); claude_blind là LLM, không độc lập với hội đồng LLM (cùng kiểu thiên lệch); hội đồng 2 provider khớp nhau không chứng minh đúng; không phải đúng theo chuyên gia; gold tổng hợp; n nhỏ; một lần chạy; ngày tháng, model, PROMPT_VERSION/RUBRIC_VERSION.
- AC-34 (US-6): Given báo cáo, Then không chứa các cụm khẳng định kiểu "đúng theo chuyên gia", "độ chính xác X%" không kèm định nghĩa; có test quét báo cáo mẫu tìm cụm cấm (danh sách trong cấu hình) và mọi số liệu đi kèm n và CI.
- AC-35 (US-6): Given CSV/báo cáo, Then ghi bằng UTF-8 có BOM cho CSV (mở được trong Excel với tiếng Việt), báo cáo UTF-8.

### Không đụng production, kiểm thử
- AC-36 (US-6): Given thay đổi của task, Then chỉ thêm tệp dưới `scripts/eval/` (+ đầu ra dưới `data/eval/`, `.gitignore` cho cache); `git diff` không chạm `backend/`, `docs/api/`, `scripts/gold/` (chỉ import).
- AC-37 (US-6): Given test của bộ đo, Then chạy được không cần mạng và không cần khóa (provider giả/fake HTTP): phủ AC-2, 6, 10, 11, 14, 21, 26, 28, 30; có test cho bootstrap CI (dữ liệu hợp lệ hóa biết trước: tất cả khớp -> CI suy biến, có seed -> lặp lại) và precision/recall (ví dụ tay).

## Yêu cầu phi chức năng
- Tái lập: seed cố định, cache; bảo mật khóa (AC-3, AC-15); i18n: UTF-8, NFC khi so quote; chạy được trên Windows (đường dẫn, console UTF-8).
- Hiệu năng: gọi tuần tự hoặc song song nhẹ (mặc định concurrency thấp, cấu hình được) để tránh 429; không có mục tiêu thời gian cứng.
- Chi phí: ước lượng ở AC-1, chưa xác minh bảng giá/hạn mức.

## Giả định
(a) Đã xác nhận (Giang, 2026-12-04):
- Hội đồng chỉ Gemini + Groq, không chạy Claude mới; claude_blind chỉ để so sánh.
- Có bước chạy thử ~5 mẫu và cờ `--max-calls`.
- Không đổi code production; giữ kiến trúc (LLM chấm tiêu chí, server tính điểm, quote bắt buộc).
- Gold tổng hợp, không có dữ liệu cá nhân.

(b) Chưa xác nhận (tôi đề xuất; sửa ở đâu ghi cuối dòng):
- G1: Mã ở `scripts/eval/`, đầu ra ở `data/eval/` (report.md, metrics_*.csv, review_list.csv, synthetic/), cache ở `data/eval/cache/` (git-ignore). Sửa: tham số `--out-dir`/file cấu hình.
- G2: Port đúng bản đang có trong working tree (prompt-v3 / rubric-v1.0, có file chưa commit) chứ không phải bản commit. Sửa: chỉ ở file hằng port.
- G3: Bootstrap 2000 lần, CI 95% percentile, lấy lại mẫu theo `question_id`; seed 20261204. Sửa: tham số CLI.
- G4: Điểm hội đồng = trung bình hai provider làm tròn HALF_UP theo tiêu chí. Sửa: tham số CLI/file cấu hình.
- G5: Retry hạ tầng tối đa 3 lần, backoff 2s/4s/8s, timeout 60s, concurrency 2. Sửa: file cấu hình `scripts/eval/config.json`.
- G6: Đơn giá token (nếu có) do người dùng điền vào file cấu hình; không có thì chỉ báo token. Chỉ người sửa file cấu hình, không có màn hình admin.
- G7: Model đã dùng = giá trị `.env`/`application.yml` hiện tại (Gemini `gemini-3.8-flash`, Groq `openai/gpt-oss-120b`, check-model theo yml) — chưa xác minh model còn tồn tại/hỗ trợ responseSchema.
- G8: Provider kiểm lỗi kiến thức: Gemini dùng detector Gemini (thinkingLevel minimal nếu model hỗ trợ), Groq dùng detector Groq; mỗi bên một bộ để so riêng.
- G9: "Lệch" giữa hai bên đo bằng tổng |chênh điểm tiêu chí|; ưu tiên TECHNICAL nếu hòa.
- G10: Giá trị cấu hình thay đổi theo cửa hàng/khách không áp dụng (công cụ nội bộ); không cần AC "chủ sửa không cần lập trình viên" ngoài file cấu hình/JSON swaps.

## Mặc định áp dụng
| Mã | Mặc định | Hệ quả | Gõ để sửa |
|---|---|---|---|
| D1 | Đầu ra ở `data/eval/`, mã ở `scripts/eval/` (G1) | Báo cáo tách khỏi mã; cache không commit | `D1: để đầu ra trong scripts/eval/out` |
| D2 | Pilot 5 mẫu: 4 TECHNICAL (đa dạng question_id) + 1 loại khác, seed cố định | Ước lượng token có cả bước kiểm lỗi | `D2: pilot N mẫu ngẫu nhiên` |
| D3 | Bootstrap theo cụm question_id (AC-21) | CI rộng hơn nhưng trung thực hơn | `D3: bootstrap theo từng mẫu` |
| D4 | Mỗi provider một lần chạy, `--repeat 1` | Không đo độ lặp lại, ghi rõ | `D4: repeat 3` |
| D5 | Transcript tổng hợp ghép tự động từ ý gốc (câu nói đơn giản), cho phép file override viết tay | Bản đầy đủ sát reference_answer hơn lời người nói thật nên recall dễ cao ảo, báo cáo ghi giới hạn | `D5: người viết tay các transcript tổng hợp` |
| D6 | Hoán đổi bằng danh sách `swaps.json` viết tay, ý không có mục thì bỏ qua | Số ý kiểm được có thể < 30 | `D6: dùng LLM sinh hoán đổi` |
| D7 | Chỉ nhân bản ý chắc chắn thay được (ví dụ A<->CNAME), không tự đoán khái niệm lạ | Độ phủ thấp nhưng nhãn tin cậy | `D7: hoán đổi rộng hơn` |
| D8 | Lỗi INVALID/ERROR giữ làm mẫu thiếu và đếm; chỉ số tính trên mẫu hợp lệ, nêu n | Không thiên lệch im lặng | `D8: coi INVALID là điểm thấp nhất` |

## Câu hỏi mở
(không có câu hỏi BLOCKING; các câu dưới đây đã có mặc định và chỉ cần gật/đổi)

### Q1
- **ID**: Q1
- **Vị trí**: explore.md dòng 30; PromptBuilder/RubricConfig đang `M` trong git
- **Bối cảnh**: Docs nhắc rubric-v1.1 nhưng code ghi rubric-v1.0 (RubricConfig.java:18); prompt-v3 chưa commit. Bộ đo phải port một bản cụ thể.
- **Phương án**: A) port bản working tree (v3/v1.0), ghi version vào báo cáo · rẻ, đảo ngược được; B) chờ chốt bản rồi port · chậm; C) port theo docs v1.1 · có thể lệch code
- **Đề xuất**: A — **Lý do**: số liệu phải khớp code đang chạy; AC-7/8 phát hiện lệch về sau.
- **Nếu chọn sai**: số đo mô tả bản không phát hành; chạy lại từ cache bị mất hiệu lực (khóa cache có hash prompt), cần gọi lại API.
- **Mức chặn**: không
- **Thuật ngữ**: working tree = bản mã hiện có trên đĩa kể cả phần chưa commit.

### Q2
- **ID**: Q2
- **Vị trí**: AC-1, AC-2; explore.md dòng 40
- **Bối cảnh**: Hạn mức/giá Gemini và Groq chưa xác minh; có thể chạm 429 giữa chừng. Bộ đo cần số `--max-calls` mặc định.
- **Phương án**: A) mặc định bắt buộc truyền `--max-calls` cho chạy đầy đủ (không có giá trị mặc định) · an toàn; B) mặc định = ước lượng từ pilot x 1.5 · tiện nhưng phụ thuộc pilot
- **Đề xuất**: A — **Lý do**: buộc người chạy nhìn kết quả pilot trước.
- **Nếu chọn sai**: B có thể vượt quota nếu ước lượng pilot lệch; chỉ tốn thêm lượt gọi.
- **Mức chặn**: không
- **Thuật ngữ**: pilot = chạy thử ~5 mẫu.

### Q3
- **ID**: Q3
- **Vị trí**: AC-25..28
- **Bối cảnh**: Transcript tổng hợp do máy ghép từ reference_answer sẽ rất "sạch", khác lời người thật. Ai viết?
- **Phương án**: A) ghép tự động + cho phép override (D5) · nhanh, kết quả dễ lạc quan; B) người viết tay 30+ transcript · chậm, sát thực tế hơn
- **Đề xuất**: A — **Lý do**: giai đoạn đầu cần có số; báo cáo nêu giới hạn; B làm sau nếu số quá đẹp.
- **Nếu chọn sai**: recall bị thổi phồng; sửa bằng file override, không phải chạy lại mọi thứ khác.
- **Mức chặn**: không
- **Thuật ngữ**: override = file thay transcript tổng hợp bằng bản viết tay.

## Tự phản biện
- R1: Port Python lệch Java mà không ai biết (đổi nội dung prompt không tăng version). Xử lý: hash system prompt + `--check-sync` (AC-8, 9) + test ví dụ cố định (AC-6); báo cáo ghi giới hạn phát hiện.
- R2: Số đo đẹp bị đọc thành "hệ thống đúng". Xử lý: khối Giới hạn bắt buộc, CI theo cụm câu hỏi, cấm cụm khẳng định (AC-21, 33, 34); chuẩn so sánh là 1 người không chuyên và claude_blind (LLM) không độc lập với hội đồng.
- R3: Bộ cấu tạo (≤30 ý, transcript máy ghép) cho precision/recall thổi phồng hoặc rất rộng CI; Groq json_object sai schema nhiều làm lệch so sánh. Xử lý: D5/D6 ghi giới hạn, AC-24 báo tỷ lệ INVALID, D8 chỉ tính mẫu hợp lệ kèm n.

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
Chưa tra (không cần cho phạm vi này; còn lại chưa xác minh: bảng giá/hạn mức Gemini và Groq, model có hỗ trợ responseSchema).

## Chưa xác minh
- Lessons-learned của module chưa đọc do trần tool-use; LlmResultValidator dòng 1-40, GroqKnowledgeErrorDetector, test Java hiện có làm nguồn ví dụ cố định cho AC-6.
