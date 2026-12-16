# Interview Practice AI

[![CI](https://github.com/ToraidolGiang/interview-practice-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/ToraidolGiang/interview-practice-ai/actions/workflows/ci.yml)
[![CD](https://github.com/ToraidolGiang/interview-practice-ai/actions/workflows/cd.yml/badge.svg)](https://github.com/ToraidolGiang/interview-practice-ai/actions/workflows/cd.yml)

Nền tảng luyện phỏng vấn xin việc tích hợp AI (tiếng Việt là ngôn ngữ chính, mở rộng tiếng Anh ở giai đoạn sau).

## Tech Stack

| Layer | Công nghệ | Ghi chú |
|---|---|---|
| Backend | Spring Boot (Java 21) — Web MVC, Data JPA, Security | Security dùng cho JWT + RBAC |
| Frontend | React (Vite) | Ghi âm qua MediaRecorder API |
| Database | PostgreSQL | Schema quản lý bằng Flyway; điểm từng tiêu chí rubric lưu ở bảng `score_criteria` |
| STT + LLM | Gemini: `gemini-3.5-transcribe` (STT, chế độ VERBATIM giữ từ đệm), `gemini-3.8-flash` (chấm điểm) | Qua `generateContent`; đổi bằng `GEMINI_STT_MODEL`/`GEMINI_LLM_MODEL` |
| TTS | FPT.AI Text-to-Speech | Giọng tiếng Việt bản địa |
| Object Storage | AWS S3 | Lưu file ghi âm câu trả lời |
| Auth | JWT | Token 24h; quyền (RBAC) nạp từ CSDL mỗi request qua `user_roles`, xem `docs/rbac.md` |
| Deploy | Docker Compose trên AWS EC2 (một máy) | Caddy (HTTPS, phục vụ frontend, proxy `/api`) + backend + Postgres 16; deploy tay, xem `docs/Trien_Khai.md` |
| Tools | Git (GitHub), Jira, Postman | |

Kiến trúc: Web API monolithic, 3-layer (Controller – Service – Repository); các dịch vụ AI (STT/LLM/TTS) tách theo Adapter Pattern trong `service/adapter/` (cùng MailService, FileStorageService); chấm điểm chạy bất đồng bộ (202 + polling). Chi tiết đầy đủ xem `docs/knowledge/architecture.md` (kèm sơ đồ triển khai), `docs/architecture/Kien_Truc_He_Thong.docx`; schema CSDL xem `docs/architecture/ERD.md` và `Data_Dictionary.md`.

## Cấu trúc repo

```
interview-practice-ai/
├── backend/    # Spring Boot API
├── frontend/   # React (Vite)
├── docs/
│   ├── architecture/  # Kiến trúc hệ thống, ERD, từ điển dữ liệu
│   ├── business/      # User Story, đặc tả use case, project proposal, rubric
│   ├── diagrams/      # Use case/activity/sequence/class diagram (.drawio.xml)
│   ├── api/           # Đặc tả API (openapi.yaml, API_Spec_Table.md)
│   ├── design/        # Thiết kế UI/UX
│   ├── knowledge/     # Tri thức dự án: kiến trúc, quy ước, luồng, hạ tầng, nợ kỹ thuật
│   ├── tien-do/       # Bàn giao tiến độ, kế hoạch coding, hướng mở rộng
│   ├── bao-ve/        # Câu hỏi và sổ tay bảo vệ
│   ├── README.md      # Mục lục tài liệu
│   ├── rbac.md        # Phân quyền
│   ├── ci-cd.md       # CI/CD và branch protection
│   └── Trien_Khai.md  # Triển khai EC2, sao lưu, rollback
├── deploy/     # docker-compose, Caddyfile, script dựng máy và sao lưu (EC2)
├── specs/      # Hồ sơ từng task làm với AI: yêu cầu, thiết kế, báo cáo test, review
└── scripts/
```

## Chạy local

### Backend

Yêu cầu **JDK 21** cài sẵn (dự án dùng Maven Wrapper nên không cần cài Maven hệ thống).

```bash
cd backend
cp ../.env.example ../.env   # điền giá trị thật, không commit file này
# export các biến trong .env vào shell, hoặc cấu hình trong IDE
./mvnw spring-boot:run
```

Biến môi trường (xem `.env.example`; không commit `.env`):

| Biến | Bắt buộc | Ghi chú |
|---|---|---|
| `DATABASE_URL`, `JWT_SECRET` | có | |
| `GEMINI_API_KEY` | có | STT + chấm điểm LLM |
| `GEMINI_BASE_URL`, `GEMINI_STT_MODEL`, `GEMINI_LLM_MODEL` | không | Có mặc định; tên model mặc định chưa xác minh với API thật |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | có | Lưu audio lên S3 |
| `AWS_REGION`, `AWS_S3_BUCKET` | không | Có mặc định |

**Windows: múi giờ JVM.** Máy đặt múi giờ `Asia/Saigon` làm PostgreSQL 16 từ chối kết nối (không nhận tên múi giờ này). Đặt trước khi chạy backend/test:

```powershell
$env:JAVA_TOOL_OPTIONS = "-Duser.timezone=Asia/Ho_Chi_Minh"   # hoặc UTC
```

Cần đúng **JDK 21** (`java -version`); JDK khác làm build lỗi.

### Frontend

```bash
cd frontend
npm install
npm run dev
```


## Chạy bằng Docker Compose

Dựng backend và PostgreSQL bằng một lệnh (cần Docker):

```bash
cp .env.example .env   # điền JWT_SECRET (bắt buộc) và khóa AI nếu cần; không commit .env
docker compose up --build
```

Backend chạy ở `http://localhost:8080/api`. Audio lưu cục bộ (`AUDIO_STORAGE=local`) trong volume `audio`, dữ liệu DB trong volume `pgdata`. `DATABASE_URL` do compose tự đặt trỏ tới dịch vụ `db`. Dừng và xóa dữ liệu: `docker compose down -v`.

## CI/CD

- **CI** (`.github/workflows/ci.yml`): chạy khi push lên `main` và với mọi Pull Request; build + test backend (Maven, Postgres), lint + build frontend.
- **CD** (`.github/workflows/cd.yml`): chạy sau khi CI kết thúc trên nhánh `main`; chỉ khi CI thành công mới build Docker image backend và đẩy lên GitHub Container Registry với tag `latest` và `sha-<7 ký tự commit>`.
- Image: `ghcr.io/toraidolgiang/interview-practice-ai-backend`. CD dùng `GITHUB_TOKEN` có sẵn, không cần secret thêm.

Luồng: push/PR → CI (build, test) → merge vào `main` và CI xanh → CD đẩy image lên GHCR.
