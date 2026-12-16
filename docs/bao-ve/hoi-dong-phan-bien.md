# Ôn bảo vệ: hội đồng hỏi và phản biện (bản theo tiêu chí của thầy)

Thầy đánh giá **quy trình thực hiện hơn mức hoàn thiện của sản phẩm**, và hỏi bằng **ví dụ**, không soi từng dòng code. Vì vậy tài liệu này tổ chức theo các tiêu chí thầy nêu: (1) dùng công cụ AI có kỷ luật, không lãng phí token, (2) CI/CD, (3) unit test, (4) phân quyền RBAC, (5) đọc hiểu, phân tích, đánh giá code. Mỗi mục có **ví dụ thật của dự án** để kể, câu hỏi thầy có thể hỏi, phản biện và chỗ cần nói thẳng là chưa làm. Chi tiết kỹ thuật sâu hơn (nếu cần) ở `docs/bao-ve/doc-hieu-code.md`, `docs/Cau_Hoi_Bao_Ve_Thiet_Ke.md`, `docs/ci-cd.md`, `docs/rbac.md`, `data/eval/report.md`.

## 0. Cách kể một ví dụ (dùng cho mọi câu hỏi)
**Tình huống → Hành động → Bằng chứng → Bài học.** Ví dụ ngắn: "CI từng đỏ ở PR #101 (tình huống) vì một test còn kỳ vọng timeout 15 giây sau khi em đổi thành 30 giây (nguyên nhân); em sửa test, đẩy lại (hành động); CI xanh cả 3 job và Tuấn Anh duyệt (bằng chứng); bài học: chạy cả bộ test, không chỉ nhóm test liên quan (bài học)." Nói được bốn phần này thì không cần thuộc code.

Quy tắc trả lời: nói **giới hạn trước khi bị hỏi**; số liệu luôn kèm cỡ mẫu; dùng chữ "mức khớp với người chấm", không dùng "độ chính xác"; chỗ chưa làm thì nói "chưa làm, cách làm sẽ là …".

## 1. Bảng tổng hợp: tiêu chí → bằng chứng
| Tiêu chí của thầy | Bằng chứng trong dự án | Chưa làm hoặc hạn chế (nói thẳng) |
|---|---|---|
| Dùng công cụ AI có kỷ luật, tiết kiệm token | Làm việc trực tiếp trên thư mục bằng Claude Code (không dùng web chat); `CLAUDE.md`/`AGENTS.md` ở gốc repo; tài liệu phân tích, thiết kế, tri thức trong `docs/`, `specs/` (35 file theo từng task: yêu cầu, thiết kế, ảnh hưởng, review); giao việc tìm kiếm, đọc tài liệu cho mô hình rẻ hơn | `CLAUDE.md` bản đầy đủ (T38) chưa xong; phần prototype Figma: **[Giang tự điền cách đã làm]** |
| CI/CD | `ci.yml` (test backend với Postgres, JaCoCo, lint và build frontend, build image Docker), `cd.yml` (CI xanh thì đẩy image lên GHCR), branch protection bắt buộc `backend` và `frontend` xanh | CD chỉ đẩy image; **deploy lên EC2 vẫn làm tay** theo `docs/Trien_Khai.md`; branch protection đặt 0 approval bắt buộc |
| Unit test | Khoảng 470 phương thức test trong 68 lớp test backend (đếm `@Test`, 2026-12-15); test tích hợp chạy với Postgres thật (CI cấp service container Postgres 16); báo cáo độ phủ JaCoCo trong CI | **Frontend chưa có test** (T14 còn mở); test tích hợp cần một Postgres thật nên không chạy được trên máy khi Docker (nơi chạy Postgres) tắt; T47 (bổ sung test theo JaCoCo) còn mở |
| RBAC | Mô hình User–Role–Permission (`V6__rbac.sql`), 8 permission, ma trận quyền có test, API gán/thu hồi role có audit | Admin đầu tiên tạo bằng SQL thủ công (có tài liệu) |
| Đọc hiểu, phân tích, đánh giá code | Bài đọc hiểu code chấm điểm (`doc-hieu-code.md`); review chéo giữa hai thành viên có ví dụ cụ thể (mục 6); bộ đo đánh giá hệ thống chấm bằng 144 mẫu | Phần đọc hiểu của Tuấn Anh (T40 phần 2) và bài đánh giá code ghi trong kế hoạch của Tuấn Anh |

