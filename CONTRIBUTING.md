# Đóng góp

Áp dụng cho cả người và công cụ AI. Quy trình chi tiết có sẵn: [docs/Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md](docs/Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md) (mục 13 quy trình 12 bước, mục 18 Git/PR/review) và [docs/ci-cd.md](docs/ci-cd.md). Tệp này là bản tóm tắt, không thay thế chúng.

## Chuẩn bị môi trường
Xem [README.md](README.md) (chạy cục bộ), [backend/README.md](backend/README.md) và [frontend/README.md](frontend/README.md). Cần JDK 21, Node, Docker, một Postgres. Không commit `.env`.

## Quy trình một thay đổi
1. **Nhánh** từ `main` mới nhất: `feature/<tên-ngắn>`, `fix/<tên-ngắn>`, `docs/<tên-ngắn>`. Không push thẳng `main`.
2. **Việc không nhỏ** (nhiều file, đổi API, schema, phân quyền): làm theo [docs/agents/ai-workflow.md](docs/agents/ai-workflow.md): yêu cầu và tiêu chí nghiệm thu (AC) trước, thiết kế được duyệt, rồi mới code.
3. **Code và test** theo [docs/agents/testing.md](docs/agents/testing.md); API và phân quyền theo [docs/agents/api-and-rbac.md](docs/agents/api-and-rbac.md); schema theo [docs/agents/database-migrations.md](docs/agents/database-migrations.md).
4. **Tài liệu cùng PR** theo bảng "Đổi cái gì thì cập nhật cái đó" ở [docs/agents/documentation.md](docs/agents/documentation.md).
5. **Commit** nhỏ, mỗi commit một bước có nghĩa. Thông điệp mô tả thay đổi bằng tiếng Việt không dấu như lịch sử hiện có, có thể mở đầu bằng mã Jira (`DLPVXVTHA-159 ...`). Không thêm dòng `Co-Authored-By` hay "Generated with", không nhắc công cụ AI trong commit hoặc mô tả PR.
6. **Pull Request** vào `main`, điền mẫu trong `.github/pull_request_template.md`: mục tiêu, thay đổi, lưu ý triển khai (migration, quyền mới, cấu hình), cách đã kiểm và điều chưa kiểm.
7. **Tự review diff** như người ngoài (bảng ở mục 18.3 tài liệu quy trình: quyền, SQL, giao dịch, đồng thời, dữ liệu cũ, giao diện, hạn chế). Phát hiện lỗi thì sửa trước khi merge.
8. **CI**: `backend` và `frontend` phải xanh (bắt buộc bởi branch protection); `docker-backend` cũng nên xanh. Hợp nhất sạch, không xung đột.
9. **Merge** bằng merge commit (đúng lịch sử hiện có).
10. **Sau merge**: cập nhật `main` cục bộ; chỉ xóa nhánh mình tạo. CD tự đẩy image lên GHCR; cập nhật máy chủ làm tay theo [docs/Trien_Khai.md](docs/Trien_Khai.md).

## Điều không làm
- Commit bí mật, sửa migration đã có, bỏ hoặc hạ test để cho qua, `--no-verify`.
- Merge khi CI đỏ.
- Ghi chi tiết lỗ hổng chưa vá vào commit, PR hay issue công khai ([docs/agents/security.md](docs/agents/security.md)).
