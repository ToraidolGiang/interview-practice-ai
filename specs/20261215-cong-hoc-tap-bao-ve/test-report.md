# Báo cáo kiểm thử: Cổng học tập bảo vệ — Vòng 1 (WP T8)
Kết luận: **FAIL** (13 đạt / 2 không đạt / 5 chưa kiểm được). Không đạt: AC-7 (E1, E2), AC-10 (E3).
Mẫu tham chiếu: design.md "Chiến lược test"; thiết bị 1366×768 và 390×844; Chrome thật (headless, CDP, `file://`, không máy chủ HTTP).

## Ma trận AC
| AC | Bằng chứng | Kết quả |
|---|---|---|
| AC-1 | build ĐÃ DỰNG 13 bài; selftest 50/50 XANH (build bắt thiếu mục). Chưa tự đếm lại 6 heading từng bài | đạt (theo script) |
| AC-2 | B4 (4→2, `QuoteValidatorTest.java:44-49`) và B5 (8 ý: 5/8=0,625; ×4=2,5; HALF_UP→3; điểm 4; tổng 78,75→78,8; 7 dòng bảng khớp `CorrectnessCalculator.java:41-49`) tính lại tay đều khớp | đạt (B4/B5); bài khác chưa đếm |
| AC-3 | selftest "doccode thiếu nhãn: exit != 0" PASS; 36 khối doccode dựng được. Chưa kiểm "tên hàm chưa giải nghĩa" | đạt (phần S) |
| AC-4 | build 207 trích dẫn (src 99, doc 52, doccode 36, pdf 15, img 5) qua kiểm nguyên văn; selftest PASS | đạt |
| AC-5 | Chrome: bấm trích dẫn → panel có nguyên văn, đường dẫn, "dòng 44–49", nút Mở file gốc/GitHub/Sao chép (cao 40px) | đạt |
| AC-6 | Panel PDF "trang 11" có ảnh trang (910px nạp được) + nút `#page=11`; mở `So_Tay…pdf#page=30` trong Chrome thật: trình xem PDF hiện đúng trang 30/38 (G2 đạt). Đề mục md: nhảy `#/b/B1/B1-giai-thich-tu-goc` đạt | đạt |
| AC-7 | Thư viện: md 37 mở ngay được (đạt). PDF/ảnh/docx KHÔNG mở được: E1. Phóng to ảnh trong bài: E2 | **không đạt** |
| AC-8 | "QWK": 18 kết quả, 5–12 ms; "hạ bậc": 60 kết quả, 7–11 ms; bấm kết quả nhảy tới `#/b/B1/...` | đạt |
| AC-9 | Quét `index.html`: 0 `src/href` http(s) trong thẻ; CDP Network.requestWillBeSent: 0 request ngoài `file:`. Chưa tắt mạng thật (không cần: 0 request) | đạt |
| AC-10 | Không cuộn ngang (scrollWidth = viewport ở cả 2 cỡ, bảng cuộn trong khung); body/li 16px, code 13,5px. Nhưng chip trích dẫn `a.cite` cao 26px < 40px ở 390 (E3) | **không đạt** (E3) |
| AC-11 | `@Test` 469 trong 69 file (đếm lại, khớp B8:116); 279+190=469; #99 +9−2/+2−2/+70 khớp `gh pr view` | đạt (mẫu: B4,B5,B7,B8,B12) |
| AC-12 | Quét dist: 0 khớp AKIA/sk-/AIza/ghp_/password=/api_key=/BEGIN PRIVATE; không có `.env`, `application-*.yml`; build tự loại `Ban_Giao_Tien_Do_20261117.md` (CANH-BAO: mật khẩu) | đạt |
| AC-13 | B10 chưa đọc đủ để kiểm 5 bước/3 biện pháp (hết ngân sách) | chưa kiểm được |
| AC-14 | B10 Ý 2, 4, 5 đối chiếu repo ở factcheck; chưa kiểm đủ 7 ý | chưa kiểm được |
| AC-15 | chưa bấm "hiện đáp án" trong Chrome (hết ngân sách); thấy `<details><summary>Đáp án` trong nguồn B4/B11 | chưa kiểm được |
| AC-16 | selftest nhóm lệch trích dẫn/dist cũ nguyên vẹn: PASS | đạt |
| AC-17 | "zzzz": "Không tìm thấy kết quả nào" + gợi ý (cả 2 cỡ). Ảnh lỗi: hộp "Không tải được ảnh. Đường dẫn file gốc: …" hiện (thấy khi E1) | đạt |
| AC-18 | Trang chính tải ≤1,2 s (gồm 0,8 s chờ cố định); 44,1 MB ≤ 60 MB. Chưa kiểm dòng dung lượng hiển thị trên trang | đạt (phần đo) |
| AC-19 | chưa kiểm bằng script | chưa kiểm được |
| AC-20 | cần `review.md` (bước sau T8) | chưa kiểm được |

## Lỗi phát hiện
- **E1 [CODE_BUG, cao]** Thư viện: PDF, sơ đồ PNG, docx mở sai đường dẫn. Mục dựng có trường `asset` (`assets/pdf/...`, `assets/img/...`) nhưng template dùng `d.href || d.path` → `docs/...` không có trong dist. Tái hiện: mở `#/lib`, bấm sơ đồ → "Không tải được ảnh. … docs/diagrams/export/activity-uc1.png". Nghi vấn: `scripts/hoc/template/app.js:128,131,134` (nên ưu tiên `d.asset`/`href_rel`).
- **E2 [CODE_BUG, TB]** Bấm hình trong bài (vd B0): `<a class="zoom" href="assets/img/...png">` không phải `a.cite`, nhánh `.lesson img` (`app.js:297`) không `preventDefault` → trình duyệt rời trang sang file PNG, không mở lightbox. Tái hiện: mở `#/b/B0`, bấm ảnh → URL thành `.../assets/img/architecture-1-4094c9.png`.
- **E3 [CODE_BUG, thấp]** `a.cite` cao 26px (`style.css:64`, `min-height:24px`), AC-10 yêu cầu ≥40px ở 390. (Có thể chấp nhận vì là chip inline trong dòng chữ, cần Giang quyết.)
- E4 [TEST_BUG/đã sửa nội dung] B4:279 nói "test tích hợp cần Docker (Testcontainers)": sai sự thật; đã sửa (xem factcheck.md).

## Lệnh đã chạy & kết quả
- `python scripts/hoc/build.py`: 13 bài, 207 trích dẫn, thư viện md 37/pdf 10/ảnh 35/docx 9, dist 44,1 MB (assets 42,5 MB); CANH-BAO 1 file bị loại vì mật khẩu.
- `python scripts/hoc/selftest.py`: 50/50 XANH.
- Chrome headless CDP (cổng 9334–9337, đã tắt) trên `file:///…/dist/index.html`: 0 request ngoài.
- Ảnh: `ui/v2-1366-*.png`, `ui/v2-390-*.png` (trang chủ, B4, bảng B7, doccode, panel/ngăn kéo, panel PDF, tìm QWK/zzzz, thư viện, lightbox lỗi), `ui/v2-1366-pdf-chrome-page30.png`. Chưa mở xem từng ảnh để soi bố cục (chỉ đo bằng DOM + xem 2 ảnh).

## Ghi chú
- Không dùng Playwright; không chạy máy chủ HTTP. PDF `#page=n` đạt trên Chrome thật; ảnh trang dự phòng nạp được.
- "Chỉ đọc bài": xem factcheck.md (mục 4).
- Chưa tắt mạng thật khi mở (không có request ngoài nên suy ra an toàn).
