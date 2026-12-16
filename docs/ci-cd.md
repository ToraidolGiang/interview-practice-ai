# Quy trình CI/CD và Branch Protection

Áp dụng tài liệu môn học "Hướng dẫn sử dụng CI/CD trên GitHub" (Phần 9).

## 1. Pipeline

| Giai đoạn | File | Khi nào chạy | Làm gì |
|---|---|---|---|
| CI | `.github/workflows/ci.yml` | push lên `main` và mọi Pull Request | Backend: `./mvnw -B verify` (Postgres 16, JaCoCo, tóm tắt độ phủ vào Job Summary, tải artifact `jacoco-report`). Frontend: `npm ci`, lint, build |
| CD | `.github/workflows/cd.yml` | khi workflow `CI` kết thúc trên `main` | Chỉ khi CI thành công: build `backend/Dockerfile` và đẩy image lên GHCR `ghcr.io/toraidolgiang/interview-practice-ai-backend`, tag `latest` và `sha-<7 ký tự>` |

CD dùng `GITHUB_TOKEN` có sẵn, không có secret nào được ghi trong workflow. CI và CD ở hai file nên điều kiện "CD cần CI" thể hiện bằng `workflow_run` + kiểm `conclusion == 'success'`.

Chạy cục bộ: `docker compose up -d --build` (xem README).

## 2. Branch Protection của `main`

Cấu hình (Settings → Branches), đọc lại bằng `gh api repos/ToraidolGiang/interview-practice-ai/branches/main/protection`:

- Require status checks to pass: `backend`, `frontend`.
- Require a pull request before merging, **0** approval bắt buộc (nhóm tự review, người còn lại review chéo sau).
- Không áp dụng cho admin (`enforce_admins=false`) để chủ repo xử lý sự cố.

## 3. Quy trình mỗi thay đổi
Bản tóm tắt dùng chung nằm ở `CONTRIBUTING.md`; dưới đây là chi tiết theo CI/CD.


1. Tách nhánh từ `main` (`feature/...`, `fix/...`, `docs/...`), commit nhỏ, thông điệp mô tả thay đổi.
2. Đẩy nhánh, mở Pull Request, mô tả thay đổi, cách kiểm và điều chưa kiểm được.
3. CI chạy tự động; PR chỉ merge được khi `backend` và `frontend` xanh.
4. Thay đổi nhạy cảm (phân quyền, dữ liệu) có reviewer độc lập đọc diff; phát hiện MAJOR sửa trước khi merge.
5. Merge (merge commit) → CI chạy lại trên `main` → nếu xanh, CD đẩy image.
6. Người còn lại review lại sau merge, lỗi nhỏ ghi thành issue.

## 4. Minh chứng đã chạy thật

| Điều cần chứng minh | Bằng chứng |
|---|---|
| PR xanh thì merge được | PR #88 (RBAC), #89, #90 đều có `backend` và `frontend` pass rồi mới merge |
| CI đỏ thì không merge được | PR #92 (đã đóng, không merge): chứa test cố ý sai. Run CI [48980845256](https://github.com/ToraidolGiang/interview-practice-ai/actions/runs/48980845256) kết luận `failure` ở job `backend`; `mergeStateStatus` của PR là `BLOCKED` |
| CD chạy sau CI xanh | Run CD [48975854213](https://github.com/ToraidolGiang/interview-practice-ai/actions/runs/48975854213) `success`: đăng nhập GHCR, sinh tag, build và đẩy image |
| CD không chạy khi CI không xanh | Run CD [48977029030](https://github.com/ToraidolGiang/interview-practice-ai/actions/runs/48977029030) bị `skipped` vì CI [48976985832](https://github.com/ToraidolGiang/interview-practice-ai/actions/runs/48976985832) trên cùng commit lỗi ở bước tải Maven (lỗi mạng runner); sau khi chạy lại CI xanh thì CD chạy |

Chưa có: ảnh chụp màn hình giao diện GitHub (chặn merge), tag thực tế của image trên GHCR (cần quyền `read:packages`).

## 5. Lỗi thường gặp đã gặp

- `wget: Failed to fetch apache-maven-...zip` ở bước Build: lỗi mạng của runner, không phải lỗi code. Chạy lại job lỗi (`gh run rerun <id> --failed`).
- Test tích hợp cần Postgres: CI dùng service container; cục bộ dùng `docker run postgres:16` và đặt `TZ=UTC`, `JAVA_TOOL_OPTIONS=-Duser.timezone=UTC`.

## 6. Giới hạn đã biết (đối chiếu 2026-12-16, xem `docs/reports/Doi_Chieu_Tai_Lieu_Huong_Dan.md` phần D)
- CD chỉ đẩy image lên GHCR; cập nhật máy EC2 làm tay (`docs/Trien_Khai.md` mục 7). Chưa có bước SSH deploy, health check hay rollback tự động, chưa có GitHub Environment hay duyệt thủ công.
- Check bắt buộc của `main` chỉ có `backend` và `frontend`; job `docker-backend` chưa nằm trong danh sách. `strict=false`, 0 approval bắt buộc.
- CI frontend chỉ chạy lint và build: chưa có `npm test`. CI backend chưa có bước lint.
- JaCoCo có báo cáo và tóm tắt trong Job Summary nhưng chưa đặt ngưỡng độ phủ tối thiểu.
- Chưa có `workflow_dispatch` (chạy tay) và matrix phiên bản.
- Secret của repo: không có (`gh secret list` rỗng); workflow chỉ dùng `GITHUB_TOKEN`.
