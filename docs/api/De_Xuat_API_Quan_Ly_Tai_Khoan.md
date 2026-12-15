# Đề xuất API: quản lý tài khoản cho admin

- Trạng thái: **đã hiện thực** (12/2026). Hợp đồng chính thức nằm ở `docs/api/openapi.yaml` (`/admin/users`, `/admin/users/{userId}/status`); khi lệch nhau thì theo `openapi.yaml`. Tài liệu này giữ lại làm lịch sử đề xuất.
- Khác đề xuất khi làm: tham số tìm kiếm của `GET /admin/users` là `q` (không phải `keyword`). Q1 chốt là không cho khoá admin khác (`409 CANNOT_LOCK_ADMIN`).
- Ngày: 30/11/2026. Người đề xuất: Tuấn Anh. Người duyệt hợp đồng: Giang.
- Thiết kế liên quan: Figma `InterviewAI-Prototype`, trang `admin` (Tổng quan, Chi tiết người dùng, Xác nhận khoá/mở khoá).

## 1. Hiện trạng trên `main`

| Thứ | Hiện trạng |
|---|---|
| `GET /admin/analytics/users/{userId}` | Có |
| `users.status` = `ACTIVE`/`LOCKED` | Có, đã thực thi ở `AuthService` (đăng nhập) và `JwtAuthenticationFilter` (token đang dùng bị từ chối) |
| API danh sách người dùng, đổi trạng thái | Không có |
| `audit_logs` | Có, mới ghi thao tác câu hỏi; `action` và `entity_type` là chuỗi nên **không cần migration** |

## 2. Phạm vi

Làm: danh sách người dùng, xem chi tiết, khoá, mở khoá, ghi nhật ký.
Không làm: thêm, sửa, xoá người dùng; đổi vai trò.

## 3. API

Tất cả cần quyền ADMIN (`/admin/**` đã được `SecurityConfig` chặn).

### 3.1 `GET /admin/users`

| Tham số | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `keyword` | string, tối đa 200 | | Khớp họ tên hoặc email, không phân biệt hoa thường |
| `status` | `ACTIVE` \| `LOCKED` | tất cả | |
| `page`, `size` | như tham số `Page`, `Size` có sẵn | 0, 20 | |

Sắp xếp: hoạt động gần nhất trước, người chưa luyện xếp cuối, trùng thì theo email.

`200` (cùng dạng `PageResponse`):

```json
{
  "content": [
    {
      "id": "uuid",
      "fullName": "Nguyễn Văn A",
      "email": "a@example.com",
      "role": "CANDIDATE",
      "status": "ACTIVE",
      "createdAt": "2026-09-02T03:00:00Z",
      "totalSessions": 28,
      "averageScore": 84.5,
      "lastPracticeAt": "2026-10-27T07:32:00Z"
    }
  ],
  "page": 0, "size": 20, "totalElements": 1, "totalPages": 1
}
```

`averageScore` và `lastPracticeAt` là `null` khi chưa có dữ liệu. Số liệu tính trên toàn bộ thời gian.

### 3.2 `PATCH /admin/users/{userId}/status`

Body: `{ "status": "LOCKED" }` hoặc `{ "status": "ACTIVE" }`.
`200`: schema `User` sau khi đổi.

| Quy tắc | Chi tiết |
|---|---|
| Gọi lặp | Đặt đúng trạng thái đang có thì trả `200`, không ghi nhật ký |
| Mở khoá | Đồng thời xoá `lockedUntil` và đặt `failedLoginCount = 0` (đăng nhập sai lúc đang bị khoá vẫn cộng bộ đếm) |
| Tự khoá mình | `409 CANNOT_LOCK_SELF` |
| Khoá admin khác | `409 CANNOT_LOCK_ADMIN` (xem câu hỏi Q1) |
| Nhật ký | Cùng transaction: `action` = `LOCK` hoặc `UNLOCK`, `entity_type` = `USER`, `entity_id` = userId |

