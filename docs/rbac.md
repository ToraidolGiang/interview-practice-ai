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
| `roles.manage` | Xem role và gán/thu hồi role (`GET /admin/roles`, `PUT /admin/users/{userId}/roles`) | | có |
| `audit.read` | Xem Nhật ký thao tác (`GET /admin/audit-logs`, `/admin/audit-logs/admins`), migration V8 | | có |
| `scoring.read` | Xem Cấu hình chấm điểm (`GET /admin/scoring-config`), migration V8 | | có |
| `monitoring.read` | Xem trang Giám sát (`GET /admin/monitoring`), migration V9 | | có |
| `scoring.retry` | Chấm lại hàng loạt phiên lỗi (`POST /admin/monitoring/retry-failed`), migration V9 | | có |
| `users.reset` | Gửi email đặt lại mật khẩu cho người dùng (`POST /admin/users/{userId}/password-reset`), migration V10 | | có |
| `operations.manage` | Thông báo cho ứng viên, giới hạn chấm điểm, lịch sử đăng nhập quản trị (`/admin/announcements`, `/admin/limits`, `/admin/login-events`), migration V11 | | có |

Hiện `/admin/**` kiểm 12 permission, mỗi permission đều đã có endpoint (`questions.write`, `questions.restore`,
`analytics.read`, `users.read`, `users.lock`, `roles.manage`, `audit.read`, `scoring.read`, `monitoring.read`,
`scoring.retry`, `users.reset`, `operations.manage`); `questions.read`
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

## Đồng thời giữa các admin
- Khóa/mở khóa và đổi vai trò khoá (FOR UPDATE) cả hàng người thực hiện lẫn hàng đích theo thứ tự id tăng dần
  trước khi ghi audit (`AdminRowLocks`), nên hai admin thao tác lên nhau không thể deadlock.
- Lưới an toàn: lỗi khoá dòng/deadlock của DB (`PessimisticLockingFailureException`) trả 409 `CONCURRENT_UPDATE`.
- Khoá admin vốn bị chặn (`CANNOT_LOCK_ADMIN`) nên không làm giảm số admin ACTIVE; `LAST_ADMIN` áp dụng khi gỡ role.

## Quản lý vai trò (`roles.manage`)
- `GET /admin/roles`: mọi role kèm permission của nó (ma trận quyền).
- `PUT /admin/users/{userId}/roles` body `{"roleCodes": [...]}`: thay toàn bộ tập role của người dùng.
  - 400 nếu `roleCodes` rỗng (người dùng phải còn ít nhất 1 role) hoặc có mã không tồn tại; 404 nếu người dùng
    không có hoặc là tài khoản "Hệ thống"; 409 `CANNOT_REVOKE_OWN_ADMIN` nếu admin tự bỏ role `ADMIN` của mình; 409 `LAST_ADMIN` nếu gỡ role `ADMIN` làm hệ thống không còn admin ACTIVE nào (đếm sau khi áp dụng, trong cùng transaction, rollback nếu vi phạm).
  - Đồng bộ cột cũ `users.role`: `ADMIN` nếu có role `ADMIN`, ngược lại `CANDIDATE` (role tuỳ biến tính là CANDIDATE).
  - Audit (cột `audit_logs.detail`, migration V7): mỗi role thêm ghi `ASSIGN_ROLE`, mỗi role bỏ ghi `REVOKE_ROLE`,
    entityType `ROLE_ASSIGNMENT`, entityId là người bị đổi, detail ghi role và tập role trước/sau. Tập không
    đổi: 200, không ghi log. Thay đổi có hiệu lực ở request kế tiếp vì quyền nạp từ CSDL mỗi request.
- Tạo role mới hoặc đổi permission của role vẫn làm bằng migration (chưa có API), xem mục dưới.

## Lưu ý an toàn khi thêm role tuỳ biến
`roles.manage` cho phép gán bất kỳ role nào (kể cả ADMIN) cho bất kỳ người dùng, gồm cả chính mình, trừ việc tự bỏ role ADMIN của mình. Hiện chỉ role ADMIN có `roles.manage` và `users.lock`, và chưa có API tạo role hay đổi permission của role (làm bằng migration), nên chưa thành lỗ hổng. Nếu sau này cho phép role tuỳ biến giữ `roles.manage`, phải bổ sung quy tắc: không được gán role có nhiều quyền hơn chính mình.
