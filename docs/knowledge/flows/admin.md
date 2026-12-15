# Luồng: Quản trị (ADMIN)

## Mục đích & tác nhân
ADMIN xem tổng quan hoạt động, quản lý ngân hàng câu hỏi và tài khoản, xem nhật ký thao tác và cấu hình chấm điểm. Người không phải ADMIN mở `/admin/*` thấy trang 403 (`pages/ForbiddenPage.jsx`, qua `RequireAdmin` trong `auth/RequireAuth.jsx`); chặn thật ở backend bằng permission (`config/SecurityConfig.java`).

## Điểm vào (theo Figma InterviewAI-Prototype, trang `admin`)
Vỏ chung `layouts/AdminLayout.jsx`: header QUẢN TRỊ, 4 mục Tổng quan · Quản lý câu hỏi · Nhật ký thao tác · Cấu hình chấm điểm, menu tài khoản (Tài khoản quản trị, Về trang ứng viên, Đăng xuất có xác nhận), footer riêng.
- `/admin` -> `pages/AdminOverviewPage.jsx`: chọn ngành (tham số `industry` cho overview, breakdown, export: chỉ tính phiên luyện câu thuộc ngành và lượt gọi AI của các phiên ấy; tổng người dùng, tài khoản mới và bảng Hoạt động người dùng không lọc theo ngành vì tài khoản không có ngành; export có ngành chỉ liệt kê người đã luyện ngành đó), chọn khoảng (Hôm nay / Tuần này / Tháng này / Tuỳ chọn, tuần bắt đầu thứ Hai), Xuất CSV, 4 ô số liệu, lượt luyện theo ngày, lượt gọi AI, điểm TB theo tiêu chí, phiên chấm lỗi; khối `pages/AdminUserActivity.jsx` (tìm, lọc, Xem chi tiết mở `AdminUserDetail` ngăn phải, Khoá/Mở khoá). API `GET /admin/analytics/overview` + `/breakdown` (bắt buộc from, to; tối đa 366 ngày), `GET /admin/users`.
- `/admin/questions` -> `pages/AdminQuestionsPage.jsx`: chip Tổng/Đang hiển thị/Đã ẩn (`GET /admin/questions/stats`), lọc từ khoá, ngành, vị trí, độ khó, loại, trạng thái; cột Lượt luyện (`practiceCount`, kèm số phiên lỗi) và Điểm TB (`averageScore`). Khối `pages/QuestionInsightsPanel.jsx` "Câu hỏi cần chú ý" (`GET /admin/questions/insights` theo đúng ngành, vị trí đang lọc ở bảng; nằm dưới thanh lọc; 3 câu mỗi danh sách, nhớ trạng thái thu gọn trong localStorage; bấm câu để mở form Sửa). Nút "Nhập CSV" mở `pages/QuestionImportDialog.jsx` (`POST /admin/questions/import`, dryRun rồi nhập thật).
- `/admin/monitoring` -> `pages/AdminMonitoringPage.jsx` (mục "Giám sát"): `GET /admin/monitoring` (7/30/90 ngày, tự làm mới 15 giây khi tab đang hiện): hàng đợi chấm hiện tại (đang chấm, phiên chấm lâu nhất so với ngưỡng PROCESSING_TIMEOUT, worker và hàng đợi của executor, phiên lỗi 24 giờ, số phiên chấm lại được), chất lượng chấm, độ trễ TB/p95 và chi phí AI theo dịch vụ và theo ngày; nút "Chấm lại phiên lỗi" gọi `POST /admin/monitoring/retry-failed` (tối đa 20 phiên mới nhất, không trừ hạn mức ngày của người dùng, hàng đợi đầy thì trả phiên về FAILED mã cũ). Quyền `monitoring.read`, `scoring.retry` (V9).
- `/admin/audit-logs` -> `pages/AdminAuditLogPage.jsx`: `GET /admin/audit-logs` (q, action, adminId, from) và `/admins` cho bộ lọc.
- `/admin/scoring-config` -> `pages/AdminScoringConfigPage.jsx`: `GET /admin/scoring-config`, chỉ xem.
- `/admin/account` -> `pages/AdminAccountPage.jsx`: `GET /account`, `PUT /account/profile`, `PUT /account/password` (thẻ đổi mật khẩu `components/ChangePasswordCard.jsx` dùng chung với Cài đặt ứng viên).
- Đường dẫn cũ `/admin/users`, `/admin/analytics` chuyển về `/admin`.

