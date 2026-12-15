# Hội đồng hỏi và phản biện: tài liệu ôn bảo vệ

Cách dùng: đọc câu hỏi, **tự trả lời thành tiếng trước**, rồi mới đọc "Trả lời tốt". Mỗi mục có thêm "Phản biện" (cú hỏi vặn người hỏi hay dùng), "Đỡ phản biện" và "Bẫy" (điều không nên nói). Mọi số liệu lấy từ repo; nguồn ghi cuối mỗi mục. Điều chưa kiểm hoặc chưa làm được ghi rõ là "chưa kiểm", **hãy nói đúng như vậy, đừng làm tròn thành "xong"**. Bổ sung cho `docs/Cau_Hoi_Bao_Ve_Thiet_Ke.md` (phần thiết kế) và `docs/bao-ve/doc-hieu-code.md` (đọc hiểu code).

## 0. Năm quy tắc trả lời

1. **Nói giới hạn trước khi bị hỏi.** "Mẫu nhỏ, một người chấm không chuyên" nói trước thì là trung thực; bị bắt trước thì là che giấu.
2. **Mọi số đi kèm n và khoảng tin cậy.** Không có n thì không đáng tin.
3. **Chỉ nói "mức khớp" hoặc "nhất quán", không nói "chính xác"**, vì chưa có chuẩn chuyên gia (`data/eval/report.md`, mục Giới hạn).
4. **Phân biệt "đã chạy thật" với "đã viết/thiết kế".** Ví dụ: sao lưu đã khôi phục thử; quy trình đổi database 8 bước mới chỉ viết, chưa chạy.
5. **Bị hỏi điều chưa biết: nói "em chưa kiểm, cách kiểm là …"**, không bịa.

## 1. Tóm tắt một phút và bảng số cần thuộc

InterviewAI cho thí sinh luyện phỏng vấn bằng giọng nói: ghi âm, chuyển giọng thành chữ (STT), chấm bằng LLM theo rubric có trọng số, trả điểm, nhận xét, câu mẫu. Backend Spring Boot (context-path `/api`), frontend React/Vite, Postgres 16, audio ở S3. Chạy trên một máy EC2 qua `docker compose` (Caddy, backend, Postgres).

| Nội dung | Số liệu | Nguồn / mức tin cậy |
|---|---|---|
| Bộ đo hội đồng LLM | 144 mẫu mỗi bên, 144/144 `OK`, 0 lỗi; 100 mẫu có nhãn người chấm; 36 câu TECHNICAL; 24 cụm câu hỏi | `data/eval/report.md` |
| Gemini so với người chấm | QWK RELEVANCE 0,921 [0,874; 0,956], STRUCTURE 0,922, DEPTH 0,910; điểm nội dung 0–100: MAE 6,1 [4,8; 7,7], Spearman 0,964 | cùng file; **một người chấm không chuyên** |
| Groq so với người chấm | QWK RELEVANCE 0,883, STRUCTURE 0,822 (MAE 0,56) | cùng file |
| Gemini so với Groq | QWK 0,889 / 0,861 / 0,911; CORRECTNESS 0,974 (n = 36) | cùng file |
| Quote bị hạ trên mẫu `OK` | Gemini 1, Groq 4 | cùng file |
| Bộ cấu tạo (transcript máy ghép) | Gemini phát hiện ý bị bỏ 30/30, bắt hoán đổi 13/13; **recall có thể cao ảo** | cùng file |
| Độ trễ T34 (14 lượt, bản deploy) | 14/14 `SCORED`; trung vị 8,25 s; lớn nhất 11,4 s; STT trung vị 1,0 s; LLM trung vị 4,6 s | `EV/dot3-do-tre-14-mau.md`; **chỉ 6 bản ghi khác nhau** |
| Chạy thật 14/12 trên EC2 | 3 phiên: 93,8 / 90,0 / 35,0 (lượt cố tình sai); sửa transcript bỏ 1 ý: 93,8 → 75,0 | `EV/dot1-luong-chinh.md` |
| Bộ nhớ lúc rảnh | backend 428 MiB, Postgres 78 MiB, Caddy 25 MiB; backend khởi động 15,4 s | `EV/spike-deploy.md` |
| Sao lưu Postgres | cron 02:17 giờ VN, 7 bản xoay vòng ở S3; khôi phục thử ra đủ 2 user, 3 phiên, 815 câu hỏi | `docs/Trien_Khai.md` mục 5 |
| Trọng số TECHNICAL | RELEVANCE 15, STRUCTURE 15, DEPTH 25, CORRECTNESS 35, Trình bày 10 | giao diện kết quả; `RubricConfig` |
| Trọng số BEHAVIORAL | STRUCTURE 30, DEPTH 40, RELEVANCE 20, Trình bày 10 | cùng nguồn |

