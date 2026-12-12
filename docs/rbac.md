# Phân quyền RBAC

## Mô hình bảng (migration `V6__rbac.sql`)
- `roles(id, code, name)`: vai trò, mã duy nhất (`CANDIDATE`, `ADMIN`).
- `permissions(id, code, description)`: quyền dạng `tainguyen.hanhdong`, mã duy nhất.
- `user_roles(user_id, role_id)`: User - Role nhiều-nhiều, khóa chính kép, xóa user thì xóa dòng (CASCADE).
- `role_permissions(role_id, permission_id)`: Role - Permission nhiều-nhiều, khóa chính kép.
- Cột `users.role` (V1) được giữ để tương thích; nguồn sự thật về quyền là `user_roles`. Migration đã chuyển
  mỗi user cũ thành đúng một dòng `user_roles` theo `users.role`.

## Permission x Role (dữ liệu seed)
| Permission | Ý nghĩa | CANDIDATE | ADMIN |
|---|---|---|---|
| `questions.read` | Xem và chọn câu hỏi luyện tập | có | có |
| `sessions.own` | Luyện tập, nộp bài, xem lịch sử của chính mình | có | có |
| `questions.write` | Tạo, sửa, xóa câu hỏi (`/admin/questions`) | | có |
| `questions.restore` | Khôi phục câu hỏi (`POST /admin/questions/{id}/restore`) | | có |
| `analytics.read` | Thống kê, xuất báo cáo (`/admin/analytics/**`) | | có |
| `users.read` | Danh sách người dùng (`GET /admin/users`) | | có |
| `users.lock` | Khóa/mở khóa tài khoản (`PATCH /admin/users/{userId}/status`) | | có |
| `roles.manage` | Gán/thu hồi role | | có |

Hiện `/admin/**` kiểm 5 permission có endpoint (`questions.write`, `questions.restore`, `analytics.read`,
`users.read`, `users.lock`). `roles.manage` đã seed nhưng chưa có endpoint; `questions.read`
và `sessions.own` được nạp vào authority nhưng các endpoint thí sinh hiện chỉ yêu cầu đăng nhập, quyền sở hữu
phiên vẫn kiểm ở service (`SessionAccess`, `HistoryService`). `/admin/**` chưa có quy tắc riêng bị từ chối.

## Cách hoạt động
1. `JwtAuthenticationFilter` đọc JWT chỉ để biết user là ai, rồi nạp user từ CSDL ở mỗi request; user không
   `ACTIVE` coi như chưa đăng nhập (401).
2. `AuthorityLoader` chạy một truy vấn (`UserRepository.findRoleAndPermissionCodes`) lấy mọi role và permission,
   tạo authority `ROLE_<code>` cho mỗi role và một authority cho mỗi mã permission. Quyền không lấy từ claim JWT,
   nên đổi role/permission trong CSDL có hiệu lực ở request kế tiếp.
3. `SecurityConfig` gắn permission vào đường dẫn bằng `hasAuthority(Permissions.X)`: thiếu quyền trả 403
   `FORBIDDEN`, chưa đăng nhập trả 401 `UNAUTHORIZED`. Kiểm ở filter chain nên chạy trước khi controller đọc body.
4. Đăng ký mới (`AuthService.register`) chỉ nhận role `CANDIDATE`.

## Thêm permission mới
1. Migration Flyway mới: `INSERT INTO permissions` và `INSERT INTO role_permissions` cho role cần có (không sửa
   migration cũ).
2. Thêm hằng vào `security/Permissions.java`.
3. Gắn quy tắc `hasAuthority(Permissions.X)` trong `SecurityConfig` (quy tắc cụ thể đặt trước quy tắc chung).
4. Cập nhật bảng trên và test: ma trận trong `AuthorizationIntegrationTest` (không token, CANDIDATE, ADMIN,
   role tuỳ biến chỉ có permission đó) cho cả trường hợp được phép và bị từ chối.

## Nguyên tắc
- Least privilege: role mặc định (`CANDIDATE`) chỉ có quyền thí sinh; quyền thêm phải cấp rõ.
- Kiểm ở server; frontend ẩn nút chỉ để tiện dùng, không phải biện pháp bảo mật.
- Kiểm theo permission, không theo tên role; mã quyền chỉ khai báo ở `Permissions`.
- Quyền nạp từ CSDL mỗi request, không tin claim trong token.

## Khóa/mở khóa người dùng (`PATCH /admin/users/{userId}/status`)
- Khóa chính mình: 409 `CANNOT_LOCK_SELF`; khóa người có role `ADMIN` (theo `user_roles`): 409 `CANNOT_LOCK_ADMIN`.
  Hai kiểm tra này chỉ áp dụng khi yêu cầu `LOCKED`; mở khóa không bị chặn.
- Tài khoản "Hệ thống" không có trong danh sách và trả 404 khi thao tác.
- Mỗi lần đổi thật ghi AuditLog `LOCK`/`UNLOCK` (entityType `USER`); khóa có hiệu lực ở request kế tiếp (401).
