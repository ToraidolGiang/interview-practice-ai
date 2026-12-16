# Yêu cầu: Lộ trình hoàn thiện đồ án (triển khai, đo, bảo vệ)

Ngày lập: 2026-12-10; cập nhật 2026-12-10 sau cổng 1. Task này chỉ ra lộ trình, chưa code.
Mẫu tham chiếu: `specs/AI-PIPELINE/requirements.md` (cách viết AC) · `docs/Ke_Hoach_Coding.md` mục 2–4 (phân vai, giai đoạn, Definition of Done) · `docs/api/De_Xuat_API_Quan_Ly_Tai_Khoan.md` trên nhánh `origin/docs/de-xuat-api-quan-ly-tai-khoan` (PR #27, M3: API và quy tắc tài khoản).

## Quyết định cổng 1 (người duyệt xác nhận 2026-12-10)
| Mục | Trả lời | Hệ quả |
|---|---|---|
| Q1 | Còn 3–8 tuần | Làm đủ đợt 0–4 |
| Q2 | Render miễn phí + S3 | Audio phải lưu S3 (AC-13) |
| Q3 | "cắt hết nhưng vẫn phải làm chức năng cho admin vì dự án này đánh giá tính hoàn thiện" | Cắt cả bảng "Ngoài phạm vi", không làm RAG; làm đủ vòng quản trị (đợt 1b) |
| D1–D6 | Duyệt | D6 được viết lại theo Q3 |

## Bối cảnh & vấn đề
- Nhóm đã có luồng chính trên `main`, nhưng chưa có sản phẩm chạy công khai, demo và bảo vệ được:
  - Chưa deploy. Dockerfile còn ở nhánh riêng, không thấy CD (`explore.md`).
  - 29 mục chưa commit ở checkout chính; 3 PR mở (#23, #26, #27) và 2 nhánh code chưa vào `main` (`facts.md`).
  - Frontend gọi `/practice-sessions/{id}/feedback/audio` nhưng backend không có (`facts.md`).
  - Chưa thử giọng tiếng Việt thật từ trình duyệt; yêu cầu ≤12 giây (AC-30 của spec cũ) chưa đo (`docs/knowledge/tech-debt.md:14,18`).
  - Vòng quản trị chưa khép kín: ẩn câu hỏi rồi không bật lại được, không có danh sách người dùng, không khoá được tài khoản (`docs/knowledge/tech-debt.md:25`).
  - Trạng thái Jira cũ hơn code.
- Thành công: người lạ mở một URL, đăng ký, trả lời bằng giọng nói, nhận điểm có dẫn chứng; quản trị viên làm trọn việc quản trị trên giao diện; nhóm có số đo trung thực và giải thích được code.

## Mục tiêu
Thứ tự ưu tiên: (1) không mất việc đã làm, (2) luồng chính chạy thật, (3) quản trị khép kín, (4) chạy trên môi trường công khai, (5) có số đo, (6) báo cáo và bảo vệ.

## Phạm vi

### Thứ tự đợt
| Đợt | Nội dung | Ticket | Cổng sang đợt sau | Người làm |
|---|---|---|---|---|
| 0 | Gom việc dở: commit mã Groq, lưu audio local, bộ đo, docs/api; xử lý PR và nhánh (PR #23 merge trước đợt 1b); đồng bộ Jira | #159 | AC-1..3 | Giang |
| 1 | Chạy đúng luồng chính trên máy: giọng Việt thật, bỏ nút chết, đọc phản hồi, sửa transcript | #119–#122, #125, #155, #160–#162 | AC-4..10 | Giang + Tuấn Anh Vũ |
| 1b | Khép kín quản trị (song song đợt 1, không tốn quota AI) | chưa có ticket | AC-24..33 | Backend: Giang; giao diện: Tuấn Anh Vũ |
| 2 | Triển khai công khai và phương án demo dự phòng | #131, #132 | AC-11..15 | Giang |
| 3 | Đo (hội đồng LLM, ablation, độ trễ), test, người dùng thử, sửa lỗi | #126–#130 | AC-16..20 | Giang (ablation, độ trễ), Tuấn Anh Vũ (lượt đo còn lại, test, người dùng thử) |
| 4 | Báo cáo, slide, luyện bảo vệ, đóng băng bản demo | #138–#140 | AC-21..23 | Cả nhóm |

- Phân người đợt 1b theo đề xuất ở PR #27 (câu Q4 của tài liệu đó), chưa xác nhận.
- Việc không phụ thuộc đợt trước được làm song song: khung báo cáo, CLAUDE.md, slide buổi báo cáo 4, rà `review_list.csv`.
- Việc tốn quota API (đo, ablation) chạy nền theo ngày, không chặn đợt 1 và 2 (`specs/20261204-bo-do-hoi-dong-llm/PLAN.md` ở checkout chính).

### Chức năng quản trị: hiện trạng
Đường dẫn Java tính từ `backend/src/main/java/com/example/interviewpractice/`. PR #23 được ghép với nhánh `origin/feature/DLPVXVTHA-162-giao-dien-admin` theo tên "giao diện admin" (`facts.md`); nhánh này chỉ sửa frontend và tài liệu.

| Chức năng (use case) | Trạng thái | Bằng chứng |
|---|---|---|
| Chặn `/admin/**` theo vai trò | Có trên `main` | `config/SecurityConfig.java:47`; `frontend/src/App.jsx:47` |
| Xem, lọc, tìm, phân trang câu hỏi (UC8) | Có trên `main` | `controller/AdminQuestionController.java:42-53`; `docs/knowledge/flows/admin.md:11` |
| Thêm, sửa, ẩn/xoá câu hỏi (UC8) | Có trên `main` | `AdminQuestionController.java:56-72`; `service/AdminQuestionService.java:80-98` |
| Thống kê tổng quan, lọc ngày, xuất CSV (UC9) | Có trên `main` | `controller/AdminAnalyticsController.java:37,50`; `dto/AnalyticsOverview.java:6-10`; `frontend/src/api/adminAnalytics.js:11,17` |
| Khung QUẢN TRỊ riêng, form câu hỏi dạng hộp thoại, bố cục di động | Đang ở PR #23 | `frontend/src/layouts/AdminLayout.jsx`, `components/Modal.jsx`, `pages/AdminQuestionsPage.jsx` trên nhánh 162 (commit `99f1bb3`, `d4be60c`) |
| API chi tiết một người dùng (UC9) | Có API, thiếu giao diện | `AdminAnalyticsController.java:44`; `flows/admin.md:18` |
| Danh sách người dùng để chọn (UC9 bước 4) | Thiếu | `tech-debt.md:25`; PR #27 mục 1 |
| Khoá, mở khoá tài khoản | Thiếu API và giao diện; đã có cột và đã chặn người bị khoá | `entity/User.java:30`; `security/JwtAuthenticationFilter.java:45` |
| Bật lại câu hỏi đã ẩn (UC8) | Thiếu | `AdminQuestionService.java:97-98` chỉ đặt HIDDEN; `tech-debt.md:25` |
| Tạo tài khoản admin đầu tiên trên môi trường mới | Chưa thấy cách làm | Tài khoản seed bị khoá (`db/migration/V2__seed_questions.sql:14`); không thấy trong `config/`, README, `docs/knowledge/`, `application.yml` |
| Số người dùng không tính tài khoản "Hệ thống" | Sai | `service/AnalyticsService.java:54` đếm cả bảng `users` |
| Xem audit log | Thiếu, đề xuất cắt | Đã ghi log câu hỏi (`AdminQuestionService.java:148`); `tech-debt.md:25` |

UC8, UC9 đọc từ `docs/business/Dac_Ta_Use_Case.docx` (Bảng 4-8, 4-9; chỉ đọc phần lọc theo từ khoá).

### Việc quản trị phải làm (đợt 1b)
1. Danh sách người dùng: tìm, lọc trạng thái, phân trang (AC-24).
2. Màn chi tiết người dùng, bỏ nhận xét AI và khoá file ghi âm khỏi dữ liệu trả cho admin (AC-25).
3. Khoá, mở khoá, thông báo cho người bị khoá, ghi nhật ký (AC-26..30).
4. Bật lại câu hỏi đã ẩn (AC-31).
5. Loại tài khoản "Hệ thống" khỏi số liệu (AC-32).
6. Cách tạo admin đầu tiên (AC-33).

## Ngoài phạm vi
Đã chốt cắt (Q3, 2026-12-10).

| Không làm | Lý do cụ thể | Thay bằng |
|---|---|---|
| Tiếng Anh (#134, #135) | Cần thêm ngân hàng câu hỏi, STT, prompt và một bộ đo riêng; bộ đo hiện có không dùng lại được cho kết luận tiếng Anh | Ghi "hướng phát triển" |
| Realtime / Live API (#143) | Đổi luồng ghi âm → upload → chấm đang có | Ghi "hướng phát triển" |
| Độ tự tin qua giọng nói (#124) | Chưa có chuẩn đối chiếu nên không chứng minh được đúng trước hội đồng | Giữ WPM và từ đệm |
| i18n Vi/En (#149) | Người dùng đích trả lời tiếng Việt; phải dịch và kiểm mọi màn | Chỉ tiếng Việt |
| RAG, cả trong sản phẩm lẫn thử nghiệm | Đổi cách chấm sẽ làm số đo đợt 3 phải đo lại | Ghi "hướng phát triển" |
| TTS phía server FPT.AI (#121 bản gốc) | Thêm nhà cung cấp, khoá, chi phí và lưu file | Trình duyệt tự đọc (D2) |
| Thanh toán, nâng cấp gói | Không có trong bảng UC1–UC9 (`docs/architecture/Doi_Chieu_Thiet_Ke.md`, mục 1) | Ẩn `UpgradePage`, `UpgradeSuccessPage` nếu chỉ là giao diện giả |
| CD tự động (phần CD của #133) | CI đã chạy; deploy tay theo tài liệu (Render tắt auto-deploy) đủ cho đồ án | AC-15 |
| Chạy nhiều instance, thay hàng đợi trong bộ nhớ | ADR-001 giới hạn 1 instance | Giữ 1 instance |
| Màn xem audit log | Các bước UC8, UC9 đã đọc không yêu cầu; không thao tác quản trị nào phải chờ nó | Vẫn ghi log (AC-30), tra trong database khi cần (D7) |
| Admin thêm, sửa, xoá người dùng; đổi vai trò | Người dùng tự đăng ký; PR #27 cũng loại | Khoá, mở khoá |
| Ghi lý do khoá | `audit_logs` chưa có cột; thêm cần migration (PR #27, câu Q3 của tài liệu đó) | Chỉ ghi ai, lúc nào, khoá hay mở |
| Quản lý danh mục ngành, vị trí | Danh mục cố định ở `docs/business/Danh_Muc_Nganh_Vi_Tri.md`; không có trong UC8, UC9 đã đọc | Sửa danh mục cần lập trình viên |
| Admin nghe ghi âm, đọc nhận xét AI của thí sinh | Dữ liệu riêng tư, không cần để theo dõi hoạt động | Chỉ xem số liệu luyện tập |
| Biểu đồ hoặc chỉ số thống kê mới, xuất Excel | Dashboard và CSV đã đáp ứng UC9 | Giữ hiện trạng |

## User stories
- US-1: Là thí sinh, tôi muốn trả lời bằng giọng nói và nhận điểm có dẫn chứng để biết cần sửa gì.
- US-2: Là quản trị viên, tôi muốn quản lý câu hỏi, tài khoản và xem thống kê để vận hành mà không cần lập trình viên.
- US-3: Là thành viên nhóm, tôi muốn mã và tài liệu nằm trên `main` và deploy lại được để không phụ thuộc một máy.
- US-4: Là người trình bày, tôi muốn có số đo, bản demo ổn định và phương án dự phòng để trả lời được hội đồng.

## Tiêu chí nghiệm thu
Thiết bị đích: laptop 1366×768 và điện thoại rộng 390px (D1).

### Đợt 0: gom việc dở
- AC-1 (US-3): Given 29 mục chưa commit, When đợt 0 xong, Then mỗi mục đã vào `main` qua PR có CI xanh, hoặc được ghi là bỏ kèm lý do; không PR nào chứa `.env` hay khoá.
- AC-2 (US-3): Given PR #23, #26, #27 và nhánh 131, 159, When đợt 0 xong, Then mỗi cái đã merge hoặc đóng kèm lý do.
- AC-3 (US-3): Given danh sách ticket chưa Done, When đối chiếu với `main`, Then ticket đã có code và đạt tiêu chí chuyển Done; ticket bị cắt được ghi là không làm.

### Đợt 1: luồng chính
- AC-4 (US-1): Given tài khoản mới trên Chrome với micro thật, When chọn câu hỏi, ghi câu trả lời tiếng Việt 10–180 giây và nộp, Then phiên đạt `SCORED`, hiện transcript, điểm từng tiêu chí, trích dẫn, WPM và từ đệm; đạt 3/3 lần liên tiếp.
- AC-5 (US-1): Given STT hoặc LLM lỗi, từ chối micro, hoặc audio ngoài giới hạn (10–180 giây, ≤10MB), When người dùng thao tác, Then thấy thông báo tiếng Việt nêu việc cần làm; phiên `FAILED` chấm lại được; không màn nào quay vô hạn.
- AC-6 (US-1, US-2): Given mỗi màn gọi API (câu hỏi, kết quả, lịch sử, quản trị gồm cả người dùng), When đang tải, rỗng hoặc lỗi, Then có trạng thái tương ứng; trạng thái lỗi có nút "Thử lại".
- AC-7 (US-1): Given mọi trang và nút thấy được, When bấm lần lượt, Then không có lời gọi trả 404 vì thiếu endpoint và không có chức năng giả.
- AC-8 (US-1, US-2): Given chưa đăng nhập, thí sinh khác, hoặc thí sinh gọi `/admin/**`, When truy cập, Then lần lượt nhận 401, bị từ chối dữ liệu của người khác, 403.
- AC-9 (US-1): Given phiên `SCORED`, When bấm "Nghe phản hồi", Then nghe được tiếng Việt và dừng được; nếu thiết bị không có giọng Việt thì nút bị khoá kèm lời giải thích.
- AC-10 (US-1): Given phiên `SCORED`, When sửa transcript và chấm lại, Then có điểm mới theo transcript đã sửa; hết lượt trong ngày thì báo rõ.

### Đợt 1b: quản trị
- AC-24 (US-2): Given admin đã đăng nhập, When mở mục "Người dùng", tìm theo họ tên hoặc email, lọc `ACTIVE`/`LOCKED` hoặc đổi trang, Then thấy họ tên, email, trạng thái, số phiên, điểm trung bình, lần luyện gần nhất; 20 dòng/trang, người hoạt động gần nhất đứng trước; người chưa luyện hiện "—"; không có kết quả thì báo rỗng; không có tài khoản "Hệ thống".
- AC-25 (US-2): Given danh sách, When chọn một người, Then thấy vai trò, trạng thái, ngày tạo, tổng số phiên, lần gần nhất và tối đa 10 phiên gần đây kèm nội dung câu hỏi, ngành, loại, điểm; phản hồi API không chứa nhận xét AI hay khoá file ghi âm; chưa luyện thì báo rỗng; id không tồn tại hoặc của tài khoản "Hệ thống" trả 404 và giao diện báo không tìm thấy.
- AC-26 (US-2): Given một thí sinh đang đăng nhập, When admin bấm "Khoá" và xác nhận, Then trạng thái thành `LOCKED` và request kế tiếp của người đó nhận 401, bị đưa về đăng nhập; When admin "Mở khoá", Then người đó đăng nhập được ngay, kể cả khi trước đó bị khoá tạm do sai mật khẩu; huỷ ở hộp xác nhận thì không đổi gì.
- AC-27 (US-2): Given admin đổi trạng thái, When mục tiêu là chính mình, một admin khác, tài khoản "Hệ thống" hoặc id không tồn tại, hoặc giá trị trạng thái không hợp lệ, Then lần lượt nhận 409 `CANNOT_LOCK_SELF`, 409 `CANNOT_LOCK_ADMIN`, 404, 404, 400; giao diện báo lỗi tiếng Việt và giữ trạng thái cũ. Đặt đúng trạng thái đang có trả 200, không ghi nhật ký.
- AC-28 (US-1): Given tài khoản `LOCKED`, When đăng nhập đúng mật khẩu, Then nhận 403 `ACCOUNT_DISABLED` và thông báo "tài khoản đã bị khoá, liên hệ quản trị viên"; When sai mật khẩu, Then nhận 401 như tài khoản thường (không lộ email đã đăng ký).
- AC-29 (US-2): Given chưa đăng nhập hoặc là thí sinh, When gọi API danh sách, chi tiết, đổi trạng thái người dùng hoặc bật lại câu hỏi, Then nhận 401 hoặc 403 và dữ liệu không đổi; thí sinh gõ đường dẫn trang quản trị người dùng bị chuyển về `/dashboard`.
- AC-30 (US-2): Given một lần khoá, mở khoá hoặc bật lại câu hỏi thành công, When kiểm `audit_logs`, Then có đúng một dòng ghi admin, đối tượng, hành động, thời điểm; thao tác thất bại không để lại dòng nào.
- AC-31 (US-2): Given câu hỏi "Đã ẩn", When admin bấm "Hiển thị lại", Then câu về "Đang hiển thị" và thí sinh chọn được; câu không còn tồn tại thì báo lỗi và tải lại danh sách.
- AC-32 (US-2): Given database chỉ có tài khoản "Hệ thống", 1 admin và 2 thí sinh, When xem dashboard và xuất CSV, Then tài khoản "Hệ thống" không được tính (tổng số người dùng là 3).
- AC-33 (US-2, US-3): Given database mới trên môi trường deploy, When làm theo tài liệu, Then có một tài khoản admin đăng nhập được; mật khẩu do người làm đặt, không nằm trong repo; làm lại không tạo tài khoản trùng.

### Đợt 2: triển khai
- AC-11 (US-3): Given URL HTTPS công khai, When một máy ngoài nhóm thực hiện AC-4 và tải lại trang ở đường dẫn con, Then đều chạy.
- AC-12 (US-3): Given môi trường đã deploy, When kiểm repo và cấu hình, Then bí mật chỉ nằm ở biến môi trường, không còn tài khoản hay mật khẩu mặc định, link quên mật khẩu trỏ đúng URL công khai.
- AC-13 (US-1): Given đã có phiên và file ghi âm, When server khởi động lại hoặc ngủ rồi thức, Then dữ liệu và audio còn nguyên; phiên đang `PROCESSING` không treo.
- AC-14 (US-4): Given ngày demo, When mất mạng hoặc dịch vụ ngoài lỗi, Then có tài khoản demo với sẵn phiên đã chấm, bản chạy trên máy cá nhân và video quay luồng AC-4; cả ba đã thử ít nhất một lần.
- AC-15 (US-3): Given tài liệu deploy, When thành viên không viết tài liệu làm theo, Then deploy lại được; CI build được image backend.

### Đợt 3: đo và kiểm thử
- AC-16 (US-4): Given bộ đo, When lập báo cáo, Then ghi số mẫu, số lỗi, tên model từng bên; chỉ dùng "mức khớp/nhất quán", không dùng "độ chính xác" khi chưa có chuẩn chuyên gia; model được báo cáo trùng model chạy trên bản deploy, khác thì ghi rõ.
- AC-17 (US-4): Given 4 cấu hình (chấm thẳng, + đối chiếu ý, + quote, + kiểm lỗi), When chạy trên cùng một tập mẫu, Then có bảng so sánh; thiếu quota thì dùng tập con và ghi cỡ mẫu.
- AC-18 (US-4): Given 14 mẫu audio 10–131 giây, When đo trên bản deploy, Then công bố thời gian từng mẫu và số mẫu ≤12 giây; không đạt thì ghi là hạn chế, không bỏ phép đo.
- AC-19 (US-4): Given ít nhất 5 người ngoài nhóm đã đồng ý cho ghi âm, When làm luồng AC-4, Then có bảng lỗi và nhận xét; lỗi chặn luồng được sửa và thử lại.
- AC-20 (US-3): Given luồng đăng nhập, upload, chấm và ghi âm, When CI chạy, Then test backend xanh và frontend có test tự động cho ghi âm/upload và hiển thị kết quả.

### Đợt 4: báo cáo và bảo vệ
- AC-21 (US-4): Given SRS, User_Story, đặc tả use case, Proposal, báo cáo và slide, When đối chiếu với bản deploy theo `fr-matrix.md`, Then không chức năng nào được mô tả là có mà thực tế không có; mục bị cắt được ghi là đã cắt hoặc "hướng phát triển".
- AC-22 (US-4): Given buổi tập, When mỗi thành viên được hỏi về phần mình làm, Then mở đúng file và giải thích được luồng; riêng chấm điểm có hai bài đọc hiểu (hạ bậc quote, làm tròn CORRECTNESS).
- AC-23 (US-2): Given quản trị viên trên bản deploy, When thêm, sửa, ẩn, bật lại câu hỏi, xem một người dùng, khoá rồi mở khoá, Then làm trọn trên giao diện, thí sinh thấy thay đổi, không cần lập trình viên.

## Yêu cầu phi chức năng
- Hiệu năng: AC-18.
- Bảo mật và chi phí: AC-8, AC-12, AC-27..29. Giới hạn hiện có là theo từng user (3 phiên đồng thời, 20 lượt/ngày, `tech-debt.md:9`), không chặn được việc tạo nhiều tài khoản để đốt quota (R2); khoá tài khoản là cách xử lý bằng tay.
- Riêng tư: người dùng được báo trước giọng nói được lưu và gửi cho nhà cung cấp AI; không ghi thời hạn xoá audio (D4); admin không đọc nhận xét, không nghe ghi âm (AC-25).

## Người phụ thuộc
| Người | Cần làm | Chặn |
|---|---|---|
| Giang | Commit/ship; khoá và quota AI; tài khoản Render và AWS; backend đợt 1b; deploy; ablation; xác nhận AnhVuu215 = Tuấn Anh Vũ | Đợt 0, 1b, 2, 3 |
| Tuấn Anh Vũ (AnhVuu215, giả định cùng một người) | PR #23, #26, #27; giao diện đợt 1b và đợt 1; test frontend; lượt đo còn lại; người dùng thử; CLAUDE.md; báo cáo, slide | Đợt 0, 1, 1b, 3, 4 |
| Người IT bên ngoài | Rà khoảng 30 đáp án trong `review_list.csv` | AC-16 |
| Giảng viên | Ngày bảo vệ cụ thể và tiêu chí chấm | Lịch đợt 4 |

## Mặc định áp dụng
| Mã | Mặc định | Hệ quả | Gõ để sửa |
|---|---|---|---|
| D1 (duyệt) | Thiết bị đích: laptop 1366×768, điện thoại 390px, Chrome | Không kiểm Safari, màn khác. Ví dụ: iPhone Safari ghi âm lỗi thì ghi là hạn chế | `D1: thêm Safari iOS` |
| D2 (duyệt) | #121 làm bằng giọng đọc của trình duyệt (đã đề xuất cho Vũ trong `NEXT.md`) | Không tốn phí; giọng tuỳ máy; phải sửa lời gọi endpoint không tồn tại và tài liệu thiết kế có TTS server | `D2: dùng FPT.AI` |
| D3 (duyệt) | Cỡ chữ và mật độ theo bản UI/UX v0.2 (PR #26) | Màn lệch bản này được sửa; không thiết kế mới | `D3: theo Figma <link>` |
| D4 (sửa ở cổng 2) | Không ghi thời hạn xoá audio trong tài liệu và giao diện | Không cấu hình tự xoá | `D4: ghi N ngày` |
| D5 (sửa 2026-12-10) | Nhóm 2 người: Giang và Tuấn Anh Vũ (`docs/Ke_Hoach_Coding.md` mục 2) | Mọi việc chia cho 2 người; có người thứ ba thì giao bớt (design Q1) | `D5: có 3 người` |
| D6 (viết lại theo Q3) | Giữ chức năng đã có; riêng quản trị được bổ sung cho khép kín (đợt 1b) | Ngoài đợt 1b chỉ sửa lỗi, không mở rộng. Ví dụ: ẩn nhầm câu hỏi thì bật lại được | `D6: bỏ <mục đợt 1b>` |
| D7 (mới) | Không làm màn xem audit log | Muốn biết ai đã khoá phải tra database | `D7: làm màn nhật ký` (thêm 1 API, 1 trang) |
| D8 (mới) | Có khoá/mở khoá; không khoá được admin khác | SRS chưa có yêu cầu riêng (PR #27, câu Q2), cần thêm một FR vào tài liệu | `D8: bỏ khoá tài khoản` (còn danh sách và chi tiết) |
| D9 (mới) | Màn người dùng theo cùng khung, bảng, hộp thoại với PR #23; bản 390px cuộn bảng trong khung, trang không cuộn ngang | Không thiết kế kiểu mới. PR #27 có nhắc Figma `InterviewAI-Prototype` trang `admin` | `D9: theo Figma <link>` |

## Giả định

### (a) Đã xác nhận (2026-12-10, người duyệt tại cổng 1)
- Còn 3–8 tuần đến hạn; deploy Render miễn phí + S3; phạm vi cắt và yêu cầu làm đủ chức năng admin; D1–D6.

### (b) Đã kiểm từ nguồn
- Bộ chính 144/144 mẫu cho Gemini và Groq (2026-12-08); bộ cấu tạo 68/98, còn 30 lượt Groq (`facts.md`). Ablation chưa thiết kế.
- Không file chưa commit nào là frontend hay Dockerfile (thông tin từ orchestrator).
- Render miễn phí: web ngủ sau 15 phút, thức khoảng 1 phút, mất file trên đĩa khi ngủ; Postgres hết hạn sau 30 ngày (xem Đối chuẩn web). Với 3–8 tuần còn lại, database tạo ngay có thể hết hạn trước ngày bảo vệ: tạo trong 30 ngày cuối hoặc nâng gói; AC-33 giúp dựng lại admin.
- Biến bắt buộc gồm cả `FPT_AI_API_KEY` dù chưa có TTS (`explore.md`, `AiProperties.java:15`).

### (c) Chưa xác nhận
| Giả định | Ai sửa, ở đâu |
|---|---|
| Ngưỡng 5 người dùng thử, 3/3 lần ở AC-4 | Giang, file này |
| 3 phiên đồng thời, 20 lượt chấm/ngày đủ cho demo | Chỉ trong cấu hình (`app.scoring.*`) |
| Giới hạn audio 10–180 giây, 10MB giữ nguyên | Chỉ trong cấu hình |
| Rubric rubric-v1.0 được giảng viên chấp nhận (#152) | Giảng viên; sửa cần lập trình viên |
| Thông báo lỗi tiếng Việt hiện có và câu mới ở AC-28 | PO; sửa trong code (`tech-debt.md:33`) |
| 20 người dùng/trang, 10 phiên gần đây ở chi tiết | Sửa trong code |
| Người làm đợt 1b: Giang backend, Tuấn Anh Vũ giao diện | Giang, file này |

## Tự phản biện
| Mã | Rủi ro | Cách xử |
|---|---|---|
| R1 | Model mặc định `gemini-3.8-flash` từng trả 503 và `responseSchema` chưa kiểm (`tech-debt.md:15`); bộ đo lại chạy `gemini-3.5-flash` | Thử model thật đầu đợt 1, chốt một model cho cả deploy và báo cáo |
| R2 | Hết quota đúng ngày demo hoặc bị người ngoài dùng hết | AC-14; khoá riêng cho demo; hạn chế chia sẻ URL trước ngày bảo vệ |
| R3 | Đợt 0 dễ xung đột và kéo dài, đợt 1b thêm việc cho Giang | Merge PR #23 trước khi làm giao diện 1b; thiếu thời gian thì làm AC-31..33 trước (nhỏ), rồi AC-24..30 |

## Tự kiểm yêu cầu
| Câu | Kết quả |
|---|---|
| Tính từ có số đo | đạt (AC-4, AC-18, AC-24; "ổn định" đo bằng AC-4, AC-14; "khép kín" đo bằng AC-23) |
| Rỗng, lỗi, đang tải | đạt (AC-5, AC-6, AC-24, AC-25) |
| Kịch bản lỗi có AC hoặc ngoài phạm vi | đạt (AC-5, AC-10, AC-13, AC-14, AC-27, AC-28, AC-31) |
| Kích thước thiết bị | đạt (D1) |
| Cỡ chữ, mật độ | đạt qua mẫu PR #26 (D3) và PR #23 (D9), chưa đọc PR #26 |
| Biểu đồ | đạt: không thêm hay đổi biểu đồ |

## Chưa xác minh
- `docs/business`: FR/UC của SRS, User_Story, đặc tả use case, Proposal đã đối chiếu ở `fr-matrix.md`; tiêu chí chấm môn học chưa có tài liệu (design Q2).
- `docs/knowledge/lessons-learned.md`, `domain-glossary.md`: chưa đọc (trần tool-use).
- `UpgradePage`, `SettingsPage`, `ProfilePage` có backend thật hay không.
- Mã lưu audio S3 đã chạy được hay chưa; đã có tài khoản AWS, Render chưa; chi phí S3.
- CSV hiện có tính tài khoản "Hệ thống" không (PR #27 nói có, mới kiểm phần overview).
- Giá gói trả phí Render, rewrite của static site: chưa tra.
- Không thấy `docs/knowledge/infrastructure.md` (tên miền, máy chủ, tài khoản cloud).

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
- https://render.com/docs/free (tra 2026-12-10): web miễn phí ngủ sau 15 phút không có truy cập, thức khoảng 1 phút, mất thay đổi trên đĩa; 750 giờ/tháng mỗi workspace. Postgres miễn phí hết hạn sau 30 ngày, thêm 14 ngày để nâng cấp rồi bị xoá, 1 GB, không sao lưu. Static site miễn phí.

## Câu hỏi mở
Không còn câu `[BLOCKING]`. Q1, Q2, Q3 đã trả lời (bảng "Quyết định cổng 1"). Không có câu hỏi mới; các lựa chọn còn lại ở D7–D9.
