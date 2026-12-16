@AGENTS.md

## Dành riêng cho Claude Code
- Quy tắc theo vùng nằm ở `.claude/rules/*.md` (có `paths:`, nạp khi động vào file khớp); cấu hình chung ở `.claude/settings.json` (tắt dòng ghi tên công cụ trong commit/PR, chặn đọc `.env`).
- Việc không nhỏ: dùng quy trình devteam (plugin `tg-devteam`): gõ `/devteam:do <việc>`; hồ sơ ghi vào `specs/<task-id>/`. Cách làm và cổng duyệt: `docs/agents/ai-workflow.md`.
- Trả lời và viết tài liệu bằng tiếng Việt; giữ nguyên thuật ngữ kỹ thuật và tên code.
- Chưa có `docs/knowledge/` cho vùng code nào thì chạy `/devteam:onboard` trước khi sửa lớn.
