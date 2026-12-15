# Tasks: Cổng học tập bảo vệ InterviewAI (bản 8 WP, theo advice.md: ĐIỀU CHỈNH)
Quy ước chung: Python = `C:\Users\Admin\anaconda3\python`. Mọi WP đọc trước `specs/20261215-cong-hoc-tap-bao-ve/design.md` (mục Cú pháp trích dẫn, Quy cách viết bài). Gốc repo: `C:\Users\Admin\AppData\Local\Temp\wt-hoc`. Không sửa mã sản phẩm. DoD chung: `build.py --check` của phạm vi sạch; không ngoài Files; không có bí mật. Tổng agent còn lại: 8 (T1–T8), không thêm.
Danh sách bài: B0, B1, B2, B3, B4, B5, B6, B7, B8, B9, B10, B11, **B12 Review và đánh giá code** (mới; thứ tự hiển thị trong menu: sau B9, trước B10).

## Wave 1 — lõi + giao diện (không chung file, song song)
- [x] T1: Lõi dựng + thư viện tài liệu + tài sản + đổi docx→PDF. Cú pháp chỉ 5: `src`, `doc`, `pdf`, `img`, `doccode`; lint tối thiểu (3 luật, design mục 5); ghi dist nguyên tử; `--only/--check`; lỗi dạng bảng.
  - Files: `scripts/hoc/build.py`, `scripts/hoc/library.py`, `scripts/hoc/docx2pdf.py`, `scripts/hoc/selftest.py` (1 tập lệnh tự thử, không unittest nặng), `docs/bao-ve/cong-hoc/config.yml` (hoặc .json), `.gitignore` (thêm `docs/bao-ve/cong-hoc/dist/`), `docs/bao-ve/cong-hoc/tai-lieu-pdf/**` (PDF đổi từ 9 docx)
  - Đọc trước: design.md (Cú pháp trích dẫn, Hợp đồng dữ liệu, Kiểm tự động), `docs/bao-ve/doc-hieu-code.md:1-60`, `docs/knowledge/README.md`, `ls docs/diagrams/export`
  - Phụ thuộc: —
  - AC: AC-4, AC-6, AC-7, AC-9, AC-16, AC-18
  - UI: không
  - Ngân sách: ≤ 40 tool-use (WP lớn nhất; PARTIAL → `progress/T1.md`)
  - Docx→PDF (A5): máy có `C:\Program Files\LibreOffice` (đã thấy thư mục; kiểm `program\soffice.exe`) và `pandoc` (anaconda `Library\bin`); `which soffice` không có trong PATH nên gọi bằng đường dẫn đầy đủ. Chạy `soffice --headless --convert-to pdf` cho 9 docx (SRS, Use case, BRS, đề xuất dự án, kiến trúc, thiết kế, user story, khảo sát, sổ tay) MỘT LẦN, đưa vào thư viện để xem ngay trong trang. File nào lỗi/hỏng bố cục: liệt kê + tải docx, ghi rõ là giới hạn.
  - Test phạm vi: `python scripts/hoc/selftest.py` (sửa 1 ký tự nguồn fixture → FAIL, dist cũ còn nguyên; `src` sai dòng → FAIL; `pdf q` sai trang → FAIL; chuỗi `AKIA…` → FAIL; link tương đối chết → FAIL)
  - DoD: JSON đúng hợp đồng; exit≠0 khi lỗi; cùng nguồn → cùng đầu ra; chốt JSON/YAML sau `import yaml` (D11); tổng assets in MB
- [x] T2: Template giao diện (HTML/CSS/JS inline, đọc JSON nhúng): 3 cột, ngăn kéo 390px, panel trích dẫn, tìm kiếm, tiến độ localStorage, lightbox, CSS in (G6), trạng thái rỗng/lỗi. Phần "Tự kiểm" là md thường, đáp án dùng `<details>` (bỏ quiz che/hiện riêng).
  - Files: `scripts/hoc/template/index.html.tpl`, `scripts/hoc/template/style.css`, `scripts/hoc/template/app.js`, `scripts/hoc/fixtures/sample.json`
  - Đọc trước: design.md (Bố cục giao diện, Hợp đồng dữ liệu), requirements.md:67-69,76
  - Phụ thuộc: —
  - AC: AC-5, AC-8, AC-9, AC-10, AC-15, AC-17
  - UI: có (1366×768 và 390×844; tự soi engineering-standards §8; ghi `ui/soi.md`; chụp 1 lần ở cuối)
  - Ngân sách: ≤ 30 tool-use
  - Test phạm vi: mở `sample.json` dựng thử; chụp 2 kích thước; `grep -E "https?://"` trong tpl không nạp tài nguyên
  - DoD: không cuộn ngang trang; chữ ≥16/13 px; nút ≥40px ở 390; tìm "zzzz" hiện "Không tìm thấy"; không request ngoài

