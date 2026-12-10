# Review thiết kế: Lộ trình hoàn thiện đồ án — Lăng kính: AC, an toàn (phân quyền, khoá, bí mật, deploy), khả thi
Ngày 2026-12-10. Đã đọc: requirements.md, design.md, impact.md, tasks.md. Không đọc code.
Kết luận: **REQUEST_CHANGES** (1 MAJOR, sửa bằng tài liệu, không đổi kiến trúc)

## Phát hiện
- D1 [MAJOR] (tin cậy 85) design.md:41 (QĐ2) + tasks.md:148,169,212 — Quy trình "nếu ngày demo vượt ngày tạo + 30 thì tạo database mới và khôi phục" không làm được như viết: chính design ghi "1 database mỗi workspace" (design.md:37,203) và gói miễn phí "không sao lưu". Muốn tạo database mới phải **xoá database cũ trước**, khi đó bản dump là bản duy nhất. Kịch bản: lịch 8 tuần, T23 hoặc T27 (W4) tạo database, T35 có dữ liệu người dùng thử ở W5–W6, demo W8 vượt 30 ngày; dump lỗi hoặc thiếu thì mất tài khoản demo và dữ liệu thử (AC-14, AC-19) mà không quay lại được. Database của T23 ở W1 cũng chiếm chỗ duy nhất. — Đề xuất sửa: (1) QĐ2 ghi rõ đổi database theo thứ tự: dump → khôi phục thử vào Postgres local và chạy app đăng nhập được → Giang đồng ý xoá → xoá → tạo → khôi phục → đổi `DATABASE_URL` → kiểm admin và tài khoản demo. (2) T23 ghi database spike là bỏ đi; ghi ngày hết hạn vào `infrastructure.md`. (3) T24 có mục này; T41 kiểm ngày hết hạn trước demo (đã có), thêm bước làm sớm nếu còn dưới 7 ngày.
- D2 [MINOR] (tin cậy 80) design.md:116, requirements.md:83 — Render mặc định tự deploy khi nhánh được nối có commit mới. Thiết kế chỉ tắt auto-deploy ở đợt 4, trong khi đã cắt CD và nói "deploy tay". Kịch bản: merge một PR trong buổi người dùng thử (T35) làm server khởi động lại, phiên đang chấm thành `FAILED SERVER_RESTART`; PR của bất kỳ ai cũng lên môi trường công khai mà không cần Giang đồng ý (tasks.md:7). — Đề xuất: T24/T27 chọn deploy tay (tắt auto-deploy) ngay từ bản chính thức, hoặc nối Render với một nhánh `deploy` riêng.
- D3 [MINOR] (tin cậy 80) design.md:88, impact.md C-1 — Mật khẩu database nằm trong query của `DATABASE_URL`: phải mã hoá ký tự đặc biệt và lộ cùng URL nếu thư viện nào in URL ra log. Spring Boot đọc `SPRING_DATASOURCE_USERNAME`/`SPRING_DATASOURCE_PASSWORD` từ env mà không sửa code. — Đề xuất: tài liệu T24 dùng 3 biến (URL không có thông tin đăng nhập + 2 biến), T23 thử.
- D4 [NIT] design.md:144-147 — Bước cắt 7 (chi tiết người dùng) làm hỏng cả AC-23 ("xem một người dùng"), không chỉ AC-25; danh sách "Không cắt" bỏ sót AC-23, AC-24 dù Q3 yêu cầu quản trị khép kín. Thêm AC-23 vào câu "chỉ áp khi Giang duyệt".

## Đối chiếu AC
| AC | WP | Trạng thái |
|---|---|---|
| 1–3 | T1–T4 | đủ |
| 4–10 | T6, T7, T9–T14 | đủ (AC-10 chỉ kiểm tay ở T6; lỗi sửa qua T11) |
| 11–15 | T23–T29 | đủ; xem D1, D2 |
| 16–20 | T14, T30–T36 | đủ; ablation đứng đầu danh sách cắt, hợp lý |
| 21–23 | T37–T41 | đủ; xem D4 |
| 24, 26, 27, 29, 30 | T18, T20 (+T15 audit) | đủ; thứ tự kiểm 400→404→409 self→409 admin→no-op đúng AC-27 |
| 25 | T17, T19, T22 | đủ; DTO riêng loại `audioUrl`, `feedback` |
| 28 | T16, T21 | đủ; giữ 429 trước, sai mật khẩu vẫn 401, không lộ email |
| 31, 32, 33 | T15, T21, T17, T24, T27 | đủ |

## Kiểm tra rủi ro (design.md:234-236)
- Phân quyền: endpoint mới dưới `/admin/**` (đã chặn theo role đọc từ DB), test 401/403 từng endpoint (T15, T18). Không khoá được chính mình hay admin khác nên không thể mất hết admin. Đạt.
- Khoá tài khoản: filter đọc DB nên chặn ngay; khoá dòng `findByIdForUpdate` tuần tự với đăng nhập; mở khoá xoá `lockedUntil`, `failedLoginCount`; audit cùng transaction. Token cũ dùng lại sau mở khoá đã chấp nhận có ghi nợ. Đạt.
- Bí mật: chỉ env Render; admin đầu tiên bằng `UPDATE` không đưa mật khẩu vào repo, chạy lại không trùng; soát `.env`, khoá, ghi âm trước T1. Đạt, xem D3.
- Deploy: lần đầu cần Giang đồng ý (tasks.md:7); có rollback 2 bản và dump. Xem D1, D2.
- Chia WP: cùng wave không chung file (kiểm `App.jsx`, `AnalyticsService`, `client.js` đều nối bằng phụ thuộc). Khả thi với danh sách cắt.

## Ngoài phạm vi (ghi nhận)
- QĐ4-D ghi link đặt lại mật khẩu (có token) ra log là hành vi có sẵn; nếu dùng thì giới hạn người xem log Render.