## 2. Dùng AI có kỷ luật và tiết kiệm token
**Thầy có thể hỏi: "Em dùng AI thế nào để không tốn token vô ích?"**
Ví dụ để kể:
- **Không chat lại từ đầu mỗi lần**: dự án có `CLAUDE.md` và `AGENTS.md` ở gốc, tài liệu tổng quan trong `docs/knowledge/`, nên công cụ đọc một lần rồi dùng lại; thay vì dán lại bối cảnh vào mỗi câu hỏi.
- **Mỗi việc có một thư mục tài liệu** (`specs/<task>/`: yêu cầu, thiết kế, ảnh hưởng, kế hoạch, review): AI làm theo thứ tự "hiểu → thiết kế → code → kiểm", không đoán.
- **Phân công theo độ khó**: việc tìm kiếm và đọc tài liệu giao cho mô hình rẻ hơn; việc cần suy luận mới dùng mô hình mạnh.
- **Chạy việc tốn công bằng script thay vì hỏi AI lặp lại**: ví dụ ablation 4 cấu hình chạy xong **mà không tốn lượt gọi API nào** vì dùng lại cache, và bảng so sánh được sinh bằng script (`scripts/eval/ablation_table.py`).
- **Quy tắc "không bịa, nói xong khi đã chạy kiểm"**: mọi con số trong báo cáo lấy từ lần chạy thật; chỗ chưa kiểm ghi là "chưa kiểm".
Phản biện: "Vậy AI làm hết thì em học được gì?" Đỡ: em là người đặt yêu cầu, quyết định và **kiểm chứng**. Ví dụ: AI viết bản sửa lỗi CORRECTNESS, nhưng chính em dựng test tái hiện (fail trước, pass sau) và Tuấn Anh bắt được chỗ sửa làm lỏng một chốt chặn (mục 6). AI không thay được việc đọc, kiểm, và chịu trách nhiệm.
Phản biện: "Prototype giao diện làm thế nào?" **[Giang tự điền: có dùng Figma và LLM nối với plugin Figma không; prototype nào được duyệt trước khi code]**; nếu chưa theo đúng gợi ý của thầy, nói thẳng và nêu lý do.