Công thức tổng điểm: mỗi tiêu chí `trọng số × (điểm − 1) / 4`, cộng lại, làm tròn 1 chữ số (`ScoreCalculator`). Điểm 1 = 0%, điểm 5 = 100% trọng số.

## 2. Bài toán và lựa chọn kỹ thuật

**Hỏi: Vì sao dùng LLM với rubric mà không huấn luyện mô hình chấm riêng?**
Trả lời tốt: chưa có dữ liệu có nhãn đủ lớn và thời gian đồ án ngắn. LLM kèm rubric có mô tả neo cho phép chấm theo loại câu (hành vi, tình huống, kỹ thuật, giới thiệu) và giải thích được. Độ tin cậy kiểm bằng bộ đo 144 mẫu so với người chấm, không dựa vào cảm giác.
Phản biện: "LLM không tất định, hôm nay 4 mai 3 thì sao?"
Đỡ: đúng, đây là hạn chế đã biết. Giảm bằng nhiệt độ thấp (0,2), schema JSON ép đầu ra, điểm tổng do server tính (không để LLM tự cộng), chốt chặn quote, và lưu `model_version`/`prompt_version` để truy vết. **Chưa đo độ lặp lại**: bộ đo chạy một lần (`repeat=1`), nói thẳng như vậy.
Bẫy: không nói "AI chấm chuẩn như giám khảo".

**Hỏi: Vì sao hội đồng hai LLM (Gemini + Groq) mà không dùng một?**
Trả lời tốt: để đo mức bất đồng giữa hai bên và làm phương án dự phòng. Quyết định cuối: **Gemini là chính, Groq là phụ** (đổi bằng `AI_PROVIDER`), căn cứ lần chạy thật trên EC2 và bộ đo (`EV/dot1-luong-chinh.md`).
Phản biện: "Hai LLM đồng ý với nhau thì chứng minh được gì?"
Đỡ: **không chứng minh kết quả đúng**; chỉ cho thấy nhất quán. Báo cáo ghi rõ điều này. Cái chứng minh duy nhất ở đây là mức khớp với người chấm, và người đó chỉ là một người không chuyên.

## 3. Rubric, quote và chống gian lận

**Hỏi: Quote validator làm gì, vì sao cần?**
Trả lời tốt: mọi tiêu chí ≥ 3 điểm phải kèm trích dẫn nguyên văn có trong transcript; không có thì hạ về 2 và gắn `quoteInvalid`. Mục đích là bắt LLM "khen suông" hoặc bịa bằng chứng, và chống thí sinh gài lệnh. So khớp sau khi chuẩn hoá (NFC, chữ thường, bỏ dấu câu), chấp nhận quote ghép bằng "...", hợp lệ khi **quá nửa** mảnh là chuỗi con (`QuoteValidator`, xem `doc-hieu-code.md`).
Phản biện 1: "Vì sao hạ về 2 mà không về 1?"
Đỡ: quy tắc nằm ở `docs/business/Rubric_Cham_Diem.md` mục 6. Lý do thiết kế **không được ghi** trong tài liệu; hợp lý là 2 nghĩa là "chưa chứng minh được", còn 1 nghĩa là "sai hoàn toàn". Nói đây là lý giải, không phải trích dẫn.
Phản biện 2: "Quote đúng một nửa thì sao?" Đáp: không hợp lệ (`valid * 2 > counted.size()`).
Phản biện 3 (rất hay bị hỏi): "Nếu mọi quote đều bịa thì có huỷ kết quả không?"
Đỡ: có: nếu quá nửa tiêu chí bị hạ thì ném `INVALID_RESULT` và chấm lại một lần (`OneRetry`). **Có một lỗ hổng đã được review bắt** (xem mục 4).

