# scripts/eval: bộ đo hội đồng LLM (Gemini + Groq)

## Mục đích
Đo mức khớp giữa điểm do hội đồng LLM (Gemini + Groq, dùng lại logic chấm của backend) chấm với chuẩn so sánh trong `scripts/gold` / `data/gold`, theo từng ý của đáp án tham chiếu. Sinh `report.md` (tiếng Việt) và CSV để người rà các câu lệch. Công cụ chạy ngoài backend, không sửa backend.

## Cảnh báo giới hạn (đọc trước khi dùng kết quả)
- Kết quả chỉ nói về mức khớp với người không chuyên và giữa các LLM trong hội đồng. KHÔNG phải "đúng theo chuyên gia".
- Chuẩn so sánh gồm 1 người chấm (không có độ đồng thuận người-người nên không có trần để nói tốt/kém) và `claude_blind` là LLM, không độc lập với hội đồng LLM (cùng kiểu thiên lệch).
- Hai provider khớp nhau không chứng minh là đúng.
- Mẫu nhỏ, gold tổng hợp, mỗi báo cáo là một lần chạy; transcript do máy ghép.
- Bản port Python của logic Java có thể lệch Java. `check-sync` chỉ so băm file với `SOURCE_PIN.md`, không chứng minh hành vi giống nhau.
- Hạn mức và giá của provider chưa được xác minh (`prices` rỗng, hầu hết `limits` là null); ước lượng chi phí chỉ là gợi ý.

## Chạy test (không mạng, không khóa)
Từ gốc repo (chỉ khi chạy unittest mới dùng `-I`):
```
python -I -m unittest discover -s scripts/eval/tests -t scripts/eval
```

## Chạy thật (gọi API, tốn hạn mức): đúng thứ tự
Chạy CLI từ gốc repo dạng `python scripts/eval/cli.py ...` (KHÔNG dùng `-I`).

1. Kiểm khóa trong `.env` (hoặc môi trường): có `GEMINI_API_KEY` và `GROQ_API_KEY`. Chỉ kiểm tên biến, không in/ghi giá trị. Thiếu khóa của provider nào thì dừng trước khi gọi API.
2. `python scripts/eval/cli.py check-sync`: so bản port với `SOURCE_PIN.md`. Lệch (mã 3) thì dừng; chỉ dùng `--allow-stale-port` khi chấp nhận rủi ro (có cảnh báo).
3. `python scripts/eval/cli.py pilot`: chạy mẫu nhỏ, đo lượt gọi/token, ngoại suy và gợi ý số `N`.
4. `python scripts/eval/cli.py run --max-calls N`: `N` lấy từ gợi ý của pilot. `--max-calls` bắt buộc, thiếu thì lỗi mã 2. Tùy chọn: `--providers`, `--limit`, `--repeat`, `--refresh`, `--out-dir`, `--config`.
5. `python scripts/eval/cli.py synth` rồi `python scripts/eval/cli.py run --input data/eval/synthetic/synthetic.jsonl --max-calls N` (thay đường dẫn bằng `<out>/synthetic/synthetic.jsonl` nếu đổi `--out-dir`). `synth` không gọi API; có thể dùng `--override` và `--swaps`.
6. `python scripts/eval/cli.py report`: sinh `report.md` và CSV từ kết quả đã có, không gọi API.

## Mã thoát
- 0: thành công. Lưu ý: 0 không có nghĩa mọi mẫu chấm thành công; mẫu ERROR vẫn có thể có. `run` in cảnh báo ra stderr và ghi `has_errors`/`error_counts` vào `state.json`; ERROR không vào cache nên chạy lại `run` sẽ thử lại các mẫu đó.
- 2: lỗi dùng/đầu vào (thiếu `--max-calls`, thiếu khóa, cấu hình/tệp sai).
- 3: bản port lệch so với `SOURCE_PIN.md` (`check-sync`, và chặn `pilot`/`run` trừ khi có `--allow-stale-port`).
- 4: chưa hoàn tất (hết `--max-calls`, hoặc chạm hạn mức ngày). Chạy lại cùng lệnh để tiếp tục: lượt đã xong được lấy từ cache.

## Cấu hình `config.json`
Giang sửa tay.
- `retry`, `backoff_seconds`, `timeout_seconds` (60), `concurrency`, `bootstrap` (n, seed), `pilot`, `small_n`, `review_top_n`, `forbidden_phrases`, `prices` (rỗng, chưa xác minh).
- `limits.groq`: `tokens_per_minute` 8000 (lấy từ header phản hồi), `requests_per_minute` null (chưa xác minh), `concurrency` 1.
- `limits.gemini`: `tokens_per_minute` và `requests_per_minute` null (chưa xác minh), `concurrency` 1, `timeout_seconds` 120.
- `limits_common`: ước lượng token, `retry_after_cap_seconds`, `daily_patterns`. Pacing theo hạn mức phút để tránh 429. Gặp hạn mức ngày (khớp `daily_patterns`) thì dừng với mã 4; chạy lại sau để resume bằng cache.

## Model Gemini
Ghi đè cho từng lần chạy bằng biến môi trường `GEMINI_LLM_MODEL` (chấm) và `GEMINI_CHECK_MODEL` (kiểm lỗi kiến thức). Báo cáo ghi model đã dùng. Ảnh chụp một thời điểm: ngày 2026-12-04 hai model mặc định `gemini-3.8-flash` và `gemini-3-flash-preview` trả 503; không suy ra tình trạng hiện tại.

## Quy ước chỉ số ý
`points[].index` đếm từ 1; `point_index` và `swaps` đếm từ 0.

## Cấu trúc đầu ra `data/eval/`
- `cache/` và `state.json`: bị git-ignore (`data/eval/.gitignore`), tạo tự động. KHÔNG commit `data/eval/cache`.
- `results/<provider>.jsonl`: kết quả từng lượt.
- `report.md`: báo cáo tiếng Việt (UTF-8), đầu báo cáo có khối "Giới hạn".
- CSV (UTF-8 BOM, mở được trong Excel): `metrics_agreement.csv`, `metrics_synthetic.csv`, `review_list.csv`, `review_by_question.csv`, `review_by_point.csv`, `review_excluded.csv`.
- `synthetic/`: bộ kiểm thử cấu tạo do `synth` sinh.

## Khóa API
Không bao giờ ghi vào log, cache, báo cáo, CSV.

## Ablation 4 cấu hình (AC-17)
`run --ablation {direct,points,quote,check,all}` chọn mức xử lý: chấm thẳng, + đối chiếu ý, + quote, + kiểm lỗi (`check` = chạy đầy đủ). `--subset N` chọn tập con tất định theo loại câu. Kết quả cấu hình khác `check` vào `<out-dir>/ablation/<cấu hình>/`; cache dùng chung nên `all` chỉ tốn lượt HTTP của một lần chạy. Chi tiết: `specs/20261204-bo-do-hoi-dong-llm/design-ablation.md`.
