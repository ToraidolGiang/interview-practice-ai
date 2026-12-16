# Quy trình làm việc với AI (devteam)

Dự án dùng plugin Claude Code `tg-devteam` (repo riêng `ToraidolGiang/tg-devteam`, cần cài mới chạy được lệnh). Người không có plugin vẫn đọc được mọi kết quả vì chúng nằm trong repo: `specs/` và `docs/knowledge/`.

## Lệnh vào
`/devteam:do <việc>` tự phân loại rồi chạy đúng quy trình: hỏi đáp, nghiên cứu, kế hoạch, sửa lỗi, thay đổi nhỏ/vừa/lớn, review, phát hành, học, onboard. Chọn tay bằng `--as <loại>`.

## Một task lớn đi qua gì
Mỗi agent ghi kết quả vào file, agent sau đọc file; không truyền bằng lời. Người duyệt ở các cổng.

| Bước | Agent | File trong `specs/<task-id>/` |
|---|---|---|
| Khảo sát code | explorer | `explore.md` |
| Làm rõ yêu cầu, tiêu chí nghiệm thu (AC-n) | analyst | `requirements.md` |
| Phân tích ảnh hưởng, rủi ro | impact-analyzer | `impact.md` |
| **Cổng 1:** người duyệt yêu cầu và câu hỏi mở | | `README.md` (nhật ký quyết định) |
| Thiết kế, chia gói việc (WP) | architect | `design.md`, `tasks.md` |
| **Cổng 2:** người duyệt thiết kế | | |
| Viết code và unit test | implementer | code, `assumptions.md`, `progress/` |
| Test AC ↔ test | tester | `test-report.md` |
| Review theo mức độ | reviewer | `review.md` |
| **Cổng 3:** người duyệt kết quả | | |
| Cập nhật tri thức | doc-keeper | `docs/knowledge/` |

Sửa lỗi và thay đổi nhỏ dùng bản rút gọn của chuỗi này. `<task-id>` dạng `YYYYMMDD-<slug>` (feature) hoặc `BUG-<mã>`.

## Quy ước hồ sơ
- `README.md` của task có `status:` (vd `awaiting-gate-3`), tóm tắt, bảng Usage và **nhật ký quyết định** theo ngày; `STATE.md` là điểm dừng để làm tiếp.
- Mọi khẳng định về code kèm `file:dòng`; điều chưa chắc ghi vào "Câu hỏi mở" hoặc "Chưa xác minh", không suy diễn.
- Mã ổn định: `AC-n` (tiêu chí nghiệm thu), `T-n` (task), `R-n` (rủi ro), `F-n` (phát hiện review), `Q-n` (câu hỏi), `D-n` (mặc định đã chọn).
- Giá trị nghiệp vụ tự đặt ghi vào `assumptions.md` để người có thẩm quyền xác nhận.

## Ví dụ có thật trong repo
- `specs/AI-PIPELINE/`: pipeline chấm điểm; `test-report.md` có ma trận AC → test.
- `specs/20261204-bo-do-hoi-dong-llm/`: bộ đo offline; `README.md` có nhật ký quyết định từng ngày, `review.md` có 3 vòng review.
- `specs/20261120-frontend-noi-api-moi/`: nối frontend với API mới.

## Giới hạn đã biết (đối chiếu 2026-12-16)
- Ánh xạ AC → test nằm ở `test-report.md` và được lập sau khi test đã có; mới 9/79 file test ghi mã AC trong code. Khi viết test mới theo `specs/`, ghi mã AC ngay trong test.
- Chưa có bằng chứng làm theo kiểu test viết trước code.
- Tài liệu học cá nhân ở `.claude/learning/` bị `.gitignore`, không chia sẻ.
