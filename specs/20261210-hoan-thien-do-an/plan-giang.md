# Kế hoạch làm việc của Giang (23 WP, issue #28–#68)

Nguồn: `tasks.md` (đã duyệt cổng 2, ngày 2026-12-10). Chỉ sắp thứ tự và chỉ ra chỗ kẹt; không đổi phạm vi, không đổi hợp đồng.
Tải: tổng ngân sách tool-use các WP của Giang ≈ 505 (gồm T25, T28 có điều kiện = 45; T36 tính 1 lỗi). Đây là cận trên theo `tasks.md`, chưa đo thực tế.

## Đường găng (nếu trượt thì cả nhóm trượt)
T1 → T3 → T23 → T24 → (cổng 1 + cổng 1b) → T27 → T34 → T41.
Hai nút Giang phải mở sớm cho Tuấn Anh: **T1** (#28) và **T8** (#35, hợp đồng openapi để làm giao diện admin bằng mock).

## Thứ tự làm

### Giai đoạn A: mở khoá (ngay bây giờ)
| Thứ tự | WP | Issue | Chờ gì | Ghi chú |
|---|---|---|---|---|
| 1 | T1 ship 29 mục chưa commit, 3 PR (**tài liệu `docs/api` trước, ngày đầu**; rồi code; rồi bộ đo) | #28 | — | PR tài liệu mở khoá T8; cả T1 chặn T3, T6, T12, T17, T30. Kiểm không có `.env`/khoá; ghi âm trong `data/eval` chỉ commit khi đã được phép. |
| 2a | T3 merge nhánh 131 và 159 | #31 | T1 | Kiểm `mvnw` không bị CRLF trong image. |
| 2b | T23 thử deploy (spike) | #50 | T3 hoặc build từ nhánh 131 | Chạy song song T3. Cấu hình: Auto-Deploy Off; database bản bỏ đi, ghi ngày hết hạn. |
| 2c | T31 chạy nốt 30 lượt Groq | #58 | quota ngày Groq hồi | Chạy được ngay trên máy có cache. Exit 4 thì dừng, không lặp lệnh. |
| 3 | T8 PR hợp đồng `openapi.yaml` | #35 | chỉ PR tài liệu của T1 | Đọc thẳng nhánh PR #27, không chờ T4 (#32) của Tuấn Anh. |
| 4 | T6 chạy giọng thật 3 phiên, chốt model | #33 | T1 | Cần ghi âm thật, 3 sessionId `SCORED` liên tiếp. |
| 5 | T17 loại tài khoản "Hệ thống" | #44 | T1 | Nhỏ, độc lập. |
| 5 | T12 test ma trận quyền | #38 | T1 | Nhỏ, độc lập. |

### Giai đoạn B: backend quản trị và sửa lỗi
| WP | Issue | Chờ gì | Ghi chú |
|---|---|---|---|
| T15 AuditService, bật lại câu đã ẩn | #42 | T8 | |
| T16 đăng nhập 403 `ACCOUNT_DISABLED` | #43 | T8 | Làm sau T15 trong cùng ngày vẫn được, khác file. |
| T11 sửa lỗi backend từ T6 (và T7) | #37 | T6; lỗi từ T7 khi Tuấn Anh có bảng | Bắt đầu ngay khi T6 có bảng lỗi. |
| T18 danh sách người dùng, khoá/mở | #45 | T15, T17 | Phải có test token cũ nhận 401, trạng thái sai trả 400. |
| T19 chi tiết người dùng bằng DTO riêng | #46 | T17 | Cùng `AnalyticsService` với T17, không làm song song. |
| T30 thiết kế ablation 4 cấu hình | #57 | T1, T3 | Làm xen, không chặn ai. |

Cổng đợt 1b: test AC-24..32 xanh; kịch bản AC-23 chạy trọn trên local, ghi `EV/dot1b-quan-tri.md`.

### Giai đoạn C: triển khai
| WP | Issue | Chờ gì |
|---|---|---|
| T24 tài liệu triển khai | #51 | T23 |
| T25 CORS, biến base URL (chỉ khi rewrite không đạt) | #52 | T23, T13 |
| T28 mail qua API HTTPS (chỉ khi cổng 2525 không đạt) | #55 | T23 |
| T27 deploy bản chính thức | #54 | cổng 1, cổng 1b, T24 (T26 #53 của Tuấn Anh không chặn; deploy tay) |

### Giai đoạn D: đo, sửa lỗi, tổng duyệt
| WP | Issue | Chờ gì |
|---|---|---|
| T33 chạy ablation, viết bảng số | #60 | T6, T30, T31 |
| T34 đo độ trễ 14 mẫu trên bản deploy | #61 | T27 |
| T36 sửa lỗi chặn luồng (phần backend, mỗi lỗi một PR kèm test) | #63 | T35 của Tuấn Anh |
| T40 hai bài đọc hiểu code chấm điểm | #67 | cổng 1b |
| T41 tổng duyệt cùng Tuấn Anh | #68 | T36, T39, T40, T29 |

## Việc cần Giang tự đồng ý (không giao agent làm thay)
- Lần đầu deploy lên môi trường thật (T27).
- Xoá database thử trước khi tạo database chính thức (T27).
- Mọi thao tác tốn tiền.
- Duyệt danh sách mục sửa trong tài liệu cam kết do Tuấn Anh làm (T5).

## Rủi ro và cách giảm
| Rủi ro | Cách giảm |
|---|---|
| T1 trượt thì kéo cả T3, T6, T8, T12, T17, T30 | Làm đầu tiên; chia 3 PR để có phần merge sớm (code trước). |
| Quota Groq ngày (exit 4) làm T31 dở dang | Chạy khi quota hồi, không lặp lệnh; T33 chỉ cần T31 xong, không chặn ai khác. |
| Cổng 2525 hoặc rewrite của Render không đạt | T25, T28 đã dự trù; kết luận từ T23 quyết định có làm không. |
| Hạn database miễn phí hết trước ngày bảo vệ | T41 kiểm hạn, đổi database sớm theo QĐ2 trong `design.md`. |
| Còn ≤ 4 tuần | Áp bước cắt 1–3 trong `design.md` ngay từ giai đoạn A. |

## Cần xác nhận (chưa có đáp án, ảnh hưởng thứ tự)
- Ngày bảo vệ, tiêu chí chấm, có được sửa SRS không (hỏi giảng viên). Quyết định T5 và mức cắt.

## Quy tắc làm việc với Tuấn Anh
- Mọi PR đều review chéo (chuẩn Google eng-practices). Phản hồi đầu trong vài giờ, tối đa 1 ngày làm việc; PR nhỏ, một WP một PR; CI lo lint/build/test.
- Chờ review thì làm WP khác. Vắng hơn 1 ngày: báo trước và thoả thuận tự merge, ghi lý do vào issue.
- Lỗi backend do Tuấn Anh gặp (T7, T35) nhận qua issue nhãn `backend`, sửa dần.