## Wave 2 — nội dung (mỗi WP một bộ file riêng, song song)
Mỗi WP đọc design.md mục 4 (mạch bài + ví dụ XẤU/TỐT), chạy `build.py --only <mã> --check` đến khi xanh. Lý thuyết lấy từ tài liệu gốc trong repo hoặc tra web (≤3 lượt/WP) ghi URL+ngày vào mục "Nguồn lý thuyết" cuối bài; không viết theo trí nhớ. Trước khi báo xong, mỗi bài tự đặt 3 câu "cho ví dụ cụ thể"/"vì sao" rồi đọc lại bài để trả lời; câu nào bài chưa trả lời được thì bổ sung (phép thử đầy đủ do T8). Phụ thuộc: T1 (cần `--check`). UI: không. Ngân sách ≤ 35 tool-use/WP; PARTIAL → `progress/<WP>.md`.
- [ ] T3: B10 Quy trình làm việc với AI agent (ưu tiên 1; thầy hỏi đích danh)
  - Files: `docs/bao-ve/cong-hoc/content/B10.md`
  - Đọc trước: `CLAUDE.md`, `specs/20261204-bo-do-hoi-dong-llm/**` (task thật nhiều bước), `specs/20261120-frontend-noi-api-moi/**`, `docs/knowledge/lessons-learned.md`, `docs/knowledge/conventions.md`, `specs/20261215-cong-hoc-tap-bao-ve/input-hoi-dong-phan-bien.md`; bằng chứng token qua `git log --oneline` (không có thì viết thẳng "chưa làm", Q1=A)
  - AC: AC-13, AC-14, AC-1, AC-15
- [ ] T4: B12 Review và đánh giá code (ưu tiên ngang B4, B10; người dùng nêu đích danh "phần review")
  - Files: `docs/bao-ve/cong-hoc/content/B12.md`
  - Nội dung bắt buộc: (1) lý thuyết: mục đích review, review chéo, thang BLOCKER/MAJOR/MINOR/NIT (engineering-standards §7 + nguồn ngoài URL+ngày), CI là lớp review bằng máy; (2) RẤT NHIỀU ví dụ thật: PR #98 (Giang review Tuấn Anh), PR #99 (Tuấn Anh bắt lỗ hổng ngưỡng), PR #101 (CI đỏ), cùng các `specs/*/review.md`, `test-report.md`, `design-review.md` thật; mỗi ví dụ theo mạch bối cảnh → phát hiện → hậu quả nếu bỏ sót → cách sửa, trích bằng `src`/`doc`; (3) cách Giang tự đánh giá một thay đổi không cần đọc code: đọc diff bằng ngôn ngữ thường, bộ câu hỏi (đổi gì, vì sao, ai bị ảnh hưởng, ca biên, có test chứng minh không), kiểm test nào (tên test, CI xanh, test fail-trước/pass-sau); ≥1 ca thực hành từng bước trên một PR thật; (4) câu thầy hỏi về review + phản biện.
  - Đọc trước: `specs/20261215-cong-hoc-tap-bao-ve/input-hoi-dong-phan-bien.md`, `gh pr view 98|99|101 --comments`, `Glob specs/*/review.md specs/*/test-report.md specs/*/design-review.md`, `.github/workflows/ci.yml`, `docs/knowledge/lessons-learned.md`
  - AC: AC-1, AC-3, AC-15
  - Ghi chú: ví dụ PR kiểm bằng `gh`; không gọi được `gh` thì chỉ dùng file `specs/**` và ghi `Chưa kiểm` cho phần PR
- [ ] T5: B4 Hạ bậc trích dẫn + B5 Tính điểm; đồng thời lưu `docs/bao-ve/cong-hoc/STYLE.md` (trích design mục 4 + ví dụ thật từ B4)
  - Files: `content/B4.md`, `content/B5.md`, `STYLE.md`
  - Đọc trước: `docs/bao-ve/doc-hieu-code.md` (bài 1, 2), `QuoteValidator.java` + test (`Grep QuoteValidator backend/src`), `ScoreCalculator.java`, `CorrectnessCalculator.java`, test tương ứng, `docs/hoc-bu/04_*.md`
  - AC: AC-1, AC-2 (ví dụ số khớp test thật, ghi phép tính; ca biên làm tròn), AC-3, AC-15
