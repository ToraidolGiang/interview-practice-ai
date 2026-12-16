# Thêm hoặc sửa API và phân quyền

Đọc trước khi động vào `controller/`, `SecurityConfig`, migration quyền. Hệ thống phân quyền hiện tại: `docs/rbac.md`; hợp đồng: `docs/api/openapi.yaml`.

## 1. Thứ tự làm một endpoint
1. **Hợp đồng trước**: sửa `docs/api/openapi.yaml`, rồi `docs/api/API_Spec_Table.md` cho khớp (hai file phải cùng số endpoint; hiện 52).
2. **Controller mỏng**: chỉ nhận request, gọi service, trả DTO; không logic nghiệp vụ (`docs/knowledge/architecture.md`). Kiểm sở hữu phiên chỉ qua `SessionAccess.requireOwned` (404 không có, 403 của người khác).
3. **Lỗi**: ném `ApiException` với mã lỗi; `GlobalExceptionHandler` đổi thành `ErrorResponse{code,message,timestamp,fieldErrors}`. Mã lỗi mới thêm vào `openapi.yaml` (mô tả `ErrorResponse.code`) và `Data_Dictionary.md` nếu là `error_code` (conventions mục 8).
4. **Mã HTTP**: 400 sai dữ liệu, 401 chưa đăng nhập, 403 thiếu quyền, 404 không có (hoặc của người khác với tài nguyên cá nhân), 409 xung đột trạng thái, 429 vượt hạn mức, 202 cho việc chạy nền.
5. **Phân quyền** (mục 2) nếu là `/admin/**` hoặc quyền mới.
6. **Test** theo [testing.md](testing.md) và ma trận ở mục 3.
7. **Tài liệu**: `docs/rbac.md` (bảng permission), `docs/knowledge/flows/*.md` nếu đổi luồng.

## 2. Thêm permission mới (làm đủ cả 4 nơi)
Chi tiết cũng ở `docs/rbac.md` mục "Thêm permission mới":
1. Migration Flyway **mới** (`INSERT INTO permissions`, `INSERT INTO role_permissions` cho role cần); không sửa migration cũ. Mẫu: `V10__users_reset.sql`.
2. Hằng mới trong `security/Permissions.java`.
3. Quy tắc `hasAuthority(Permissions.X)` trong `config/SecurityConfig.java` (quy tắc cụ thể đặt trước quy tắc chung; `/admin/**` còn lại bị `denyAll()`).
4. Bảng permission trong `docs/rbac.md` và ma trận test.

Nguyên tắc:
- Kiểm theo **permission**, không theo tên role; mã quyền chỉ khai báo ở `Permissions`.
- Kiểm ở server; frontend ẩn nút chỉ để tiện dùng.
- Quyền nạp từ CSDL mỗi request (`AuthorityLoader`), không tin claim trong token.
- Mặc định từ chối: đường dẫn `/admin/**` chưa có quy tắc thì 403.
- Role mặc định `CANDIDATE` có quyền ít nhất; quyền thêm phải cấp rõ.
- Thao tác quản trị ghi `AuditLog` (`LOCK`, `UNLOCK`, `ASSIGN_ROLE`, `REVOKE_ROLE`); khóa dòng theo thứ tự id tăng dần để tránh deadlock (`AdminRowLocks`).

## 3. Ma trận test cho mỗi endpoint có quyền
Dùng `AuthorizationIntegrationTest` làm mẫu (kế thừa `AbstractSessionApiTest`, `grantRole`):

| Người gọi | Kỳ vọng | Mẫu |
|---|---|---|
| Không token | 401, body `code=UNAUTHORIZED` | `AuthorizationIntegrationTest` |
| Thí sinh (`CANDIDATE`) gọi `/admin/**` | 403, body `code=FORBIDDEN` | `AuthorizationIntegrationTest` |
| `ADMIN` | 2xx | cùng file, phần ma trận |
| Role tùy biến chỉ có đúng permission đó | được phép; role thiếu permission đó thì 403 | `customRoleCode` trong cùng file |
| Tài nguyên của người khác | 403/404 và **trạng thái dữ liệu không đổi** | `PracticeSessionAccessIntegrationTest` |
| Tài khoản bị khóa | 401 ở request kế tiếp | `AdminUserApiIntegrationTest` |

## 4. Việc dự án chưa làm (đừng giả định đã có)
- `questions.read` và `sessions.own` có trong seed nhưng không được enforce (endpoint thí sinh chỉ cần đăng nhập).
- JWT không mang permission; `isAdmin` ở frontend (`AuthContext.jsx`) và `LoginAuditService` còn dựa cột legacy `users.role`.
- Chưa có API tạo role hay đổi permission của role; chưa có quy tắc "không gán role mạnh hơn mình".
- Chưa có rate limit chung, Postman, Swagger UI, load test. Chi tiết: `docs/reports/Doi_Chieu_Tai_Lieu_Huong_Dan.md` phần B và C.