## Quy tắc & ràng buộc
- Câu đã có phiên (`practiceCount > 0`): nút "Ẩn" + hộp xác nhận vàng; chưa có: "Xoá" + "Xoá vĩnh viễn" đỏ. Cả hai gọi `DELETE /admin/questions/{id}`, backend tự quyết ẩn hay xoá (kể cả khi vừa có phiên mới). Câu đã ẩn: "Hiện lại" (`POST /restore`).
- Form thêm/sửa có ô Trạng thái (Hiển thị / Ẩn), gửi `status` trong body. Hiện lại qua PUT cần permission `questions.restore` (`AdminQuestionService.requireRestorePermission`).
- Đáp án tham chiếu bắt buộc với câu Kỹ thuật **ở frontend** (theo Figma); backend vẫn cho phép trống để không chặn sửa câu cũ chưa có đáp án.
- Nhật ký: `audit_logs.entity_label` lưu nội dung câu hỏi / email lúc thao tác (V8), nên dòng DELETE vẫn đọc được; `detail` mô tả thay đổi (trường đã sửa, "Hiển thị → Ẩn", số phiên khi ẩn...). Ẩn câu đã có phiên ghi `HIDE` (trước V8 ghi `DELETE`).
- Cấu hình chấm điểm đọc từ hằng số bộ chấm (`ScoringConfigService`): ngưỡng WPM và từ đệm là bảng dữ liệu `DeliveryCalculator.WPM_BANDS` / `FILLER_BANDS`, đổi ở một chỗ thì trang tự đổi.
- Đổi mật khẩu: sai mật khẩu hiện tại cộng `failed_login_count` như đăng nhập sai, đủ 5 lần khoá tạm 15 phút (429 `ACCOUNT_LOCKED`).
- Ngân hàng câu hỏi nâng cao: chọn nhiều câu trên trang (bỏ chọn khi đổi trang hoặc bộ lọc) rồi Ẩn / Hiện lại / Xoá qua `POST /admin/questions/bulk` (mỗi câu một transaction, tối đa 200); "Xuất CSV" theo bộ lọc qua `GET /admin/questions/export` (cùng định dạng file nhập, dấu nháy chống công thức được bộ nhập bỏ đi khi đọc lại, nên xuất rồi nhập lại khớp nguyên văn); trong form Sửa có "Xem trước như ứng viên", "Nhân bản thành câu mới" (mở form Thêm điền sẵn, câu trùng vẫn bị chặn) và "Xem lịch sử thay đổi" (`GET /admin/audit-logs?entityId=`).
- Nhập CSV: backend tự đọc CSV (`util/CsvParser`, RFC 4180, không thêm thư viện), bắt buộc UTF-8 (báo lỗi rõ khi Excel lưu ANSI), tối đa 1 MB / 500 câu; dòng lỗi bị bỏ qua, dòng hợp lệ lưu trong một transaction, mỗi câu một dòng nhật ký CREATE (detail có "Nhập từ CSV"). Kiểm trùng với CSDL bằng một truy vấn theo `md5(content)` như chỉ mục `uq_questions_position_content`. Câu Kỹ thuật thiếu đáp án tham chiếu là lỗi khi nhập (khác form sửa, nơi backend cho trống).
- Vai trò: phần "Vai trò" trong ngăn Chi tiết người dùng (`RolesEditor` trong `AdminUserDetail.jsx`) dùng `GET /admin/roles` và `PUT /admin/users/{id}/roles`; cấp/thu hồi Quản trị viên phải xác nhận; ô Quản trị viên của chính mình bị khoá (backend chặn 409 CANNOT_REVOKE_OWN_ADMIN, LAST_ADMIN).
- Ngăn phải của `components/Modal` (`placement="right"`) cao tối thiểu bằng màn hình và dài theo nội dung, backdrop cuộn (trước đây `align-items: stretch` làm nội dung dài tràn ra ngoài nền).
- Thông báo thành công: `components/Toast.jsx` (nền đậm góc trên phải, tự ẩn 4,5 giây); id tạo bằng `makeToast` (không dùng `Date.now` trong render).

## Lỗi & trường hợp biên
- 400 `fieldErrors` -> dưới từng ô; 409 `DUPLICATE_QUESTION` -> lỗi dưới ô Nội dung, form giữ nguyên; 404 (câu/người dùng đã mất) -> báo lý do rồi tải lại; 403 -> "không có quyền", không đăng xuất.
- Tìm kiếm dùng `ILIKE`: không phân biệt hoa thường với chữ ASCII, nhưng chữ tiếng Việt có dấu phải đúng hoa/thường (CSDL locale C).

## Test hiện có
- Backend: `AdminMonitoringIntegrationTest` (số liệu, chấm lại, hàng đợi đầy), `AdminQuestionBankIntegrationTest` (hàng loạt, xuất rồi nhập lại, lịch sử theo câu), `AdminIndustryFilterIntegrationTest` (lọc ngành ở Tổng quan và câu cần chú ý), `AdminQuestionImportIntegrationTest` (nhập CSV, câu cần chú ý, roleCodes), `CsvParserTest`, `AdminFigmaApiIntegrationTest` (lọc/đếm câu hỏi, ẩn qua PUT, nhật ký, cấu hình chấm, breakdown, tài khoản), `AdminQuestionServiceTest`, `QuestionApiIntegrationTest`, `AdminAnalyticsIntegrationTest`.
- Frontend: không có test tự động; kiểm tay trên trình duyệt ở 1366px và 390px (iframe) ngày 2026-12-16.

Cập nhật lần cuối: 2026-12-16
