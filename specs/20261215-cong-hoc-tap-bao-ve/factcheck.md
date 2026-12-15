# Fact-check + thử "chỉ đọc bài" (WP T8, ngày 2026-12-15)

## 1. Đã sửa trong content (1 chỗ)
- `content/B4.md:279`: "Các test tích hợp cần Docker (Testcontainers) chưa chạy (ghi nhận từ tài liệu cũ)" → viết lại: Postgres do service container CI cấp (`.github/workflows/ci.yml:23-24`, `postgres:16`), dự án không dùng Testcontainers (khớp B8:51), ghi chú cũ không khớp mã. Bằng chứng: `grep -rli testcontainers backend --include=pom.xml --include=*.java` = rỗng. Còn lại `Testcontainers` chỉ ở B8 (giải thích "không dùng") và B4 dòng sửa — đều đúng.
  Đã dựng lại dist sau sửa (207 trích dẫn, 44,1 MB).

## 2. Đối chiếu số và khẳng định
| Khẳng định | Nguồn đối chiếu | Kết quả |
|---|---|---|
| 469 `@Test` / 69 file (B8:116) | `grep -r "@Test" backend/src/test`: 469; 69 file có @Test (71 file .java) | đúng |
| 279 + 190 = 469 (B8:41) | cộng | khớp |
| B7 bảng vai trò × API, 8 quyền, JWT 24 giờ | `SecurityConfig.java:49-66`, `docs/rbac.md:14-21`, `application.yml expiration-hours: 24` | đúng |
| B5 ví dụ 8 ý → 4; tổng 78,75 → 78,8; trọng số 15/15/25/35, Delivery 10 | tính tay + `CorrectnessCalculator.java:41-49`, `RubricConfig.java:22,30` | đúng. Câu ở B5:72 "HALF_EVEN sẽ ra 78,8 vì 8 chẵn" đúng nhưng khó hiểu (đề xuất tác giả viết lại) |
| B4 trích bịa DEPTH 4 → 2 | `QuoteValidatorTest.java:44-49` | đúng |
| PR #99 OPEN, +9−2 / +2−2 / +70 (B4/B5/B12) | `gh pr view 99`: OPEN, 3 file đúng số | đúng, trạng thái "chưa merge" ghi nhất quán B4:216, B5:173, B12:346 |
| #98 merged, #101 sửa timeout | `gh pr view`: #98 MERGED +855−6; #101 MERGED "thinkingLevel low, timeout 30s/15s" | khớp tiêu đề |
| #107 (B9:151) | `gh pr view 107`: OPEN | B9 không nói merged; nên ghi "chưa merge" nếu đưa ra hội đồng |
| Testcontainers | xem mục 1 | đã sửa |
| B10: Figma `InterviewAI-MockupV1`, `BC_E_Frontend.md:18`; CLAUDE.md "chưa làm bản đầy đủ" | `docs/` có chữ Figma ở BC_E_Frontend.md; `CLAUDE.md` nằm trong `.gitignore:33` (không trong repo) | khẳng định thận trọng, hợp bằng chứng; nội dung nói "Giang tự điền" |
Chưa đối chiếu: B3, B6 (nhanh), B8/B9/B10/B12 phần lớn số khác (277, 307, 525, 470 test là số lịch sử có nguồn ghi trong bài, chưa mở nguồn), điểm/CI của PR #101 (15s/30s, 90s/300s).

## 3. Điểm Giang tự điền/duyệt
Figma (có wireframe giấy không, thời điểm làm prototype, ai tạo: B10 Ý 2 và Ý 5); lời thầy (7 ý trong B10 đối chiếu có đúng nguyên văn không); bài B3–B5, B10, B12 tự đọc và duyệt; PR #99/#107 chưa merge (cập nhật bài khi merge); xếp BLOCKER/MAJOR/MINOR ở B12 là do người viết bài.

## 4. Thử "chỉ đọc bài" (giới hạn: cùng một agent đọc, thiên lệch; không thay việc Giang tự đọc; chỉ đọc đoạn, không đọc cả bài)
| Bài | 2 ý đã thử | Ví dụ cụ thể | Vì sao | Người không biết code hiểu? | Kết luận |
|---|---|---|---|---|---|
| B4 | trích bịa phải hạ điểm; ngưỡng quá nửa | có (4→2, câu trích bịa thật) | có (ví von dấu vân tay) | hiểu | đạt |
| B5 | tính CORRECTNESS; làm tròn HALF_UP | có (8 ý, bảng từng bước, 78,75) | có (HALF_UP vs HALF_EVEN, thiệt 8,75 điểm) | hiểu; câu B5:72 rối | đạt (1 chỗ mơ hồ) |
| B7 | 401 vs 403; bảng quyền | có (bảng ba người gọi) | có ("chưa biết bạn là ai" vs "thẻ không có quyền") | hiểu | đạt |
| B12 | #99 chốt chặn lỏng; sáu bước đọc PR | có (bảng đếm × 2 > 4, số dòng thật) | có (chuông báo động) | hiểu phần đã đọc; còn thuật ngữ INVALID_RESULT | đạt (sơ bộ) |
| B10 | — | chưa đọc đủ | — | — | chưa kiểm được (hết ngân sách) |
B8, B9 và các bài còn lại: chưa thử. Bài trượt: không có bài nào trong số đã thử.
