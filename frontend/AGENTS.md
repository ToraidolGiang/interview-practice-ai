# Frontend (React 19 + Vite)

Đọc [docs/knowledge/frontend.md](../docs/knowledge/frontend.md) (cấu trúc, mã lỗi, phân quyền UI) và quy trình thiết kế và phát triển giao diện ở [docs/Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md](../docs/Quy_Trinh_Thiet_Ke_Va_Phat_Trien.md) (mục 10 đến 14), thiết kế màn hình ở `docs/design/Thiet_Ke_UI_UX.md`.

- Chạy: `npm run dev` (proxy `/api` tới backend), `npm run dev:mock` (mock Prism theo `docs/api/openapi.yaml`).
- Kiểm trước khi báo xong: `npm run lint` và `npm run build`. **Chưa có test tự động** (không có script `test`): ghi rõ phần nào chưa kiểm tay.
- Hợp đồng API lấy từ `docs/api/openapi.yaml`; không tự bịa trường. Mã lỗi hiển thị qua `src/constants/scoring.js`.
- Phân quyền ở giao diện chỉ để tiện dùng; quyền thật do backend kiểm (`docs/rbac.md`).
