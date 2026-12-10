# ADR-002: Cách triển khai bản công khai (Render miễn phí + S3)

- Trạng thái: **Proposed** (2026-12-10)
- Liên quan: `specs/20261210-hoan-thien-do-an/design.md`; ADR-001 (1 instance)

## Bối cảnh
Frontend gọi `/api` tương đối (`frontend/src/api/client.js:4`), backend chưa bật CORS (`config/SecurityConfig.java:37-38`) và có context-path `/api`. Render miễn phí: 0.1 CPU / 512 MB, ngủ sau 15 phút, đĩa mất khi ngủ, Postgres hết hạn sau 30 ngày, chặn SMTP 25/465/587 (https://render.com/docs/free, tra 2026-12-10).

## Quyết định
1. Static Site (frontend) rewrite `/api/*` sang Web Service (backend Docker), sau đó `/*` về `/index.html`. Chỉ áp dụng sau khi thử đạt trên Render; không đạt thì tách origin và thêm CORS.
2. Database: Render Postgres miễn phí. Đổi database trước khi hết hạn theo thứ tự: dump, khôi phục thử ở local, người quyết đồng ý, xoá, tạo, khôi phục, đổi biến, kiểm đăng nhập (gói miễn phí chỉ 1 database). Thông tin đăng nhập database nằm ở `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`, không nằm trong `DATABASE_URL`.
3. Audio: S3 (code đã có), bucket riêng cho bản deploy.
4. Mail: SMTP qua cổng không bị chặn (thử 2525); không đạt thì API HTTPS của nhà cung cấp.

5. Deploy tay: Auto-Deploy = Off cho cả hai dịch vụ (mặc định của Render là On Commit, https://render.com/docs/deploys, tra 2026-12-10).

## Phương án đã loại
- Đóng gói frontend vào Spring Boot: vướng context-path `/api`, phải đổi tiền tố mọi controller, matcher bảo mật và test.
- Lưu audio trên đĩa máy chủ: mất file khi ngủ. Lưu trong Postgres: chiếm giới hạn 1 GB, phải viết code mới.

## Hệ quả
- Không đổi code nếu rewrite đạt; phụ thuộc hành vi rewrite mà tài liệu Render chưa mô tả (method, kích thước, thời gian chờ).
- Đúng 1 instance; khởi động nguội phải được đánh thức trước demo.
