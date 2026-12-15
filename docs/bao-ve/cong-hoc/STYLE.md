# Quy cách viết bài cho cổng học tập (bản rút gọn)

Nguồn: `specs/20261215-cong-hoc-tap-bao-ve/design.md` mục 4. Bài mẫu đã qua kiểm tự động: `content/B4.md`, `content/B5.md`. Người đọc là Giang: sinh viên, không đọc được từng dòng code, bị thầy hỏi bằng ví dụ. Người dùng đã chê tài liệu trước là "máy móc, ngắn gọn, sơ sài", nên viết như một BA giải thích cho khách hàng thông minh.

## Mạch bài (mềm, không đánh số cứng, độ dài theo nội dung)

1. **Câu thầy hỏi** (thật hoặc sát thật) mở bài.
2. **Ví dụ thật** từ dự án: số, ca, PR, file cụ thể; trình bày Đề, Phép tính từng bước, Kết quả, Đối chiếu test thật.
3. **Giải thích từ gốc**: lý thuyết xuất phát từ ví dụ, có nguồn chuẩn.
4. **Mở nguồn** bằng trích dẫn (`src`, `doc`, `pdf`, `doccode`) và **đọc code đời thường**.
5. **Test thật**: kể một test từng dòng (đầu vào, mong đợi, vì sao bắt được lỗi).
6. **Phản biện**: thầy vặn lại thế nào, đáp ra sao, điểm yếu thừa nhận.
7. **Tự kiểm**: câu hỏi, đáp án trong `<details>`; mỗi bài ≥5 câu, ≥2 câu "cho số, tính kết quả".
8. Cuối bài: **Nguồn lý thuyết** và **Chưa kiểm**.

Bài rút gọn vẫn đủ các bước, mỗi bước ngắn. Front-matter: `ma`, `tieu_de`, `thu_tu`.

## Giọng

* Nói **vì sao** trước **là gì**; ví dụ cụ thể trước định nghĩa; một đoạn một ý; ngôi "em/chúng ta".
* Hình ảnh đời thường chính xác (ví dụ: câu trích như dấu vân tay; `BigDecimal` như tính tiền bằng giấy bút).
* Giải nghĩa thuật ngữ và từ khoá code (`if`, `stream`, `BigDecimal`, HALF_UP) bằng lời ở **lần đầu**; tên hàm chỉ sau khi giải nghĩa.
* Thừa nhận chỗ chưa làm hoặc chưa kiểm, ghi thẳng kèm lý do.

### Ví dụ 1: định nghĩa

**XẤU (máy móc):** "Hạ bậc trích dẫn: nếu câu trích không có trong văn bản thì điểm bị giảm. Hàm `validate` kiểm tra bằng `contains`. Kết quả true/false. Xem file QuoteValidator.java."
Lỗi: định nghĩa trần không số, không nói vì sao, tên hàm trước khi giải nghĩa, không hình ảnh, người đọc không tự nói lại được.

**TỐT (từ B4):** mở bằng câu thầy hỏi "AI chấm 4 điểm, dựa vào câu nào?", rồi: "Ứng viên chỉ nói chuyện trễ tiến độ. AI chấm DEPTH 4 và trích 'chúng tôi đã tăng doanh thu gấp ba'. Quy tắc giống thám tử: trích dẫn như dấu vân tay, đem đối chiếu hiện trường (bản gỡ băng); không thấy thì coi như chưa chứng minh. Điểm 4 tụt xuống 2." Kèm bảng Đề, Phép tính, Kết quả và test `quoteBiaBiHaVeHaiVaGanCo`.

### Ví dụ 2: đọc code

**XẤU:** "Dòng 92-93: đếm các mảnh khớp rồi kiểm `valid * 2 > counted.size()`."
**TỐT (từ B4):** "Nó làm gì: đếm số mảnh nằm trong bản gỡ băng rồi kết luận hợp lệ khi số khớp nhân đôi lớn hơn tổng. Vì sao: nhân đôi là cách viết 'quá nửa' bằng số nguyên; đúng một nửa thì không lớn hơn nên không hợp lệ. Ví dụ vào-ra: 3 mảnh, 2 khớp: 4 > 3 hợp lệ; 2 mảnh, 1 khớp: 2 > 2 sai, không hợp lệ."

### Ví dụ 3: ca biên

**XẤU:** "Làm tròn HALF_UP."
**TỐT (từ B5):** "5 ý đủ, 3 ý bỏ sót trên 8 ý: 5/8 = 0,625; × 4 = 2,5. HALF_UP (nửa thì lên) cho 3, điểm 4; HALF_EVEN (nửa về số chẵn) cho 2, điểm 3, ứng viên thiệt 8,75 điểm trên 100. Ca 3,5 thì cả hai cùng ra 4, nên không dùng ca đó để chứng minh."

## Khối đọc code (`doccode`)

Cú pháp: `:::doccode <path> <L1>-<L2>`, các cụm `@@ a-b`, mỗi cụm đủ 3 nhãn trên **một dòng riêng** `Nó làm gì:`, `Vì sao:`, `Ví dụ vào-ra:` (không rỗng). Cụm ≤12 dòng, không chồng nhau, nằm trong đoạn; khối ≤40 dòng. Code do script lấy từ nguồn, tác giả không gõ lại. Nhãn nói bằng lời thường kèm số hoặc chuỗi cụ thể.

Các cú pháp khác: `[[src path:L1-L2 hl="..."]]` (`hl` phải nằm trong đoạn; tránh dấu backtick trong `hl`), `[[doc path:L1-L2]]`, `[[pdf path p=N q="..."]]`, `![[img path "chú thích"]]`. Chạy kiểm: `C:\Users\Admin\anaconda3\python scripts\hoc\build.py --only <mã> --check --out <thư mục riêng>`.

## Ví dụ số

* Từng bước một dòng; số lấy từ test thật hoặc mã nguồn là sự thật, kèm `src` tới dòng có số đó.
* Ví dụ tự đặt ghi rõ "minh hoạ"; B4 và B5 phải tự tính lại và đối chiếu test thật.

## Nguồn lý thuyết

Chỉ từ tài liệu gốc trong repo (`docs/hoc-bu/`, `docs/business/Rubric_Cham_Diem.md`, `docs/bao-ve/doc-hieu-code.md`) hoặc web (≤3 lượt mỗi gói việc, ghi URL và ngày vào mục "Nguồn lý thuyết"). Cấm viết lý thuyết theo trí nhớ; chưa tra được thì ghi `Chưa kiểm`.

## Cấm

Số liệu không nguồn; suy đoán như sự thật; bí mật (mật khẩu demo, khoá API, token, `.env`); chép nguyên cả file; dữ liệu người dùng thật; nhắc "AI viết" ngoài B10 và B12.

## Phép thử trước khi giao

Đọc lại như người chưa đọc nguồn: trả lời được "cho ví dụ cụ thể?" và "vì sao?" cho 3 khái niệm chính của bài. Mơ hồ thì viết lại.