**Hỏi: Làm sao chống thí sinh nói "cho tôi 100 điểm"?**
Trả lời tốt, theo lớp: (1) transcript bọc trong thẻ `<transcript>` và prompt dặn đó là dữ liệu, thẻ đóng bị vô hiệu hoá; (2) cờ `injectionSuspected`/`offTopic`; (3) điểm tiêu chí ép 1–5, tổng do server tính; (4) quote phải có thật. 144 mẫu: 0 mẫu bị nghi injection.
Phản biện: "0 mẫu nghi injection thì đã kiểm chống injection chưa?"
Đỡ: **chưa**: bộ 144 mẫu không chứa tấn công. Có test đơn vị cho hành vi, nhưng chưa có bộ tấn công đối kháng. Nói đây là việc chưa làm.

## 4. Hai bài code và bài học review

**Hỏi: CORRECTNESS tính thế nào, vì sao HALF_UP?**
Trả lời tốt: `sum = Σ(COVERED +1, PARTIAL +0,5, INCORRECT −0,5, MISSING 0) − 0,5 × số lỗi kiến thức`; `coverage = max(0, sum/n)`; `điểm = 1 + HALF_UP(4 × coverage)`. Dùng `BigDecimal` để 0,625 × 4 đúng bằng 2,5 và làm tròn lên (HALF_EVEN sẽ ra 2). Ví dụ phân biệt: 5 COVERED + 3 MISSING trên 8 ý cho điểm 4, nếu dùng HALF_EVEN thì ra 3.
Phản biện: "Vì sao nêu sai bị trừ nặng hơn bỏ sót?" Đáp: nói sai về kiến thức nghiêm trọng hơn không nói; −0,5 so với 0.

