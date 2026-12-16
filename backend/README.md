# Backend (Spring Boot, Java 21)

API của Interview Practice AI. Context path `/api`, cổng 8080. Tổng quan dự án, biến môi trường và Docker Compose: xem `../README.md`. Kiến trúc: `../docs/knowledge/architecture.md`.

## Chạy và kiểm thử

Cần **JDK 21** và một PostgreSQL. Dự án dùng Maven Wrapper, không cần cài Maven.

```bash
cp ../.env.example ../.env     # điền giá trị thật, không commit
./mvnw spring-boot:run         # chạy API; Flyway tự áp migration
./mvnw -B verify               # build + toàn bộ test + báo cáo JaCoCo (target/site/jacoco)
```

Test tích hợp dùng PostgreSQL thật qua `DATABASE_URL` (CI dùng service `postgres:16`). Cấu hình test: `src/test/resources/config/application.yml` (khoá giả, không gọi Gemini/S3 thật). Trên Windows đặt `JAVA_TOOL_OPTIONS=-Duser.timezone=UTC` (xem `../README.md`).

## Cấu trúc `src/main/java/com/example/interviewpractice`

| Thư mục | Vai trò |
|---|---|
| `controller/` | Endpoint REST, không chứa logic nghiệp vụ |
| `service/` | Nghiệp vụ; `service/ai/` (STT, LLM), `service/storage/` (S3), `service/scoring/` (tính điểm thuần) |
| `repository/`, `entity/` | Truy cập CSDL (Spring Data JPA) |
| `dto/`, `validation/` | Hợp đồng request/response, kiểm dữ liệu vào |
| `security/` | JWT, nạp quyền từ CSDL (`AuthorityLoader`), hằng permission (`Permissions`) |
| `config/` | `SecurityConfig`, executor chấm điểm, cấu hình AI/AWS, `Clock` |
| `exception/` | `ApiException`, `GlobalExceptionHandler` (`ErrorResponse`) |

Migration CSDL: `src/main/resources/db/migration` (Flyway, chỉ tiến, không sửa migration cũ).

## Tài liệu liên quan
- Phân quyền: `../docs/rbac.md`
- Hợp đồng API: `../docs/api/openapi.yaml`, `../docs/api/API_Spec_Table.md`
- Luồng chấm điểm: `../docs/knowledge/flows/scoring.md`
- Triển khai và sao lưu: `../docs/Trien_Khai.md`
- CI/CD: `../docs/ci-cd.md`
