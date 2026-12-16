# Interview Practice AI: hướng dẫn cho AI và người làm

Giữ file này ngắn (dưới 150 dòng): chỉ lệnh, ranh giới và mục lục. Chi tiết nằm ở `docs/agents/`; cách bảo trì: `docs/agents/maintaining.md`. `CLAUDE.md` nhập file này.

## Dự án
Luyện phỏng vấn bằng giọng nói, chấm điểm bằng AI. Backend Spring Boot (Java 21, Maven Wrapper, Postgres 16, Flyway), frontend React 19 + Vite, triển khai AWS EC2 bằng Docker Compose. Backend chạy đúng 1 instance (chấm điểm bất đồng bộ trong tiến trình, ADR-001).

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `backend/` | API Spring Boot: `controller/` → `service/` → `repository/`; AI sau interface ở `service/ai/`; migration ở `src/main/resources/db/migration` |
| `frontend/` | React (Vite), CSS Modules; mã lỗi ở `src/constants/scoring.js` |
| `deploy/` | `docker-compose.yml`, `Caddyfile`, script dựng máy và sao lưu (EC2) |
| `docs/` | Tài liệu; mục lục ở `docs/README.md` |
| `specs/` | Hồ sơ từng task làm với AI: yêu cầu (AC), thiết kế, báo cáo test, review |
| `scripts/`, `data/` | Công cụ dữ liệu và đo độ chính xác chấm điểm (Python) |

## Lệnh
```bash
cd backend && ./mvnw -B verify                    # build + toàn bộ test + JaCoCo (cần Postgres qua DATABASE_URL)
cd backend && ./mvnw -B -Dtest=TênClass test      # một class test
cd frontend && npm ci && npm run lint && npm run build   # chưa có npm test
docker compose up --build                         # cả hệ thống cục bộ
```
CI (`.github/workflows/ci.yml`) chạy đúng các lệnh trên; `main` chỉ merge khi `backend` và `frontend` xanh. Chạy hẹp trước (một class, một module), đầy đủ sau.

## Đọc gì trước khi làm
| Khi | Đọc |
|---|---|
| Viết hoặc sửa test backend | `docs/agents/testing.md` |
| Thêm endpoint, đổi quyền, thêm permission | `docs/agents/api-and-rbac.md`, `docs/rbac.md` |
| Thêm hoặc đổi bảng, cột, quyền trong CSDL | `docs/agents/database-migrations.md` |
| Chạm xác thực, dữ liệu nhạy cảm, khóa | `docs/agents/security.md` (có quy tắc dừng) |
| Cập nhật hoặc viết tài liệu | `docs/agents/documentation.md` |
| Việc không nhỏ cần hồ sơ và cổng duyệt | `docs/agents/ai-workflow.md` (lệnh `/devteam:do`) |
| Sửa `AGENTS.md`, `.claude/rules/`, `docs/agents/` | `docs/agents/maintaining.md` |
| Commit, nhánh, PR, review, merge | `CONTRIBUTING.md`, `docs/ci-cd.md` |
| Hiểu hệ thống, thuật ngữ, vì sao thiết kế vậy | `docs/knowledge/README.md` |
| Quy ước code bắt buộc | `docs/knowledge/conventions.md` |
| Đổi API | `docs/api/openapi.yaml` rồi `docs/api/API_Spec_Table.md` |
| Làm giao diện | `frontend/AGENTS.md`, `docs/knowledge/frontend.md`, `docs/Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md` |
| Triển khai, sao lưu, hạ tầng | `docs/Trien_Khai.md`, `docs/knowledge/infrastructure.md` |
| Test, CI/CD, RBAC đã làm tới đâu so với tài liệu hướng dẫn | `docs/reports/Doi_Chieu_Tai_Lieu_Huong_Dan.md` |

Quy tắc theo vùng nạp tự động khi động vào file khớp: `backend/AGENTS.md`, `backend/src/test/AGENTS.md`, `frontend/AGENTS.md`, `.claude/rules/*.md`.

## Quy tắc luôn đúng
- Đổi code thì cập nhật tài liệu liên quan trong cùng PR (bảng ở `docs/agents/documentation.md`).
- Test cho mọi thay đổi; sửa lỗi thì có test tái hiện; ghi mã `AC-n` trong test khi có đặc tả ở `specs/`.
- Trước khi báo xong: chạy lệnh kiểm liên quan. Nói rõ cái gì chưa chạy được; không viết "đã xanh" khi chưa chạy.
- Điều chưa kiểm chứng ghi là "chưa kiểm", không bịa số liệu, tên, đường dẫn.
- Một thông tin một nơi; không chép lại điều đọc được từ code.

## Ranh giới
- **Dừng và báo người duyệt trước khi viết code** nếu thay đổi chạm xác thực, phân quyền, JWT, khóa/bí mật, dữ liệu cá nhân, hoặc có thể mở lỗ hổng. Chi tiết: `docs/agents/security.md`. Kho mã này công khai: không ghi chi tiết lỗ hổng chưa vá vào commit, PR, issue.
- **Hỏi trước:** refactor lớn xuyên nhiều module, thêm dependency, migration phá dữ liệu, đổi hợp đồng API, thao tác triển khai lên máy chủ.
- **Không bao giờ:** commit bí mật (`.env`, khóa); sửa migration Flyway đã có; sửa tay file sinh tự động; thao tác git phá huỷ khi chưa được yêu cầu; `--no-verify`; bỏ test hoặc hạ assert để cho qua.
- Người chịu trách nhiệm cho mọi thay đổi là người duyệt; code do AI viết phải có người xem diff.

## Git
Nhánh `feature/`, `fix/`, `docs/` từ `main`, mở PR, không push thẳng `main`; chi tiết ở `CONTRIBUTING.md`.
- KHÔNG thêm "Co-Authored-By" hay "Generated with ..." của bất kỳ công cụ AI nào (Claude, Codex, ...) vào commit hoặc mô tả PR; không nhắc đến AI trong commit. (Claude Code đã tắt dòng ghi tên này ở `.claude/settings.json`.)
- Commit message mô tả thay đổi, tiếng Việt không dấu như lịch sử hiện có.
