# Migration cơ sở dữ liệu (Flyway)

Đọc trước khi tạo hoặc đổi file trong `backend/src/main/resources/db/migration`. Mô tả schema hiện tại: `docs/architecture/ERD.md`, `Data_Dictionary.md`.

## Quy tắc
1. **Chỉ thêm migration mới**, không sửa migration đã có (đã chạy trên máy người khác và trên EC2). Tên `V<số kế tiếp>__<mo_ta_ngan>.sql`; hiện có V1 đến V11, bản kế tiếp là `V12`.
2. **Flyway chỉ tiến, không lùi.** Rollback mã không lùi schema; sự cố thì khôi phục từ bản sao lưu trước khi deploy (`docs/Trien_Khai.md` mục 5 và 7). Vì vậy migration phải viết sao cho chạy được trên CSDL **đã có dữ liệu**, không chỉ CSDL trống.
3. **Dữ liệu cũ:** thêm cột bắt buộc thì có giá trị mặc định hoặc điền lại dữ liệu trong cùng migration (mẫu `V6__rbac.sql` chuyển mỗi user cũ thành một dòng `user_roles`).
4. **Cấp quyền mới** là một migration `INSERT INTO permissions` và `INSERT INTO role_permissions` (mẫu `V10__users_reset.sql`), kèm hằng ở `Permissions.java` và quy tắc ở `SecurityConfig`; xem `api-and-rbac.md` mục 2.
5. **Cùng PR phải cập nhật** `ERD.md` và `Data_Dictionary.md` (ghi rõ migration nào tạo bảng/cột), rồi `docs/rbac.md` nếu có quyền mới.
6. Bảng chưa có `@Entity` (ba bảng V11) được truy cập bằng `NamedParameterJdbcTemplate`; thêm bảng mới thì chọn một cách và ghi vào `Data_Dictionary.md`.
7. Mọi giá trị đưa vào SQL qua tham số; cột sắp xếp lấy từ danh sách cho phép, không nối chuỗi từ đầu vào người dùng.
8. Cột `users.role` là legacy; quyền thật nạp từ `user_roles`. Đừng đọc quyền từ cột này trong code mới.

## Trước khi báo xong
- [ ] Chạy migration trên Postgres 16 trống **và** trên CSDL có dữ liệu mẫu (`./mvnw -B verify` chỉ phủ trường hợp trống; ghi rõ nếu chưa thử trên dữ liệu có sẵn).
- [ ] Test tích hợp liên quan xanh; không sửa migration cũ để test qua.
- [ ] PR nêu rõ: migration mới, quyền mới cấp cho role nào, ảnh hưởng dữ liệu cũ.
- [ ] Báo trước nếu deploy cần sao lưu thủ công trước khi áp migration.
