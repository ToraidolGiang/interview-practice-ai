# Mục lục tài liệu

Bắt đầu từ [knowledge/README.md](knowledge/README.md) nếu muốn hiểu hệ thống để làm việc; các thư mục khác là tài liệu nguồn và hồ sơ.

| Thư mục / file | Nội dung | Khi nào đọc |
|---|---|---|
| `agents/` | Hướng dẫn thao tác cho AI và người làm: viết test, API và phân quyền, migration, bảo mật, tài liệu, quy trình AI, bảo trì hướng dẫn (mục lục ở `../AGENTS.md`) | Trước khi viết code, test, migration |
| `knowledge/` | Kiến trúc, quy ước, luồng, thuật ngữ, hạ tầng, nợ kỹ thuật | Trước khi sửa code |
| `business/` | Đề xuất dự án, SRS, đặc tả use case, user story, rubric chấm điểm, danh mục ngành/vị trí | Hiểu yêu cầu gốc |
| `architecture/` | Kiến trúc hệ thống (docx), ERD, từ điển dữ liệu, đối chiếu thiết kế | Đổi schema, bảo vệ thiết kế |
| `api/` | `openapi.yaml` (nguồn), `API_Spec_Table.md`, đề xuất API tài khoản | Đổi hoặc gọi API |
| `design/` | Thiết kế UI/UX | Làm giao diện |
| `Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md` (+ `.pdf`) | Quy trình thiết kế UX/UI (Figma, Claude) và phát triển frontend/backend của Tuấn Anh (PR #114, đã merge) | Làm giao diện, trình bày quy trình |
| `diagrams/` | Sơ đồ drawio và ảnh xuất | Trình bày |
| `rbac.md` | Role, permission, cách thêm quyền | Đổi phân quyền |
| `Trien_Khai.md`, `ci-cd.md` | Triển khai EC2, sao lưu, rollback; CI/CD và branch protection | Deploy, sửa pipeline |
| `tien-do/` | Bản bàn giao tiến độ, kế hoạch coding, hướng mở rộng | Xem lịch sử và kế hoạch |
| `bao-cao-giai-doan/`, `hoc-bu/` | Báo cáo theo giai đoạn; tài liệu học bù | Báo cáo, ôn lại |
| `bao-ve/` | Câu hỏi và sổ tay bảo vệ, đọc hiểu code chấm điểm | Chuẩn bị trình bày |
| `reports/`, `anh-chup/` | Báo cáo thiết kế, đối chiếu tài liệu hướng dẫn với code, ảnh minh chứng | Bằng chứng |

Hồ sơ từng task làm với AI nằm ngoài `docs/`, ở `../specs/<task-id>/`.

Nguyên tắc: một thông tin một nơi. Hợp đồng API chỉ ở `openapi.yaml`; số liệu hạ tầng chỉ ở `knowledge/infrastructure.md`. Đổi code thì cập nhật tài liệu cùng PR.