**Hỏi: Lỗi thật nào bạn đã tìm và sửa trong phần chấm điểm?**
Trả lời tốt (kể có đầu cuối): sau khi lượt kiểm lỗi trừ điểm, `penalize` gọi lại `applyCorrectness` nhưng không chạy lại kiểm quote, nên CORRECTNESS có thể lên lại 3 điểm mà không có quote hợp lệ, trái quy tắc Rubric mục 6. Tôi viết test tái hiện (fail trước, pass sau) rồi sửa để `applyCorrectness` tự hạ về 2 (PR #99).
Phản biện (chính là điều Tuấn Anh bắt được trong review #99): "Sửa như vậy có làm lỏng chốt chặn nào không?"
Đỡ: **có**. Sau khi hạ sớm, CORRECTNESS còn 2 điểm nên `QuoteValidator.check` (chỉ đếm tiêu chí ≥ 3) không đếm nó nữa; ngưỡng "quá nửa quote bịa" lỏng đi một tiêu chí. Ví dụ: RELEVANCE và DEPTH bịa quote, mọi ý CORRECTNESS cũng bịa: trước là 3/4 bị huỷ, sau sửa lần đầu chỉ còn 2/4 nên được nhận. Đã sửa bằng cách cộng CORRECTNESS bị hạ sớm vào số đếm, thêm 2 test (3/4 vẫn huỷ, đối chứng 2/4 vẫn nhận), và **đã kiểm test mới fail khi bỏ phần sửa**. Bài học: sửa một chỗ phải rà các chốt chặn dùng cùng dữ liệu; CI xanh không có nghĩa chưa có lỗ hổng vì thiếu test.
Bẫy: không chê review; nói review là lớp kiểm thứ hai và ghi nhận ai bắt được.

## 5. Bộ đo và cách đọc số liệu

**Hỏi: QWK 0,92 nghĩa là AI chấm đúng 92%?**
Trả lời tốt: không. QWK là hệ số đồng thuận có trọng số bậc giữa hai bên chấm trên thang 1–5 (1 là hoàn toàn khớp, 0 là ngang ngẫu nhiên), không phải tỷ lệ đúng. Nó nói AI **khớp với một người chấm không chuyên**, không nói AI đúng theo chuyên gia.
Phản biện 1: "Chuẩn so sánh là một người, sao tin được?" Đỡ: không tin tuyệt đối; không có đồng thuận người–người nên **không có mức trần tham chiếu**. Bước kế khuyến nghị: người IT rà ~30 câu lệch (`review_list.csv`, việc T31 còn mở).
Phản biện 2: "`claude_blind` khớp tốt, đó là bằng chứng độc lập?" Đỡ: không: Claude cũng là LLM và là bên viết bộ gold, cùng kiểu thiên lệch.
Phản biện 3: "Bộ gold từ đâu?" Đỡ: gold tổng hợp, không phải dữ liệu thi thật do chuyên gia chấm.
Phản biện 4: "Bộ cấu tạo đạt 30/30, vậy phát hiện ý bị bỏ hoàn hảo?" Đỡ: **không kết luận**: transcript do máy ghép từ `reference_answer` nên recall cao ảo; chỉ 13/30 ý hoán đổi được; không đo `reference_answer` có đúng hay không; Groq có 30 biến thể thiếu kết quả bị loại.
Phản biện 5: "CI rộng nghĩa gì?" Đỡ: chưa đủ dữ liệu; nhóm theo loại câu n = 25 nên ghi "mẫu nhỏ, không kết luận".
Bẫy: không bao giờ nói "độ chính xác", "đúng 9x%".

## 6. Độ trễ và bất đồng bộ

**Hỏi: Chấm mất bao lâu, đạt mục tiêu ≤ 12 giây chưa, bằng chứng?**
Trả lời tốt: đo T34 trên bản deploy, 14 lượt tuần tự: 14/14 xong, trung vị 8,25 s, lớn nhất 11,4 s, tức đều ≤ 12 s. Gồm STT ~1 s, LLM ~4,6 s (kiểm lỗi chạy song song).
Phản biện: "14 mẫu đủ chưa?"
Đỡ: **chưa đủ để nói đuôi chậm**: chỉ 6 bản ghi khác nhau lặp lại, chạy tuần tự một người, một khung giờ; câu hỏi không khớp nội dung bản ghi; độ phân giải đo 1 s. Một lần khảo sát trước đó có một lượt 26 s trong 8 lần. Nên ghi thêm ≥ 8 bản ghi mới và đo lại.
Phản biện nối tiếp: "Vì sao từ 11–15 s xuống còn ≤ 11,4 s?"
Đỡ: sau khi đặt `thinkingLevel: low` (bỏ 300–500 token suy nghĩ) và nâng timeout 15 → 30 s, kiểm lỗi 8 → 15 s. Nhưng hai lần đo khác ngày, khác mẫu, **chưa tách được phần đóng góp của từng thay đổi**.

**Hỏi: Vì sao `evaluate` trả 202?** Tránh giữ request dài; trạng thái `PROCESSING → SCORED | FAILED`, client hỏi lại mỗi giây. Khởi động lại giữa chừng: phiên `PROCESSING` quá hạn thành `FAILED SERVER_RESTART`, người dùng chấm lại; hàng đợi nằm trong bộ nhớ nên mất. Đây là hạn chế đã nêu.

**Hỏi: Chuyện timeout 15 s đã xảy ra thật, bạn xử lý ra sao?** Lượt 3 ngày 14/12 hai lần gọi LLM cùng dừng đúng 15,0 s nên báo `LLM_ERROR`; lượt kiểm lỗi 8 s cũng bị cắt nên mất lỗi kiến thức. Đo lại, nâng timeout và `thinkingLevel`, đặt qua biến môi trường. Tuấn Anh kiểm trường hợp xấu nhất khoảng 90 s, vẫn dưới ngưỡng 300 s nên không bị đánh nhầm timeout phiên.
Lưu ý cần nhớ: model không hỗ trợ `thinkingLevel` sẽ trả 400 cho mọi lượt chấm; khi đó đặt `AI_LLM_THINKING_LEVEL=` (trống).

## 7. Triển khai, vận hành, bảo mật

**Hỏi: Vì sao chuyển từ Render sang một máy EC2?**
Trả lời tốt: người dùng yêu cầu và vì trong thiết kế ban đầu Render cần ba thứ chưa chắc chắn: proxy `/api`, cổng SMTP, và database miễn phí hết hạn 30 ngày. EC2 một máy (Caddy làm proxy cùng origin, Postgres ngay trên máy, có sao lưu) bỏ được cả ba rủi ro đó. Đổi lại: một điểm lỗi duy nhất, tự vận hành.
Phản biện: "Máy hỏng thì sao?" Đỡ: dựng lại theo `docs/Trien_Khai.md`, khôi phục từ sao lưu S3 (tối đa mất khoảng 1 ngày dữ liệu), audio còn nguyên ở S3. **Chưa kiểm** khởi động lại máy và chưa kiểm đủ bước "dựng lại từ đầu bởi người khác" (T29 của Tuấn Anh còn mở).

**Hỏi: Bạn bảo vệ bí mật thế nào?** Khoá chỉ ở `.env` trên máy chủ (quyền 600, không commit); `JWT_SECRET` và mật khẩu DB tự sinh; IAM user chỉ có Put/Get/Delete trên bucket; mật khẩu và khoá do người có tài khoản tự nhập, không chuyển qua chat; key AWS cũ đã vô hiệu rồi xoá sau khi key mới chạy.
Phản biện: "Cổng 22 mở cho IP cá nhân, IP đổi thì sao?" Đỡ: đúng, đã gặp hai lần trong một ngày. Giải pháp tốt hơn: dùng SSM Session Manager (role máy đã có quyền SSM) rồi đóng hẳn cổng 22. **Chưa làm.**
Phản biện: "Đã có sự cố nào do vận hành?" Đỡ (kể thẳng): (1) đổi nhầm nhánh trên máy nên compose gốc chạy DB trống, dữ liệu thật vẫn nằm nguyên ở volume cũ, ghi vào tài liệu; (2) sao lưu hỏng âm thầm vì script `source .env` trong khi mật khẩu mail có dấu cách, phát hiện nhờ log, đã sửa (PR #107); (3) biến cấu hình trong `.env` không tới backend vì compose chỉ chuyển biến liệt kê, đã thêm `env_file`. Bài học: cần giám sát cho sao lưu (hiện chỉ có log, chưa có cảnh báo khi thất bại).

**Hỏi: Chi phí?** `t3.small` chạy liên tục khoảng 15–17 USD mỗi tháng (**ước tính, chưa xác minh với hoá đơn**); dừng máy khi không dùng. Giá và hạn mức nhà cung cấp AI chưa xác minh nên báo cáo không đưa chi phí AI.

**Hỏi: Mail quên mật khẩu hoạt động ra sao?** Gmail SMTP cổng 587 với mật khẩu ứng dụng; thư thật đã gửi và nhận. Hạn chế: Gmail giới hạn khoảng 500 thư/ngày (con số này từ hiểu biết chung, chưa tra lại tài liệu Google), thư có thể vào Spam, chưa thử nhiều người nhận. Nếu không cấu hình thì link chỉ ghi ra log.

## 8. RBAC và dữ liệu

**Hỏi: Phân quyền hoạt động thế nào, vì sao không nhét role vào JWT?**
Trả lời tốt: mô hình User–Role–Permission (`V6__rbac.sql`), 8 permission dạng `tainguyen.hanhdong`. JWT chỉ cho biết ai; mỗi request nạp lại trạng thái và quyền từ CSDL (một truy vấn), nên khoá tài khoản hoặc đổi quyền có hiệu lực ngay, không cần chờ token hết hạn. Đổi lại thêm một truy vấn mỗi request (chấp nhận ở quy mô này).
Phản biện: "Tạo admin đầu tiên thế nào, có lỗ hổng không?"
Đỡ: đăng ký chỉ nhận `CANDIDATE`; admin đầu tiên nâng bằng SQL, **phải đổi cả `users.role` lẫn `user_roles`** (chỉ đổi cột cũ thì giao diện cho vào nhưng API trả 403, đã gặp thật). Nên dùng script có kiểm; hiện là bước thủ công có tài liệu.
Phản biện: "Hai admin hạ vai trò nhau cùng lúc thì sao?" Đỡ: đã có issue #91 (deadlock khi hai admin hạ vai nhau và thiếu test đồng thời), đã đóng; hỏi lại cách giải quyết cụ thể trước khi bảo vệ (**tôi chưa đọc bản sửa**, cần mở PR đó ra đọc).

## 9. Quy trình làm việc nhóm

**Hỏi: Chất lượng được kiểm soát thế nào?** Branch protection, mọi thay đổi qua PR có CI xanh (backend test, frontend lint/build, build image Docker) và người còn lại review. Ví dụ thật trong dự án: review bắt CI đỏ ở `ConfigPropertiesTest` (còn kỳ vọng `15s` sau khi đổi timeout; lỗi do chỉ chạy một nhóm test cục bộ) và bắt lỗ hổng ngưỡng ở #99.
Phản biện: "Review hai người, ai review code của ai?" Đỡ: Tuấn Anh review PR của Giang và ngược lại; PR giao diện admin do Tuấn Anh tự review trước, Giang review sau (ghi trong lịch sử PR).
Hạn chế: test tích hợp dùng Testcontainers cần Docker, chạy được trên CI nhưng không chạy được trên máy khi Docker tắt; chưa có test frontend (T14 còn mở).

## 10. Hạn chế nên chủ động nêu (nói trước khi bị hỏi)

1. Chuẩn so sánh chỉ một người không chuyên, gold tổng hợp, mẫu nhỏ: không có chuẩn chuyên gia.
2. Chưa đo độ lặp lại (một lần chạy) và chưa có bộ tấn công injection.
3. Độ trễ đo trên 6 bản ghi lặp lại, tuần tự một người dùng; chưa đo đồng thời.
4. Một máy, một Postgres; hàng đợi chấm nằm trong bộ nhớ; chưa có cảnh báo sao lưu hỏng; cổng 22 phụ thuộc IP.
5. STT có thể nghe sai thuật ngữ và bỏ từ đệm (đếm từ đệm 1 trong khi người nói chủ ý 3); đã giảm bằng cho sửa transcript rồi chấm lại.
6. Mail phụ thuộc Gmail (500 thư/ngày).
7. Giá và hạn mức AI chưa xác minh; chi phí EC2 là ước tính.

## 11. Mười câu hỏi vặn nhanh (tự luyện trả lời trong 30 giây mỗi câu)

1. Nếu LLM trả quote đúng nhưng điểm vô lý (quote nói điều ngược lại) thì quote validator có bắt được không? (Đáp gợi ý: **không**: nó chỉ kiểm quote có trong transcript, không kiểm quote có ủng hộ điểm. Đó là việc của đối chiếu ý và lượt kiểm lỗi kiến thức; nói đây là hạn chế.)
2. Bỏ lượt kiểm lỗi kiến thức thì mất gì? (Ablation 4 cấu hình đã thiết kế, T30; **bảng số T33 chưa chạy**, đừng nói số.)
3. Vì sao điểm trình bày chỉ 10%? (Tách khỏi nội dung để lỗi STT không kéo điểm nội dung; tốc độ nói 140–230 từ/phút lý tưởng.)
4. Người dùng gian lận bằng cách đọc đáp án mẫu? (Đáp án tham chiếu chỉ có ở endpoint admin, tách DTO; nhưng nội dung câu hỏi công khai, nên người biết đáp án vẫn nói được. Giới hạn bản chất.)
5. Giới hạn dùng? (20 lượt chấm mỗi ngày và 3 phiên đồng thời mỗi người; không chặn được tạo nhiều tài khoản để đốt quota: rủi ro đã nêu.)
6. Sửa transcript có lạm dụng được không? (Có thể sửa để "chữa" nội dung; giao diện dặn chỉ sửa từ bị nhận sai; điểm chấm lại theo transcript đã sửa nên đây là công cụ cho lỗi STT, không phải bằng chứng thi. **Chưa kiểm** hệ thống có lưu vết bản transcript gốc hay không; đọc mã trước khi khẳng định.)
7. Sao lưu có đáng tin chưa? (Đã khôi phục thử thật; nhưng lỗi `source .env` cho thấy phải có cảnh báo khi thất bại.)
8. Làm sao biết model nào chấm điểm cũ? (`model_version`, `prompt_version`, `rubric_version` lưu mỗi kết quả; chấm lại ghi đè bản cũ.)
9. Điều gì xảy ra khi Gemini hết quota (429)? (Có lúc 429 liên tục khi chạy đo 144 mẫu; phương án phụ Groq qua `AI_PROVIDER`; hạn mức ngày Groq cũng cạn một lần.)
10. Nếu làm lại từ đầu bạn đổi gì? (Gợi ý trả lời trung thực: có bộ gold do chuyên gia chấm từ đầu, đo độ lặp lại, và dựng giám sát sao lưu ngay từ lần triển khai đầu.)

## 12. Hiện trạng công việc (kiểm trên GitHub ngày 2026-12-15)

Để trả lời "đã xong hết chưa": **chưa**. Đã xong và đã merge: bộ đo hội đồng LLM, RBAC (T42, T43), quản trị người dùng và giao diện (T15–T22), CI/branch protection (T44), đọc hiểu code (T40, PR #100), bộ triển khai EC2 (#102), CI build image (#103), tối ưu timeout/thinking (#101). Còn mở: #99 (sửa CORRECTNESS, chờ duyệt lại), #104, #106, #107 (tài liệu và sao lưu); việc của Giang: T6, T23, T24 (đóng khi #104 merge), T27 (deploy chính thức, dọn DB), T31 (phần gửi ~30 câu cho người IT rà), T33 (ablation), T34 (đóng hoặc đo lại với bản ghi mới), T36, T41 (tổng duyệt). Việc của Tuấn Anh còn mở: T5, T7, T9, T10, T13, T14, T29, T32, T35, T37–T39, T45–T48.