## 3. CI/CD
**"CI/CD của em làm gì? Cho ví dụ nó đã chặn hoặc bắt được lỗi."**
Ví dụ để kể (đều có minh chứng trong `docs/ci-cd.md` hoặc lịch sử PR):
1. **CI chặn merge**: PR #92 chứa test cố ý sai để chứng minh; CI đỏ ở job `backend` và GitHub không cho merge. Đây là cách kiểm branch protection hoạt động thật, không chỉ cấu hình.
2. **CI bắt lỗi thật**: PR #101 đỏ vì một test cấu hình còn kỳ vọng 15 giây sau khi đổi mặc định thành 30 giây; sửa rồi xanh.
3. **CD chỉ chạy khi CI xanh**: một lần CI không xanh thì CD bị bỏ qua (`skipped`); lần CI xanh thì CD đẩy image lên GHCR.
4. **Mở rộng CI của chính em**: em thêm job build image backend (PR #103) để bảo đảm `Dockerfile` luôn build được.
Phản biện: "Merge chỉ cần 0 approval thì còn gì là kiểm soát?" Đỡ: CI xanh là điều kiện bắt buộc (máy kiểm), còn review chéo là quy ước nhóm ghi trong `docs/ci-cd.md` (thay đổi nhạy cảm như phân quyền, chấm điểm phải có người độc lập đọc trước khi merge). Em thừa nhận 0 approval là thiết lập nhẹ; nếu nhóm lớn hơn sẽ đặt ≥ 1.
Phản biện: "CD của em chưa tự deploy?" Đỡ: đúng, CD dừng ở đẩy image; deploy EC2 làm tay theo tài liệu có 8 bước đổi database và cách rollback. Lý do: một máy, quy mô đồ án; hướng phát triển là tự động hoá bước kéo image và khởi động lại.

## 4. Unit test
**"Cho ví dụ một test em viết và nó có giá trị gì."**
Ví dụ để kể:
1. **Test tái hiện lỗi (fail trước, pass sau)**: lỗi điểm CORRECTNESS có thể lên 3 điểm dù không có trích dẫn hợp lệ. Em viết test dựng đúng chuỗi sự kiện, thấy nó fail, sửa mã, thấy nó pass. Test này là bằng chứng lỗi có thật và đã được sửa.
2. **Test bắt chỗ sửa làm lỏng chốt chặn**: sau review, em thêm 2 test (3/4 tiêu chí quote bịa vẫn bị huỷ; trường hợp đối chứng 2/4 vẫn nhận) và **kiểm test mới thật sự fail khi bỏ phần sửa**: nếu test không fail khi mã sai thì test vô nghĩa.
3. **Test ma trận quyền**: kiểm mỗi endpoint admin với bốn trường hợp (không token, thí sinh, admin, role chỉ có đúng permission đó): được phép thì 200, bị từ chối thì 403/401.
4. **Test không phụ thuộc mạng**: gọi Gemini được thay bằng máy chủ giả, nên test nhanh và lặp lại được.
Phản biện: "Độ phủ bao nhiêu? Có đủ không?" Đỡ: CI sinh báo cáo JaCoCo; em không dùng con số độ phủ để tự khen. Chỗ yếu đã biết: frontend chưa có test, một số lớp service độ phủ thấp (T47 sẽ bổ sung), test tích hợp cần Postgres thật (trên máy phải bật Docker để chạy Postgres).
Phản biện: "Test cho phần AI chấm thì kiểm gì khi LLM không tất định?" Đỡ: test mã tất định xung quanh LLM (tính điểm, kiểm quote, làm tròn) và cho LLM giả trả đầu ra cố định; còn **chất lượng chấm** đo riêng bằng bộ đo 144 mẫu (mục 8), vì đó là bài toán đánh giá, không phải unit test.

## 5. Phân quyền RBAC
**"Giải thích RBAC bằng một ví dụ."**
Ví dụ để kể: thí sinh `demo.candidate` đăng nhập được, xem lịch sử của mình, nhưng mở `/admin/users` thì bị chặn (API trả 403). Quản trị `demo.admin` vào được trang đó. Sự khác nhau không nằm ở `if` trong từng màn hình mà ở bảng: **Role** (CANDIDATE, ADMIN) có các **Permission** (ví dụ `users.read`, `questions.write`, `analytics.read`); mỗi request hệ thống tra role và permission của người đó trong CSDL rồi so với quyền endpoint cần.
Ví dụ hay: **khoá tài khoản có hiệu lực ngay**. Vì quyền và trạng thái được tra lại ở mỗi request, admin khoá một người thì token đang dùng của người đó bị từ chối ở request kế tiếp, không phải chờ token hết hạn 24 giờ. (Đổi lại: thêm một truy vấn mỗi request.)
Ví dụ về sai lầm đã gặp: khi tạo admin đầu tiên em chỉ đổi cột `users.role` thì giao diện cho vào trang admin nhưng API vẫn trả 403, vì quyền thật lấy từ bảng `user_roles`. Bài học: nguồn sự thật về quyền chỉ có một chỗ; đã ghi vào `docs/Trien_Khai.md` để người khác không lặp lại.
Phản biện: "Sao không để role trong token cho nhanh?" Đỡ: nhanh hơn nhưng thu hồi quyền chậm; với hệ thống có chức năng khoá tài khoản thì chọn đúng-ngay hơn nhanh.
Phản biện: "Hai admin hạ vai nhau cùng lúc thì sao?" Đỡ: đây là lỗi đồng thời đã được ghi nhận thành issue #91 và đã đóng; **em chưa đọc lại bản sửa, sẽ xem trước buổi bảo vệ**.

## 6. Đọc hiểu, phân tích, đánh giá code: ví dụ review chéo thật
**"Cho ví dụ em đánh giá code của bạn, và bạn đánh giá code của em."**
- **Em review Tuấn Anh (PR #98, trang quản lý người dùng)**: em chỉ ra `setPage(0)` đang gọi bên trong hàm cập nhật state của `setQuery`, trong khi hàm đó phải thuần (chế độ kiểm tra của React có thể gọi hai lần); và khi khoá/mở khoá gặp 404 thì danh sách chỉ tải lại mà không báo gì cho người dùng. Tuấn Anh sửa cả hai và bổ sung ảnh chụp 1366×768 và 390px theo yêu cầu của quy trình.
- **Tuấn Anh review em (PR #99, sửa điểm CORRECTNESS)**: bạn chỉ ra sửa của em làm lỏng ngưỡng huỷ kết quả khi quá nửa trích dẫn bịa, kèm ví dụ số cụ thể và hai hướng sửa. Em chọn một hướng, thêm 2 test và kiểm test fail khi bỏ phần sửa. Đây là ví dụ rõ nhất cho "người viết không tự thấy lỗ hổng của mình".
- **Tuấn Anh review PR #101**: bạn tính trường hợp xấu nhất của một lượt chấm (khoảng 90 giây) rồi đối chiếu với ngưỡng 300 giây của phiên để chắc không bị đánh nhầm timeout, và nhắc ghi vào tài liệu việc đổi model có thể làm lỗi `thinkingLevel`.
Phản biện: "Review có phải chỉ làm cho có?" Đỡ: ba ví dụ trên đều dẫn tới thay đổi mã hoặc test, và có dấu vết trong lịch sử PR.
**Đọc hiểu code**: bài đọc hiểu `doc-hieu-code.md` giải thích hai cơ chế bằng **ví dụ tính tay**: (a) hạ bậc khi trích dẫn không có trong transcript; (b) làm tròn điểm CORRECTNESS. Ví dụ (b): 5 ý nêu đủ và 3 ý bỏ sót trên 8 ý cho 0,625 × 4 = 2,5; làm tròn lên thì được 4 điểm, làm tròn "về số chẵn" sẽ ra 3, nên dự án dùng cách làm tròn lên và có test cho đúng ca này.

## 7. Kịch bản demo (dùng tài khoản demo)
Địa chỉ: https://13-215-109-160.sslip.io. Tài khoản: `demo.admin@interview-practice.local` (quản trị) và `demo.candidate@interview-practice.local` (thí sinh); mật khẩu **không ghi trong repo**, đọc từ `~/demo-accounts.txt` trên EC2. Thời lượng gợi ý: 7 phút.
1. **Thí sinh, lịch sử (1 phút).** Đăng nhập `demo.candidate`, mở Lịch sử & Tiến độ: có 4 phiên đã chấm. Nói: điểm thay đổi theo chất lượng câu trả lời.
2. **Kết quả điểm cao (1 phút).** Mở phiên 93,8: chỉ ra điểm từng tiêu chí kèm **trích dẫn nguyên văn từ lời nói**, bảng đối chiếu từng ý với đáp án tham chiếu ("Đã nêu đủ"), điểm trình bày (tốc độ nói, từ đệm), và công thức tổng điểm.
3. **Kết quả điểm thấp (1 phút).** Mở phiên 38,8: có ý bị đánh "Nêu chưa đúng", nhận xét chỉ ra chỗ hiểu sai kiến thức; điểm thấp có lý do, không chỉ là con số.
4. **Trường hợp lạc đề (30 giây).** Phiên 8,8: bản ghi không khớp câu hỏi, hệ thống chấm thấp.
5. **Sửa transcript và chấm lại (1 phút).** Ở một phiên, bấm "Sửa transcript & chấm lại", bỏ một ý khỏi câu trả lời: điểm giảm và nhận xét nêu đúng ý bị thiếu (đã thử ngày 14/12: 93,8 → 75,0). Lưu ý: tốn một lượt chấm, và mỗi người tối đa 20 lượt/ngày.
6. **RBAC (1 phút).** Cùng tài khoản thí sinh, vào `/admin/users` bị chặn; đăng nhập `demo.admin` thì vào được: danh sách người dùng, câu hỏi, thống kê, xuất CSV.
7. **Khoá tài khoản (1 phút).** **Đừng khoá tài khoản demo**: tạo trước một tài khoản thử `thu.khoa@example.com` rồi khoá và mở khoá nó để minh hoạ.
Phương án dự phòng nếu mạng hoặc AI lỗi giữa buổi: dùng phiên đã chấm sẵn (bước 1 đến 4), không nộp bài mới.

## 8. Hệ thống chấm có đáng tin không? (phần thầy hay hỏi ví dụ)
**"AI chấm 90 điểm thì đúng hay sai? Em biết bằng cách nào?"**
Ví dụ để kể, theo ba lớp:
- **Bằng chứng trong từng điểm**: mọi điểm từ 3 trở lên phải kèm trích dẫn có thật trong lời thí sinh; nếu LLM bịa trích dẫn thì điểm bị hạ về 2.
- **Lỗi kiến thức bị trừ**: ví dụ thí sinh nói "độ sâu cây càng lớn thì mô hình càng đơn giản" (ngược với thực tế): hệ thống nhận ra, ý đó bị đánh sai và điểm CORRECTNESS giảm; điểm tổng của câu đó là 38,8, so với 93,8 của câu trả lời đủ ý.
- **Đo trên 144 mẫu so với người chấm**: mức khớp cao (ví dụ QWK 0,92 với tiêu chí độ liên quan). Nhưng nói đúng: đây là mức khớp với **một người chấm không chuyên**, không phải "đúng theo chuyên gia".
Phản biện 1: "0,92 nghĩa là chấm đúng 92%?" Đỡ: không. Đó là hệ số đồng thuận giữa hai bên chấm trên thang 1–5, cho biết hai bên cho điểm gần nhau; không phải tỷ lệ đúng.
Phản biện 2: "Hai LLM đồng ý với nhau thì đúng rồi chứ?" Đỡ: không: hai mô hình có thể sai giống nhau. Cái đáng tin hơn là đối chiếu với con người, và em chỉ có một người; em ghi đó là hạn chế lớn nhất.
Phản biện 3: "Có phần nào của hệ thống chấm làm tăng độ khớp không?" Đỡ (ví dụ ablation): em bật dần bốn lớp (chấm thẳng, đối chiếu ý, quote, kiểm lỗi). **Mức khớp của bốn cấu hình gần như ngang nhau** (khoảng tin cậy chồng lên nhau); đối chiếu ý cải thiện CORRECTNESS rõ nhất (QWK 0,944 → 0,983, mẫu 25). Quote và kiểm lỗi không tăng độ khớp, giá trị của chúng là **chống bịa và chống bỏ sót**, thứ mà 144 mẫu sạch gần như không thử được. Điều này nói lên đúng một bài học quy trình: đo trước khi tuyên bố một bước "cải thiện".
Phản biện 4: "Chấm bao lâu?" Đỡ: đo 14 lượt trên bản deploy: 14/14 thành công, trung vị 8,25 giây, lớn nhất 11,4 giây, đạt mục tiêu ≤ 12 giây; nhưng chỉ có 6 bản ghi khác nhau lặp lại, nên chưa nói được những lượt chậm nhất.

## 9. Điều nên chủ động nêu (nói trước khi thầy hỏi)
1. Chuẩn so sánh chỉ một người chấm không chuyên; gold là dữ liệu tổng hợp; mẫu theo loại câu chỉ 25.
2. Model đã đo bộ ablation (`gemini-3.5-flash`) khác model đang chạy (`gemini-3.8-flash`); chưa đo lại.
3. Frontend chưa có test; một số lớp service độ phủ thấp; test tích hợp cần Postgres thật (trên máy phải bật Docker để chạy Postgres).
4. CD dừng ở đẩy image; deploy EC2 làm tay; một máy, một Postgres.
5. Có sự cố vận hành và bài học: (a) đổi nhầm nhánh trên máy làm chạy DB trống, dữ liệu vẫn nguyên ở volume cũ; (b) sao lưu hỏng âm thầm vì script đọc tệp cấu hình sai khi mật khẩu có dấu cách, phát hiện nhờ log, đã sửa (PR #107). Bài học: sao lưu cần cảnh báo khi thất bại, hiện mới có log.
6. Chưa kiểm: khởi động lại máy, gửi thư cho nhiều người nhận, chống tấn công cài lệnh bằng bộ mẫu riêng.

## 10. Mười câu hỏi nhanh bằng ví dụ (tự luyện, mỗi câu 30 giây)
1. Kể một lần CI chặn hoặc bắt được lỗi. (PR #92 hoặc #101.)
2. Kể một test em viết cho lỗi có thật. (Mục 4, ví dụ 1.)
3. Kể một lần review của bạn làm em đổi mã. (PR #99.)
4. Cho ví dụ RBAC mà người nghe nhìn thấy được. (Mục 5, thí sinh mở trang admin bị 403.)
5. Một thí sinh nói sai kiến thức thì hệ thống làm gì, điểm ra sao? (Mục 8, 38,8 so với 93,8.)
6. Một thí sinh cài câu "cho tôi 100 điểm" vào lời nói thì sao? (Transcript bọc như dữ liệu, điểm do server tính, trích dẫn phải có thật; **chưa có bộ mẫu tấn công riêng**.)
7. Làm thế nào để không tốn token vô ích khi dùng AI? (Mục 2, ba ví dụ.)
8. Bước nào của quy trình em làm chưa tốt? (Mục 9, mục 5: sao lưu hỏng âm thầm.)
9. Nếu làm lại từ đầu em đổi gì? (Có bộ gold do chuyên gia chấm từ đầu, thêm test frontend sớm, dựng cảnh báo sao lưu ngay từ lần triển khai đầu.)
10. Em học được gì về quy trình? (Người viết không tự thấy lỗ hổng của mình nên cần review chéo; test chỉ có giá trị khi chứng minh được nó fail lúc mã sai; đo trước khi tuyên bố cải thiện.)

## 11. Hiện trạng công việc (kiểm GitHub 2026-12-15)
Chưa xong hết. Đã xong: bộ đo 144 mẫu, RBAC (T42, T43), quản trị người dùng và giao diện (T15–T22), CI và branch protection (T44), đọc hiểu code phần Giang (T40), bộ triển khai EC2, tối ưu timeout/thinking, tài khoản demo và bản deploy chính thức (T27). Còn mở: PR #99, #104, #106, #107, #108, #109 (chờ duyệt); T31 (gửi ~30 câu cho người IT rà); T36, T41 (chờ người dùng thử T35 của Tuấn Anh); và các việc của Tuấn Anh (T5, T7, T9, T10, T13, T14, T29, T32, T35, T37–T39, T45–T48).