- [ ] T6: B7 Xác thực & RBAC + B8 Unit test + B9 CI/CD
  - Files: `content/B7.md`, `content/B8.md`, `content/B9.md`
  - Đọc trước: `docs/rbac.md`, `SecurityConfig*.java`, `AuthorityLoader*.java`, `docs/api/API_Spec_Table.md`, `docs/hoc-bu/03_*.md`, test RBAC (`Grep -l "403" backend/src/test`), `docs/ci-cd.md`, `docs/Trien_Khai.md`, `.github/workflows/ci.yml`, `cd.yml`
  - AC: AC-1, AC-2 (bảng vai trò × API, 1 request 403), AC-3, AC-11 (số test: đếm bằng lệnh, ghi kèm lệnh + ngày), AC-15
- [ ] T7: Bài rút gọn B0, B1, B2, B3, B6, B11 (đủ mạch câu hỏi → ví dụ thật → giải thích → nguồn; mỗi bài ≥1 `src`/`doc`/`pdf` và liên kết sang `docs/hoc-bu/`, `docs/bao-ve/doc-hieu-code.md`, PDF sổ tay, `data/eval/report.md`, `docs/testing/ket-qua-do.md`)
  - Files: `content/B0.md`, `B1.md`, `B2.md`, `B3.md`, `B6.md`, `B11.md`
  - Đọc trước: `CLAUDE.md`, `docs/knowledge/architecture.md`, `docs/hoc-bu/00_*.md`–`06_*.md` (mục cần), `docs/architecture/ERD.md`, `docs/knowledge/flows/scoring.md`, `data/eval/report.md` (đoạn), `docs/testing/ket-qua-do.md`, `data/eval/ablation/**`, `scripts/eval/ablation_table.py` (đã gộp PR #109, trích được), `docs/Cau_Hoi_Bao_Ve_Thiet_Ke.md`, `docs/bao-ve/hoi-dong-phan-bien.md` (PR #108)
  - AC: AC-1 (rút gọn), AC-3, AC-6 (pdf ở B11), AC-11 (B6: số lấy từ nguồn), AC-15
  - Ghi chú: ví dụ số tự đặt phải ghi "minh hoạ"

## Wave 3 — kiểm gộp
- [ ] T8: Tester + fact-check gộp (lỗi ghi E1…; chỉ sửa chỗ bị báo nếu nhỏ, ghi lại)
  - Files: `specs/20261215-cong-hoc-tap-bao-ve/test-report.md`, `specs/20261215-cong-hoc-tap-bao-ve/factcheck.md`, `specs/20261215-cong-hoc-tap-bao-ve/ui/**`
  - Việc: (1) dựng đầy đủ + `selftest.py`; (2) mở Chrome file://, chụp 1366×768 và 390×844 (trang chủ, 1 bài, bảng dài, khối code), thử `#page=n` trên PDF thật từ Chrome (G2), tìm "QWK"/"hạ bậc"/"zzzz", đo dung lượng; (3) đối chiếu số liệu/khẳng định chính của B4, B5, B7, B8, B9, B10, B12 với nguồn (tính lại ví dụ số, `gh pr view`, `specs/`); (4) **phép thử "chỉ đọc bài"** cho 7 bài ưu tiên: chỉ đọc bài (không mở nguồn), trả lời "cho ví dụ cụ thể" và "vì sao" cho 3 khái niệm chính; trả lời mơ hồ → ghi E, bài phải viết lại; (5) kiểm giọng theo tiêu chí design mục 4 (so với ví dụ XẤU); (6) quét bí mật thủ công `dist/index.html`.
  - Đọc trước: requirements.md:58-80, design.md (Chiến lược test, mục 4), `content/*.md`
  - Phụ thuộc: T1–T7
  - AC: AC-1..AC-20
  - UI: có
  - Ngân sách: ≤ 40 tool-use
  - DoD: bảng AC ↔ kết quả; danh sách bài đạt/trượt phép thử "chỉ đọc bài"; kết quả thử PDF (G2)
- Bàn giao (orchestrator, không phải WP): chép `dist/` sang một thư mục dễ mở (D9, không commit `dist/`); Giang đọc duyệt B4, B5, B10, B12 (Q3=A).