Lỗi khác: `400 VALIDATION_ERROR`, `401`, `403`, `404 NOT_FOUND`.

### 3.3 Mở rộng `GET /admin/analytics/users/{userId}`

Ngăn kéo "Chi tiết người dùng" cần thêm:

- `role`, `status`, `createdAt`.
- Trong `recentSessions`: `questionContent`, `industry`, `questionType` (hiện chỉ có `questionId`).

**Đề xuất bỏ khỏi phản hồi này `feedback` và `audioUrl`.** Hiện API trả `PracticeSessionResponse` đầy đủ, gồm nhận xét của AI và khoá file ghi âm. Thiết kế và quy tắc B2 của UC9 hướng tới việc admin chỉ xem số liệu luyện tập. Nên dùng một schema riêng, ví dụ `AdminRecentSession`: `id`, `status`, `totalScore`, `startedAt`, `questionContent`, `industry`, `questionType`. Frontend hiện chưa gọi API này nên đổi lúc này không làm hỏng màn nào.

## 4. Tài khoản hệ thống

`V2__seed_questions.sql` tạo tài khoản "Hệ thống" (`00000000-0000-0000-0000-000000000001`, `ADMIN`, `LOCKED`) làm `created_by` cho câu hỏi seed. Đề xuất:

- Không trả trong `GET /admin/users`.
- `PATCH` và xem chi tiết trả `404`.
- Kiểm thêm: `totalUsers` ở `/admin/analytics/overview` và file CSV hiện đang tính cả tài khoản này.

## 5. Thông báo đăng nhập khi bị khoá

Hiện người bị admin khoá nhận `401` "email hoặc mật khẩu không đúng". Đề xuất:

| Trường hợp | Phản hồi |
|---|---|
| `LOCKED` và **mật khẩu đúng** | `403 ACCOUNT_DISABLED`, "Tài khoản của bạn đã bị tạm khoá, vui lòng liên hệ quản trị viên" |
| `LOCKED` và mật khẩu sai | Giữ `401` như hiện tại |

Chỉ báo khi mật khẩu đúng để không lộ email nào đã đăng ký. Mã mới phải khác `ACCOUNT_LOCKED` (đang dùng cho khoá tạm 15 phút). Frontend thêm câu thông báo ở `LoginPage`, Figma cần thêm một frame đăng nhập tương ứng.

## 6. Ảnh hưởng

- Người đang đăng nhập bị khoá: request kế tiếp bị từ chối, frontend đăng xuất theo xử lý `401` sẵn có.
- Phiên đang chấm dở của người bị khoá: đề xuất để chạy tiếp, không xử lý riêng.
- `openapi.yaml`: tăng phiên bản, thêm mã lỗi vào mô tả `ErrorResponse.code`.

## 7. Kiểm thử tối thiểu

1. CANDIDATE gọi hai API mới nhận `403`.
2. Lọc `keyword`, `status`, phân trang; không có tài khoản hệ thống.
3. Khoá rồi dùng token cũ bị từ chối; mở khoá rồi đăng nhập được ngay.
4. Tự khoá mình, khoá admin khác, khoá tài khoản hệ thống đều bị chặn.
5. Mỗi lần đổi trạng thái thật ghi đúng một dòng `audit_logs`.
6. `403 ACCOUNT_DISABLED` chỉ xuất hiện khi mật khẩu đúng.

## 8. Câu hỏi cần chốt

| # | Câu hỏi | Đề xuất mặc định |
|---|---|---|
| Q1 | Có cho khoá admin khác không? | Không |
| Q2 | Khoá tài khoản có thuộc phạm vi đồ án không? SRS chưa có yêu cầu FR riêng, use case đăng nhập có nhắc | Có, thêm một FR |
| Q3 | Có cần ghi lý do khoá không? `audit_logs` chưa có cột | Chưa cần |
| Q4 | Ai làm phần backend? | Giang (theo phân vai); frontend do Tuấn Anh |
