# Viết test backend

Đọc trước khi tạo hoặc sửa file trong `backend/src/test`. Số liệu đối chiếu 2026-12-16: 79 file test, 524 `@Test`; JUnit 5, Mockito, AssertJ, MockMvc.

## Chọn loại test
| Cần kiểm | Loại | Mẫu để bắt chước |
|---|---|---|
| Logic thuần (điểm, ngưỡng, parse) | Unit, không Spring | `service/scoring/ScoreCalculatorTest`, `DeliveryCalculatorTest` |
| Service có phụ thuộc | Unit + mock | `service/QuestionServiceTest` (mock repository, dựng service trong `@BeforeEach`) |
| Endpoint HTTP + DB + quyền | Integration, kế thừa `AbstractSessionApiTest` | `controller/PracticeSessionUploadIntegrationTest`, `AuthorizationIntegrationTest` |
| Chạy nền, đồng thời | Integration có executor thật | `service/EvaluationAsyncIntegrationTest`, `EvaluateConcurrencyTest` |
| Gọi AI/S3 | Unit trên adapter, không gọi dịch vụ thật | `service/ai/GeminiSttClientTest` |

Test integration dùng **Postgres thật** (`DATABASE_URL`; CI có service `postgres:16`), không dùng DB trong bộ nhớ. Test đặt cùng package với lớp được test.

## Quy tắc
1. **Tên test nêu điều kiện và kết quả**, camelCase: `durationOutsideRangeGets400AndKeepsStatus`, `registerRejectsDuplicateEmail`.
2. **Mỗi test kiểm một hành vi**; tách Arrange / Act / Assert bằng dòng trống.
3. **Mock ranh giới ngoài** (`SttClient`, `LlmClient`, `AudioStorage`, `MailService`) bằng `@MockitoBean` hoặc `mock()`; không mock đối tượng thuần. Kiểm "không được xảy ra" bằng `verify(x, never())` (`PasswordResetIntegrationTest`, `PracticeSessionEvaluateIntegrationTest`).
4. **Thời gian** qua `Clock.fixed(...)` (`security/JwtServiceTest`); không `Instant.now()` trong code production.
5. **Chờ bất đồng bộ** bằng vòng lặp có điều kiện thoát và hạn chót rộng (`EvaluationAsyncIntegrationTest`); không `Thread.sleep` cố định dài. Chưa có Awaitility.
6. **Dữ liệu tự tạo, tự dọn**: email `UUID`, dọn trong `@AfterEach` theo thứ tự khóa ngoại (`AbstractSessionApiTest.createFixtures/cleanUp`). Không dựa vào thứ tự chạy test.
7. **Giá trị biên bằng tham số hoá**: `@ParameterizedTest @ValueSource` (`PracticeSessionUploadIntegrationTest`). Biên điểm: 0/6/3,5; 14/15 từ; đúng 50%.
8. **Assert đủ**: trạng thái HTTP **và** `$.code` lỗi **và** tác động lên DB khi có; không chỉ `isOk()`. Test lỗi dùng `assertThrows`/`assertThatThrownBy` kèm `ApiException.code` (`AuthServiceTest`).
9. **Test phân quyền** theo ma trận ở [api-and-rbac.md](api-and-rbac.md).
10. **Sửa lỗi thì viết test tái hiện trước**; test mới phải fail nếu hoàn tác thay đổi.
11. **Có đặc tả `specs/<task>/requirements.md`** thì ghi mã `AC-n` trong Javadoc test (mẫu `AuthorizationIntegrationTest`). Hiện mới 9/79 file làm vậy.
12. **Kiểu assert theo file đang sửa** (AssertJ ở 41 file, JUnit assert ở 31 file); không thêm framework test hay mock mới.
13. Cấu hình test ở `backend/src/test/resources/config/application.yml` dùng giá trị giả; không dùng khóa thật.

## Chạy
```bash
cd backend
./mvnw -B verify                           # toàn bộ test + JaCoCo, giống CI
./mvnw -B -Dtest=QuestionServiceTest test  # một class
```
Cần Postgres và `DATABASE_URL`; trên Windows đặt `JAVA_TOOL_OPTIONS=-Duser.timezone=UTC`. Chạy hẹp trước, đầy đủ sau.

## Trước khi báo xong
- [ ] `./mvnw -B verify` xanh; không `@Disabled`, không bỏ hoặc hạ assert để cho qua.
- [ ] Nói rõ test nào chưa chạy được; không viết "đã xanh" khi chưa chạy.

## Chưa có (đừng giả định)
Test frontend (không có script `test`), ngưỡng JaCoCo, Testcontainers, Postman/Swagger UI/k6, rate limit chung.
