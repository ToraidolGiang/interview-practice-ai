# Thiết kế ablation 4 cấu hình (PLAN A3, AC-17, issue #57)

Nguồn 4 cấu hình: AC-17 (chấm thẳng, + đối chiếu ý, + quote, + kiểm lỗi) và PLAN.md A3. Tích lũy: mỗi cấu hình thêm một bước vào cấu hình trước.

| Cấu hình (`--ablation`) | Bước xử lý sau lượt chấm | Lượt gọi/mẫu |
|---|---|---|
| `direct` chấm thẳng | điểm tiêu chí đúng như LLM trả (CORRECTNESS do LLM tự chấm); bỏ `points` | 1 (đọc cache) |
| `points` + đối chiếu ý | CORRECTNESS tính lại từ verdict từng ý (`apply_correctness`), chưa kiểm quote | 1 (cache) |
| `quote` + quote | hạ bậc ý và tiêu chí có quote không nằm trong transcript; quá nửa quote sai là INVALID, thử lại 1 lần | 1 (cache) |
| `check` + kiểm lỗi | thêm lượt kiểm lỗi kiến thức (chỉ TECHNICAL có ý), lỗi có căn cứ trừ điểm = luồng backend đầy đủ | 1 + 1 nếu TECHNICAL có ý |

## Quyết định thiết kế
- Cả 4 cấu hình dùng CÙNG prompt và khóa cache của lượt chấm; chỉ khác bước xử lý sau. Nên chạy `check` một lần thì 3 cấu hình còn lại đọc cache: tổng lượt HTTP mới của ablation = một lần chạy thường, không nhân 4.
- Hệ quả (giới hạn, phải ghi vào báo cáo): ở `direct`, LLM vẫn thấy danh sách ý tham chiếu trong prompt (chỉ bỏ việc dùng `points` để tính lại điểm). Đây không phải "LLM chưa từng thấy đáp án tham chiếu". Muốn thế cần prompt khác, tức lượt gọi mới.
- Cổng cấu hình: `--ablation` của lệnh `run` (không sửa thư mục `port/`, `check-sync` không đổi). Java chỉ có `ai.check.enabled` (kiểm lỗi); `GoldSetRunner.java` không đổi, vì thêm công tắc ở Java phải sửa `LlmScorer`, ngoài phạm vi.
- Kết quả cấu hình khác `check` ghi vào `<out-dir>/ablation/<cấu hình>/{results,state.json}`; cache dùng chung `<out-dir>/cache`. `check`/không đặt cờ ghi như cũ vào `<out-dir>/results`.

## Chọn tập con theo quota
- `--subset N`: N mẫu tất định (seed = `bootstrap.seed` của config), phân tầng vòng tròn theo `question_type`, giữ thứ tự gốc; cùng N thì cùng tập ở mọi cấu hình và mọi lần chạy lại. Không đi chung `--limit`.
- Lệnh in cận trên lượt HTTP mới khi cache trống: `mẫu + số mẫu TECHNICAL có ý`, nhân số provider và `--repeat`. `--max-calls` vẫn bắt buộc và là trần thật.
- Chọn N: N <= (quota Groq còn lại trong ngày) / (cận trên mỗi mẫu, tối đa 2). Mẫu đã có cache không tốn lượt. Dưới `small_n` (30) báo cáo gắn cờ mẫu nhỏ; ghi cỡ mẫu theo AC-17.

## Lệnh
```
PYTHONUTF8=1 python scripts/eval/cli.py run --providers groq --subset 30 --ablation all --max-calls 80
PYTHONUTF8=1 python scripts/eval/cli.py run --providers groq --subset 30 --ablation direct --max-calls 0   # chỉ đọc cache
```
Bảng so sánh số liệu (so các `ablation/<cfg>/results`) thuộc T33, chưa làm ở đây.
