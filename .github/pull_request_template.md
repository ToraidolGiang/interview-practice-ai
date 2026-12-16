## Mục tiêu
<!-- Giải quyết vấn đề gì; liên kết task hoặc mã Jira nếu có -->

## Thay đổi
- Backend:
- Frontend:
- Tài liệu:

## Lưu ý khi triển khai
<!-- Migration mới (số V), quyền mới cấp cho role nào, biến môi trường mới, ảnh hưởng dữ liệu cũ. Ghi "Không" nếu không có. -->

## Đã kiểm
<!-- Lệnh đã chạy (./mvnw -B verify, npm run lint, npm run build), kiểm tay trên trình duyệt, cỡ màn hình -->

## Chưa kiểm
<!-- Điều chưa chạy hoặc chưa xác minh; không để trống nếu có -->

## Danh sách kiểm
- [ ] CI xanh (`backend`, `frontend`, `docker-backend`)
- [ ] Test mới ghi mã AC (nếu có đặc tả trong `specs/`), mỗi lỗi sửa có test tái hiện
- [ ] Tài liệu cập nhật cùng PR (API, schema, rbac, knowledge) theo `docs/agents/documentation.md`
- [ ] Không có bí mật trong diff; commit không nhắc công cụ AI
- [ ] Đã tự đọc lại diff (quyền, SQL, giao dịch, đồng thời, dữ liệu cũ)
