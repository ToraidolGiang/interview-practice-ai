# Đọc hiểu code chấm điểm (T40, AC-22)

Hai bài đọc hiểu phần Giang phụ trách: **hạ bậc khi trích dẫn không có trong transcript** và **làm tròn điểm CORRECTNESS**.
Mọi `file:dòng` lấy từ `main` tại commit `3fbaeda`. Nguồn: đọc trực tiếp mã và test hiện có; các ví dụ số tự tính tay,
mục "Chưa chạy thử" ghi rõ điều chưa kiểm.

Phần của người còn lại (Tuấn Anh) ghi vào cuối file, mục "Phần của Tuấn Anh".

## Luồng chung (cả hai bài)

`ScoringPipeline.scoreTranscript` (`ScoringPipeline.java:120`) gọi theo thứ tự:

1. `llmScorer.score` (`LlmScorer.java:41`) → `scoreOnce` (`:51`):
   `checkPoints` (`:54`, hạ bậc từng ý) → `applyCorrectness` (`:55`, tính CORRECTNESS) → `quoteValidator.check` (`:56`, hạ bậc từng tiêu chí) → ném `INVALID_RESULT` nếu quá nửa tiêu chí bị hạ (`:57`).
2. `llmScorer.keepSupported` (`:68`): bỏ lỗi kiến thức có trích dẫn không nằm trong transcript.
3. `llmScorer.penalize` (`:82`): tính lại CORRECTNESS có trừ lỗi.
4. `ScoreCalculator.calculate` (`ScoreCalculator.java`): gộp tiêu chí thành tổng điểm, làm tròn 1 chữ số.

## Bài 1. Hạ bậc quote

**Quy tắc**: LLM chấm tiêu chí ≥ 3 điểm phải kèm trích dẫn có thật trong transcript; không có thì bị hạ về 2 và gắn `quoteInvalid`.
Điểm 1–2 không cần trích dẫn nên giữ nguyên (`QuoteValidator.java:24-25`, `:53-65`).

Có **hai nơi** hạ bậc, dễ nhầm:

| Nơi | Đối tượng | Hạ thành |
|---|---|---|
| `LlmScorer.checkPoints` (`:92`) | từng **ý** của đáp án tham chiếu, chỉ ý được khen (COVERED/PARTIAL) mà quote không có | COVERED → PARTIAL → MISSING (một bậc) |
| `QuoteValidator.check` (`:53`) | từng **tiêu chí** (RELEVANCE, STRUCTURE, DEPTH, CORRECTNESS) điểm ≥ 3 | về đúng 2 điểm |

**Cách so khớp** (`QuoteValidator.java:74-94`, `:100`):
- Chuẩn hoá hai phía: NFC, chữ thường, mọi ký tự không phải chữ/số thành một khoảng trắng; sau đó kiểm chuỗi con.
- Quote có thể ghép nhiều đoạn bằng "..." hoặc "…": tách thành mảnh, bỏ mảnh dưới 3 từ (trừ khi mọi mảnh đều ngắn).
- Hợp lệ khi **quá nửa** số mảnh còn lại là chuỗi con (`valid * 2 > counted.size()`, `:93`). Đúng một nửa là không hợp lệ.
- Quote null hoặc rỗng sau chuẩn hoá luôn không hợp lệ (chuỗi rỗng là chuỗi con của mọi chuỗi).

**Ngưỡng huỷ kết quả**: `moreThanHalfInvalid` (`:43`) là `invalidCount * 2 > criteria.size()`. Loại TECHNICAL có 4 tiêu chí:
2 bị hạ thì chưa huỷ (4 > 4 sai), 3 bị hạ thì ném `INVALID_RESULT` (6 > 4). Chỉ đếm tiêu chí, **không đếm ý** bị hạ ở `checkPoints`.

**Ví dụ tay**
1. DEPTH = 4, quote "tôi dùng Redis để cache" mà transcript không có → DEPTH = 2, `quoteInvalid = true`.
2. DEPTH = 2, quote bịa → giữ 2, không đánh dấu (điểm < 3).
3. Quote "a b c ... x y": mảnh "x y" (2 từ) bị bỏ, còn lại mảnh "a b c"; hợp lệ khi "a b c" có trong transcript.
4. Quote "a b c ... d e f" mà chỉ một mảnh có trong transcript: 1·2 > 2 sai → không hợp lệ.

**Câu tự kiểm**
- Vì sao điểm 1–2 không cần quote? (Đáp: không khen điều gì nên không cần bằng chứng; hạ xuống 2 là mức "chưa chứng minh được".)
- Vì sao hạ về 2 mà không về 1? (Đáp: quy tắc nằm ở `docs/business/Rubric_Cham_Diem.md` mục 6, quy tắc 2 (dòng 197): "hạ xuống 2 và gắn cờ `quoteInvalid`". Lý do thiết kế không được ghi trong tài liệu đó; muốn trả lời câu "vì sao" khi bảo vệ cần hỏi người viết rubric, đừng tự bịa.)
- Quote đúng một nửa số mảnh hợp lệ thì sao? (Đáp: không hợp lệ.)

Test liên quan: `service/scoring/QuoteValidatorTest`, `service/ai/LlmScorerTest` (chưa đọc nội dung hai file này).

