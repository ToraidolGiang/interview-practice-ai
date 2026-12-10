# Số liệu đã kiểm ngày 2026-12-10 (đầu vào cho khảo sát, phân tích)

Checkout chính (CÓ thay đổi chưa commit, chỉ đọc): C:/Users/Admin/.vscode/Interview-ai-project/interview-practice-ai
Worktree này tạo từ origin/main nên KHÔNG chứa các thay đổi đó.

## Chưa commit trong checkout chính (29 mục)
Mã Groq (config, service/ai/Groq*), LocalAudioStorage và test; sửa Gemini*/S3*/PromptBuilder/RubricConfig/application.yml;
docs/api; AGENTS.md; scripts/eval; data/eval; specs/20261204-bo-do-hoi-dong-llm (xem NEXT.md, PLAN.md).

## Bộ đo (data/eval)
- Bộ chính: 144/144 mẫu OK cho cả Gemini và Groq (2026-12-08).
- Bộ cấu tạo: 68/98 lượt, còn 30 lượt Groq (daily_quota).
- Ablation 4 cấu hình: chưa thiết kế.

## GitHub
- PR mở (tác giả AnhVuu215, mergeable, chưa có reviewDecision): #23 giao diện admin, #26 UI/UX v0.2, #27 đề xuất API quản lý tài khoản.
- Nhánh chưa vào main: feature/DLPVXVTHA-131-dockerfile (1 commit, Dockerfile backend), feature/DLPVXVTHA-159-chay-bo-cham (1 commit).
- main có .github/workflows/ci.yml; không thấy cấu hình CD.
- Frontend gọi /practice-sessions/{id}/feedback/audio; grep backend/src/main không thấy endpoint này.

## Jira
jira-open.txt (cùng thư mục). Trạng thái Jira cũ hơn code (vd #119 #120 #154 #155 #156 #160 đã có code trên main).

## Con người
- Nhóm: Giang (backend, AI), AnhVuu215 (có thể là Tuấn Anh, chưa xác nhận), Vũ.
- Hạn nộp/bảo vệ: CHƯA BIẾT.
- Việc đã ghi cho buổi báo cáo 4: quy trình code, đọc hiểu code, slide; CLAUDE.md bản đầy đủ.
- Bàn giao gần nhất: docs/Ban_Giao_Tien_Do_20261119.md. Kế hoạch gốc: docs/Ke_Hoach_Coding.md. Hướng mở rộng: docs/Huong_Mo_Rong.md.
