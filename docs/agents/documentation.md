# Viết và giữ tài liệu khớp với code

## Tài liệu nằm đâu
| Loại | Ở đâu | Ví dụ |
|---|---|---|
| Tri thức hệ thống (đúng với code hiện tại) | `docs/knowledge/` | kiến trúc, quy ước, luồng, hạ tầng, nợ kỹ thuật |
| Hướng dẫn thao tác cho AI và người làm | `docs/agents/` | testing, API và phân quyền, migration |
| Hợp đồng và dữ liệu | `docs/api/`, `docs/architecture/` | `openapi.yaml`, ERD, Data Dictionary |
| Yêu cầu gốc | `docs/business/` | SRS, use case, rubric |
| Vận hành | `docs/Trien_Khai.md`, `docs/ci-cd.md`, `docs/rbac.md` | |
| Hồ sơ từng task (có AC, thiết kế, báo cáo test) | `specs/<task-id>/` | xem `ai-workflow.md` |
| Bằng chứng, báo cáo, lịch sử | `docs/reports/`, `docs/tien-do/`, `docs/bao-cao-giai-doan/` | không sửa theo code hiện tại, chỉ thêm |
| Chuẩn bị bảo vệ | `docs/bao-ve/`, `docs/hoc-bu/` | |

## Đổi cái gì thì cập nhật cái đó (cùng PR)
| Đổi | Cập nhật |
|---|---|
| Endpoint, mã lỗi, DTO | `docs/api/openapi.yaml` rồi `API_Spec_Table.md` (cùng số endpoint); mã lỗi mới thêm vào mô tả `ErrorResponse.code` |
| Bảng, cột, index | migration mới, `ERD.md`, `Data_Dictionary.md` |
| Permission, role | `docs/rbac.md`, ma trận test |
| Hạ tầng, biến môi trường, cách deploy | `docs/knowledge/infrastructure.md`, `docs/Trien_Khai.md`, `.env.example` |
| Pipeline CI/CD | `docs/ci-cd.md` |
| Luồng chấm điểm, quản trị | `docs/knowledge/flows/*.md` |
| Điều biết là còn thiếu | `docs/knowledge/tech-debt.md` |
| Thêm, đổi tên, xóa tài liệu | mục lục: `docs/README.md`, `AGENTS.md` (bảng "Đọc gì") |

## Cách viết
- Tiếng Việt; giữ nguyên thuật ngữ kỹ thuật và tên code, tên API.
- **Một thông tin một nơi**: nơi khác chỉ trỏ tới (ví dụ số liệu hạ tầng chỉ ở `infrastructure.md`).
- Khẳng định về code kèm `file:dòng` hoặc tên lớp/hàm; điều chưa kiểm ghi "chưa kiểm", không viết như đã chạy.
- Ghi ngày ở đầu hoặc cuối file ("Cập nhật 2026-12-16, đối chiếu với ..."); số dòng có thể lệch khi code đổi, nên kèm tên symbol.
- Không để bí mật (khóa, mật khẩu, token) trong tài liệu; xem `security.md`.
- Tài liệu sinh từ nguồn khác (ví dụ `API_Spec_Table.md` từ `openapi.yaml`) thì ghi rõ nguồn; hiện **chưa có script sinh** nên khi đổi nguồn phải sửa tay cả hai.
- File `.docx`, `.pdf` là bản xuất; sửa nguồn (`.md`) trước, xuất lại sau. Tài liệu môn học của giảng viên không đưa vào kho công khai.