## Bài 2. Làm tròn điểm CORRECTNESS

**Công thức** (`CorrectnessCalculator.java:30-50`), n là số ý:

```
sum      = Σ(COVERED +1, PARTIAL +0,5, INCORRECT −0,5, MISSING 0) − 0,5 × số lỗi kiến thức
coverage = max(0, sum / n)            làm tròn 10 chữ số, HALF_UP
điểm     = 1 + làm tròn HALF_UP(4 × coverage)       → nguyên 1..5
```

- `HALF_UP`: phần .5 luôn làm tròn **lên** (khác `HALF_EVEN` của Java mặc định cho `Math.rint`).
- Dùng `BigDecimal` nên 0,625 × 4 đúng bằng 2,5, không bị lệch nhị phân như `double`.
- Chặn dưới 0 trước khi nhân: nhiều lỗi cũng không xuống dưới 1 điểm.
- Nêu sai (INCORRECT −0,5) bị trừ nặng hơn bỏ sót (MISSING 0).

**Ví dụ tay** (đã đối chiếu với test `CorrectnessCalculatorTest`, trừ ví dụ 3 và 4 là tự tính thêm)
1. 3 COVERED + 1 PARTIAL trên 4 ý: 3,5/4 = 0,875; ×4 = 3,5 → 4; điểm **5** (test `moiLoiKienThucTruNuaY`).
2. 4 COVERED, 2 lỗi kiến thức: 3/4 = 0,75; ×4 = 3 → điểm **4**.
3. 8 ý, 5 COVERED + 3 MISSING: 5/8 = 0,625; ×4 = 2,5 → làm tròn lên 3 → điểm **4**. Nếu dùng HALF_EVEN sẽ ra 2 → điểm 3: đây là ca phân biệt hai cách làm tròn.
4. 1 ý COVERED, 5 lỗi: sum = 1 − 2,5 = −1,5 → coverage chặn về 0 → điểm **1**.

**Câu tự kiểm**
- Vì sao quy về nguyên 1–5? (Đáp: để công thức tổng điểm `Σ w·(s−1)/4` ở `ScoreCalculator.java:67-69` giữ nguyên cho mọi tiêu chí.)
- Điểm CORRECTNESS lấy quote ở đâu? (Đáp: `applyCorrectness`, `LlmScorer.java:107`: quote hợp lệ đầu tiên của một ý COVERED/PARTIAL, nếu không có thì null.)
- Khi không có ý đối chiếu (câu không phải TECHNICAL hoặc thiếu đáp án)? (Đáp: `applyCorrectness` trả nguyên điểm LLM; `penalize` cũng giữ nguyên, `LlmScorer.java:83`.)

## Tình huống biên giữa hai bài: đã chạy thử, là lỗi thật, đã sửa

`penalize` (`LlmScorer.java:82-88`) gọi lại `applyCorrectness`, tạo `CriterionScore` mới với `quoteInvalid = false`
và **không chạy lại** `quoteValidator.check`. Chuỗi sự kiện:

1. Mọi ý được khen đều có quote không có trong transcript → `checkPoints` hạ hết COVERED về PARTIAL (`quoteInvalid`).
2. `applyCorrectness` không tìm được quote hợp lệ nào → quote null. Ví dụ 10 ý đều PARTIAL: sum 5, coverage 0,5, điểm 3.
3. `quoteValidator.check` thấy điểm 3 mà quote null → hạ về 2, `quoteInvalid = true` (đúng ý đồ).
4. Lượt kiểm lỗi tìm 1 lỗi hợp lệ → `penalize` tính lại: sum 4,5/10 = 0,45; ×4 = 1,8 → 2; điểm **3**, quote null, `quoteInvalid = false`.

**Kiểm chứng**: test `penalizeKhongDuocDuaCorrectnessLenTuBaDiemKhiKhongCoQuoteHopLe` (`LlmScorerTest`) dựng đúng chuỗi trên.
Trước khi sửa: fail với "CORRECTNESS 3 điểm, quote null" (17 test cũ vẫn qua). Sau khi sửa: `LlmScorerTest` 18/18,
`QuoteValidatorTest`, `CorrectnessCalculatorTest` qua.

**Cách sửa**: `applyCorrectness` tự hạ về 2 và gắn `quoteInvalid` khi không có quote hợp lệ mà điểm ≥ 3, dùng hằng
`QuoteValidator.MIN_SCORE_REQUIRING_QUOTE` / `DOWNGRADED_SCORE` (đổi thành `public`). Nhờ vậy cả `score` lẫn `penalize` đều giữ quy tắc.

**Chưa kiểm**: các test tích hợp (`EvaluationPipelineIntegrationTest`, `KnowledgeCheckPipelineTest`, `RescoreIntegrationTest`)
cần một Postgres thật (CI cấp sẵn; trên máy chạy bằng Docker), máy này chưa bật Docker nên chưa chạy; cần chạy trên CI hoặc sau khi bật Docker.

Câu hỏi bảo vệ gợi ý: "điều gì xảy ra nếu lượt kiểm lỗi làm điểm CORRECTNESS tăng lại mức đã bị hạ?".

## Phần của Tuấn Anh

(Để trống: Tuấn Anh ghi file và luồng phần mình theo #67.)
