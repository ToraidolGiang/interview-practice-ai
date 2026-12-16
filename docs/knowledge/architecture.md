# Kiến trúc

## Tổng quan
Web API monolithic (Spring Boot, Java 21), 3 layer Controller -> Service -> Repository, PostgreSQL + Flyway. Người dùng luyện trả lời phỏng vấn bằng giọng nói; hệ thống STT, chấm theo rubric bằng LLM và trả điểm. Chấm điểm chạy bất đồng bộ (202 + polling). Chỉ đúng với **1 instance** (xem ADR-001).

## Thành phần AI/lưu trữ (adapter / port)
Mọi lệnh gọi ngoài nằm sau interface để test bằng `@MockitoBean`.

```mermaid
flowchart LR
  C[PracticeSessionController] --> PS[PracticeSessionService]
  C --> ES[EvaluationService]
  PS --> AS[[AudioStorage]] --> S3[S3AudioStorage / AWS S3]
  ES -->|execute| EX[scoringExecutor]
  EX --> SP[ScoringPipeline]
  SP --> AS
  SP --> STT[[SttClient]] --> G1[GeminiSttClient]
  SP --> LS[LlmScorer] --> LLM[[LlmClient]] --> G2[GeminiLlmClient]
  SP --> DM[[DeliveryMetricsProvider]] --> DC[DeliveryCalculator]
  SP --> SC[ScoreCalculator + QuoteValidator]
  SP --> W[ScoreResultWriter]
```

| Thành phần | Trách nhiệm | Vị trí (`M/`) |
|---|---|---|
| Port + adapter AI | STT, LLM, retry đúng 1 lần (`OneRetry`), ghi `ApiUsage` | `service/ai/` |
| Lưu audio | `AudioStorage` -> S3, khóa do server sinh | `service/storage/` |
| Chấm điểm thuần | `ScoreCalculator`, `RubricConfig`, `QuoteValidator`, Delivery | `service/scoring/` |
| Điều phối | `EvaluationService` (submit), `ScoringPipeline` (worker), `SessionRecoveryRunner` | `service/` |
| Executor | `scoringExecutor` (core 2 / max 4 / queue 20, `AbortPolicy`) | `config/AsyncConfig.java` |
| Cấu hình | `AiProperties`, `AudioProperties`, `AwsProperties`, `S3Config`, `GeminiHttpConfig` | `config/` |

## Quy tắc phụ thuộc
- Controller không chứa logic; kiểm sở hữu phiên chỉ qua `SessionAccess.requireOwned` (404 không tồn tại, 403 của người khác).
- Phần tính điểm (`service/scoring`) thuần, không I/O.
- Không thêm lệnh gọi mạng trực tiếp trong service: đi qua port.

## Cross-cutting
- Auth: JWT. `config/SecurityConfig.java` kiểm quyền theo permission bằng `hasAuthority(Permissions.X)`; `/admin/**` cần permission tương ứng, còn lại `anyRequest().authenticated()`. Quyền không nằm trong token mà nạp từ bảng `user_roles` mỗi request (`AuthorityLoader`, `JwtAuthenticationFilter`), nên đổi role có hiệu lực ngay. Chi tiết: `docs/rbac.md`.
- Lỗi: `ApiException` + `GlobalExceptionHandler` -> `ErrorResponse{code,message,timestamp,fieldErrors}`; multipart quá cỡ/thiếu part -> 400 `VALIDATION_ERROR`.
- Giờ: `Clock` bean (`config/ClockConfig.java`) cho mọi mốc thời gian.

## Hạ tầng & môi trường
Biến môi trường: xem `.env.example` và README. Test dùng `backend/src/test/resources/config/application.yml` với giá trị giả (không gọi Gemini/S3 thật).

Triển khai: một máy AWS EC2 (`t3.small`, Singapore) chạy Docker Compose trong `deploy/`. Không dùng Render. Chi tiết máy, địa chỉ, bí mật, sao lưu: [infrastructure.md](infrastructure.md) và `docs/Trien_Khai.md`.

```mermaid
flowchart LR
  U[Trình duyệt] -->|HTTPS 443| CD[Caddy: web]
  CD -->|/ : tệp tĩnh React| FE[(frontend build)]
  CD -->|/api/*| BE[backend Spring Boot :8080]
  BE --> PG[(Postgres 16, volume pgdata)]
  BE --> S3[(AWS S3: audio + backups/)]
  BE --> GM[Gemini STT/LLM]
  BE -.->|tuỳ AI_PROVIDER| GQ[Groq LLM]
  CR[cron 02:17] -->|pg_dump| S3
  GH[GitHub Actions: CI] -.->|CD đẩy image| GHCR[(GHCR)]
```

Caddy tự xin chứng chỉ Let's Encrypt; backend chỉ có 1 instance (ADR-001). CD tự động chỉ đẩy image lên GHCR; cập nhật máy chủ làm tay (`docs/Trien_Khai.md` mục 7).

## Điểm nóng & rủi ro
Đơn instance; `durationSeconds` do client khai; phụ thuộc độ trễ Gemini. Chi tiết: [tech-debt.md](tech-debt.md).

Cập nhật lần cuối: 2026-12-16
