# Bảo trì hướng dẫn cho AI

Áp dụng khi sửa `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.claude/rules/`.

## Ai nạp gì, khi nào
| Nơi | Nạp khi | Chứa |
|---|---|---|
| `AGENTS.md` (gốc) | mọi phiên | mục lục, lệnh, ranh giới, quy tắc luôn đúng; **dưới 150 dòng** |
| `CLAUDE.md` | mọi phiên Claude Code | chỉ nhập `@AGENTS.md` và vài dòng riêng cho Claude |
| `backend/AGENTS.md`, `backend/src/test/AGENTS.md`, `frontend/AGENTS.md` | khi làm trong thư mục đó | quy tắc riêng vùng đó, ngắn |
| `.claude/rules/*.md` (có `paths:`) | khi động vào file khớp đường dẫn | nhắc ngắn, trỏ về `docs/agents/` |
| `docs/agents/*.md` | khi `AGENTS.md` bảo đọc | quy tắc và quy trình chi tiết, mẫu code, checklist |
| `docs/knowledge/*.md` | khi cần hiểu hệ thống | tri thức, không phải quy tắc thao tác |

## Quy tắc
1. **Một thông tin một nơi.** Quy tắc chi tiết sống ở `docs/agents/`; `.claude/rules/` và `AGENTS.md` lồng nhau chỉ tóm tắt và trỏ link.
2. Thêm, đổi tên hoặc xóa một hướng dẫn thì cập nhật bảng "Đọc gì" trong `AGENTS.md` và `docs/README.md` **cùng PR**.
3. Chỉ ghi điều code không tự nói lên được: quy ước, lệnh, và sai lầm đã tốn công. Không chép lại điều đọc được từ code.
4. Phép thử cho từng dòng: bỏ đi thì AI có làm sai không? Nếu không thì xóa.
5. Quy tắc bị vi phạm lặp lại thì chuyển thành kiểm tra máy (CI, lint, hook), không chỉ thêm chữ.
6. Hướng dẫn bị phát hiện sai hoặc lệch code thì sửa ngay trong PR đang làm.
