# Tự soi UI (T2) — engineering-standards §8

Loại màn hình: công cụ làm việc. Thiết bị đích: laptop 1366×768, điện thoại 390×844. Mẫu giao diện: chưa có mẫu (bản nhỏ nhất, indigo #4338ca).
Cách chụp: Chrome headless (CDP) mở thẳng `file://` trang dựng từ `scripts/hoc/fixtures/sample.json`; Playwright MCP không có trong phiên nên không dùng máy chủ HTTP (không mở cổng nào). Ảnh: `ui/*.png`.

| Mục | Kết quả |
|---|---|
| (a) tràn/cuộn ngang | `scrollWidth-clientWidth` = 0 ở cả 1366 và 390, kể cả khi mở ngăn kéo và sau khi tải lại; bảng/code cuộn ngang trong khung riêng. Panel 1366 từng có thanh cuộn ngang (đường dẫn dài) → đã sửa (`overflow-x:hidden`, xuống dòng) |
| (b) khung hình | 1366: menu 240 / nội dung ≤760 / panel 340, nội dung nằm gọn; 390: 1 cột, ngăn kéo menu và panel rộng min(88vw,340) |
| (c) cỡ chữ | thân 16px, chú thích 13–14.5px, code 13.5px; trên 390 không phần tử tương tác nào <40px cao (đo: danh sách rỗng) |
| (d) tương phản | chữ #1f2230 trên trắng; nhãn Vì sao/Ví dụ dùng màu đậm trên nền nhạt; chưa đo bằng công cụ tỉ lệ |
| (e) nhất quán | mọi khối code dùng cùng kiểu số dòng; doccode 3 nhãn 3 màu cố định |
| (f) so mẫu | chưa có mẫu; kém: không có bản in được xem bằng mắt (chỉ có CSS `@media print`), không có icon (dùng ký tự ☰ ✕ ✓ theo design) |

Kiểm hành vi (CDP, 2 kích thước): chip → panel có nguyên văn+số dòng+Mở file gốc+GitHub+Sao chép permalink; PDF → ảnh trang + nút `#page=7`; ảnh trang lỗi → thông báo kèm đường dẫn; ảnh hỏng trong bài → thông báo kèm đường dẫn; lightbox mở/đóng; tìm "ha bac" khớp "Hạ bậc" (0 ms), "zzzz" → "Không tìm thấy"; tiến độ + đáp án đã mở khôi phục sau tải lại; 0 lỗi console, 0 request ngoài `file:`/`data:`.
Chưa kiểm: bản in bằng mắt (G6), `#page=` thật trên Chrome với file PDF thật (G2, thuộc T15).
