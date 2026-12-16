# Tri thức dự án Interview Practice AI

Mục lục và "đọc gì khi làm gì". Mã nguồn backend: `backend/src/main/java/com/example/interviewpractice` (viết tắt `M`).

| Khi làm | Đọc |
|---|---|
| Hiểu tổng thể, layer, hạ tầng | [architecture.md](architecture.md) |
| Sửa luồng chấm điểm / phiên luyện tập | [flows/scoring.md](flows/scoring.md) |
| Viết code mới, test, xử lý lỗi | [conventions.md](conventions.md) |
| Gặp thuật ngữ lạ | [domain-glossary.md](domain-glossary.md) |
| Hiểu vì sao chọn async trong tiến trình + RestClient | [decisions/ADR-001-cham-diem-bat-dong-bo.md](decisions/ADR-001-cham-diem-bat-dong-bo.md) |
| Sửa frontend (api/*, mã lỗi, phân quyền UI) | [frontend.md](frontend.md) |
| Sửa luồng quản trị câu hỏi/thống kê | [flows/admin.md](flows/admin.md) |
| Build/test lỗi lạ | [lessons-learned.md](lessons-learned.md) |
| Biết cái gì chưa làm / chưa xác minh | [tech-debt.md](tech-debt.md) |
| Làm việc với AI: lệnh, cổng duyệt, hồ sơ `specs/` | [../agents/ai-workflow.md](../agents/ai-workflow.md) |
| Hạ tầng đang chạy (EC2, S3, IAM), cập nhật bản deploy | [infrastructure.md](infrastructure.md), `docs/Trien_Khai.md` |
| Phân quyền (role, permission, ma trận) | `docs/rbac.md` |
| CI/CD, branch protection | `docs/ci-cd.md` |

Nguồn đặc tả gốc: `docs/api/openapi.yaml` (OA), `docs/business/Rubric_Cham_Diem.md` (RB), `docs/architecture/Data_Dictionary.md`. Task nền tảng: `specs/AI-PIPELINE/`.

Cập nhật lần cuối: 2026-12-16
