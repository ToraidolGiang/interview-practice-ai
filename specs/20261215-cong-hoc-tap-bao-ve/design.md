# Thiết kế: Cổng học tập bảo vệ InterviewAI
Mẫu tham chiếu: `docs/bao-ve/doc-hieu-code.md` (cấu trúc quy tắc → bảng → ví dụ số → file:dòng, M3); giao diện: **chưa có mẫu** (đã tìm: `references/` không tồn tại, không có trang HTML trong worktree; đề xuất bản nhỏ nhất ở mục 3). Cú pháp trích dẫn: tự thiết kế (M4), thử trên B4 trước (T5).

## Tóm tắt giải pháp
Nguồn bài là md trong `docs/bao-ve/cong-hoc/content/<mã>.md` (13 bài, thêm B12 Review); `scripts/hoc/build.py` (anaconda python: `markdown`, PyMuPDF đã có) phân giải 5 cú pháp trích dẫn, kiểm khớp nguồn, xuất MỘT `dist/index.html` (inline, không CDN) + `dist/assets/`. 9 docx đổi sang PDF một lần bằng LibreOffice (có `C:\Program Files\LibreOffice`, pandoc ở anaconda) để xem trong trang. `dist/` không commit (D9). Giao diện 3 cột, ngăn kéo ở 390px. 8 WP: W1 lõi + giao diện (2), W2 nội dung (5: B10, B12, B4+B5, B7+B8+B9, 6 bài rút gọn), W3 tester + fact-check + phép thử "chỉ đọc bài" (1).

## Mục tiêu (nguyên văn khách hàng)
"tài liệu học đầy đủ từ lý thuyết, ứng dụng, gốc đến ngọn, 1 trang có thể mở được cả các pdf, tài liệu liên quan, hoặc từng chỗ có trích dẫn trong tài liệu, code" và phần review, đọc hiểu code "phải đầy đủ chứ không sơ sài"; thầy biết sinh viên dùng AI agent nhưng muốn biết dùng thế nào.

## Ảnh hưởng
Chỉ thêm file mới: `docs/bao-ve/cong-hoc/**`, `scripts/hoc/**`; không đụng `backend/`, `frontend/`, `.github/`, schema. Chỉ ĐỌC (không sửa) nguồn trích. Nhánh `docs/cong-hoc-tap-bao-ve` (D5). Rủi ro duy nhất kéo theo: nguồn đổi sau này làm trích dẫn lệch → script báo (AC-16). Không có `specs/20261210-hoan-thien-do-an` trong worktree (đã kiểm `ls specs`): WP không được trỏ vào đó. Các nguồn còn lại: `specs/20261204-bo-do-hoi-dong-llm`, `specs/20261120-frontend-noi-api-moi`, `specs/AI-PIPELINE`, `docs/knowledge/*` (có `lessons-learned.md`, `tech-debt.md`, `flows/`, `decisions/`), `.github/workflows/{ci,cd}.yml`.

## Phương án đã cân nhắc
### 1. Kiến trúc trang
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. 1 `index.html` (CSS/JS/dữ liệu inline) + `assets/` cho PDF/PNG/docx | Mở file:// được, không CDN, dựng ổn định, md nhúng nên không cần `fetch` (Chrome chặn fetch file://) | HTML nặng (md + bài, ước vài MB) | **Chọn** |
| B. Trang + nhiều file md nạp bằng fetch | Nhẹ | `fetch()` trên file:// bị chặn → vỡ AC-9 | Không |
| C. SPA framework (npm) | Đẹp | Thêm toolchain, cần mạng, vượt phạm vi | Không |
**Lý do:** AC-9 bắt buộc file:// offline; A là cách duy nhất không cần máy chủ. Trang dựng lại bằng `python scripts/hoc/build.py`.

### 2. Nguồn dùng khi mở file gốc
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. dist chỉ giữ nguyên văn + ảnh trang; liên kết "mở file gốc" = đường dẫn tương đối `../../../../<path>` + permalink GitHub `blob/<commit>/<path>#Lx-Ly` | Gọn; mở được nếu trang vẫn nằm trong repo; GitHub khi có mạng | Chép trang sang máy khác: link tương đối chết (nguyên văn vẫn xem được) | **Chọn** |
| B. Copy toàn bộ nguồn vào dist | Độc lập hoàn toàn | Phình dung lượng, lộ file không muốn | Không |
PDF/PNG/docx thì CÓ copy vào `dist/assets/` (≤60 MB, AC-18) để mở được khi chép trang đi.

### 3. Trích dẫn PDF qua file://
| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| A. Chỉ `<iframe src="assets/x.pdf#page=n">` | Đơn giản | `#page=` qua file:// chưa kiểm; có thể bị chặn | Không (chỉ làm 1 lớp) |
| B. Lúc dựng, render đúng trang trích thành PNG (fitz, ~110 dpi) nhúng vào panel + nút "Mở PDF đúng trang" (`#page=n`, tab mới) + dòng "nếu không mở được: <đường dẫn file gốc>" | Luôn xem được trang trích dù Chrome hạn chế; chỉ render trang được trích (≈10–30 trang) | Thêm ~150 KB/trang | **Chọn B (kèm nút A)** |
T15 thử 1 ca thật trên Chrome; kết quả ghi vào test-report (giả định G2).

## Cú pháp trích dẫn (chỉ 5; hợp đồng giữa tác giả bài và script)
Đường dẫn tính từ gốc repo, dấu `/`; dòng đánh số từ 1. Đã BỎ: `num`, `count`, `gl`, `quiz` đặc biệt (tác giả ghi số kèm `src` trực tiếp; số test đếm bằng lệnh rồi ghi lệnh + ngày).
| # | Cú pháp | Tác dụng | FAIL khi |
|---|---|---|---|
| a | `[[src path:L1-L2 hl="..."]]` | Chip → panel phải hiện nguyên văn + số dòng + link "Mở file gốc" (tương đối) + "GitHub" (theo commit); kiểm khớp từng ký tự | file không có; dòng vượt file; >40 dòng; `hl` không nằm trong đoạn; file có thay đổi chưa commit |
| b | `[[doc path#slug]]` hoặc `[[doc path:L1-L2]]` | Mở md trong trang | không thuộc allowlist; slug/dòng không có |
| c | `[[pdf path p=7 q="nguyên văn ngắn"]]` | Panel: ảnh trang 7 (dự phòng) + nút mở PDF `#page=7` | file không có; `q` không nằm trong trang p |
| d | `![[img path "chú thích"]]` | Ảnh nhúng, bấm phóng to | file không có; thiếu chú thích; không phải png/jpg |
| e | khối `doccode` (dưới) | Code nguyên văn từ nguồn + lời thường theo cụm | cụm ngoài đoạn/chồng nhau; thiếu nhãn |

### Khối đọc code (e)
```
:::doccode backend/src/main/java/.../QuoteValidator.java 40-62
@@ 40-45
Nó làm gì: ...
Vì sao: ...
Ví dụ vào-ra: ...
:::
```
Script lấy code từ nguồn (tác giả không gõ lại), đánh số dòng thật; bấm cụm → tô sáng dòng.

### Lệnh dựng
`C:\Users\Admin\anaconda3\python scripts/hoc/build.py [--only B4,B5] [--check]` : `--check` chỉ kiểm không ghi. Lỗi in dạng bảng `LOI-<mã> | bài:dòng | cú pháp | nguyên nhân | dòng cũ → nội dung mới` (AC-16), exit code ≠0; ghi vào `dist.tmp/` rồi đổi tên, nên `dist/` cũ không bị ghi đè khi lỗi.

## 3. Bố cục giao diện
Loại màn hình: công cụ làm việc (đọc + tra cứu). Thiết bị đích: **laptop 1366×768** (chính, trình chiếu/ôn) và **điện thoại 390×844**. Mẫu: chưa có; bản nhỏ nhất đề xuất (Q2=A đã duyệt):
- Laptop: cột trái 240px (menu 12 bài + thư viện + tìm kiếm + tiến độ ✓), giữa ≤ 760px nội dung (thân 16–17px, code 13–14px), phải 340px panel trích dẫn (đóng được; trống thì hiện hướng dẫn "bấm một trích dẫn").
- 390px: menu và panel là ngăn kéo (nút ≥40px); nội dung 1 cột; bảng/code cuộn ngang trong khung riêng, không cuộn ngang trang.
- Tìm kiếm: chỉ mục dựng sẵn (đoạn → bài/đề mục), chuẩn hoá bỏ dấu + hạ chữ thường, hiển thị đoạn trích; "Không tìm thấy" + gợi ý; mục `zzzz` kiểm AC-17.
- Tiến độ: `localStorage` (bài đã đọc, đáp án đã mở); tắt được; không thu thập gì ra ngoài.
- Thư viện tài liệu: nhóm md (hiển thị trong trang) / PDF (panel + mở tab) / sơ đồ PNG (lightbox) / docx (tải về, D4).
- In: `@media print` ẩn menu/panel (chi phí nhỏ, ghi thêm so với D7, vô hại; xem G6).
- Trạng thái: rỗng, ảnh/PDF lỗi (`onerror` hiện đường dẫn gốc, AC-17), không có JS (hiện thông báo).
- Không icon tự vẽ: dùng ký tự văn bản/Unicode; không font ngoài.

## 4. Quy cách viết bài (STYLE GUIDE — T5 lưu `docs/bao-ve/cong-hoc/STYLE.md`; mọi WP nội dung đọc trước)
**Mẫu tham chiếu:** `docs/bao-ve/doc-hieu-code.md` (M3); bài Review lấy tư liệu từ `specs/*/review.md` thật.
- **Mạch bài (mềm, không đánh số cứng, độ dài theo nội dung, không ngưỡng từ, không đếm quiz)**: ① **Câu thầy hỏi** (câu thật hoặc sát thật, mở bài) → ② **Ví dụ thật** từ dự án (số/ca/PR/file cụ thể) → ③ **Giải thích từ gốc** (lý thuyết xuất phát từ ví dụ, có nguồn chuẩn) → ④ **Mở nguồn** (`src`/`doc`/`pdf`/`doccode`: xem tận mắt) → ⑤ **Phản biện** (thầy vặn lại thế nào, đáp ra sao, điểm yếu thừa nhận) → ⑥ **Tự kiểm** (vài câu hỏi tự trả lời, đáp án trong `<details>`). Bài rút gọn (B0, B1, B2, B3, B6, B11) vẫn đủ ①–⑥, mỗi bước ngắn.
- **Nguồn lý thuyết**: chỉ từ tài liệu gốc trong repo hoặc tra web ghi URL + ngày vào mục "Nguồn lý thuyết" cuối bài (≤3 lượt/WP); cấm viết lý thuyết theo trí nhớ agent; chưa tra được → `**Chưa kiểm:**`.
- **Giọng TỐT**: BA giải thích cho khách hàng thông minh nhưng không đọc được code: có hình ảnh đời thường chính xác (vd "câu trích như dấu vân tay; AI nói có dấu vân tay mà không tìm thấy trong biên bản thì coi như chưa chứng minh"), nói "vì sao" trước "là gì", một đoạn một ý, ví dụ cụ thể trước định nghĩa, thừa nhận chỗ chưa làm. Ngôi "chúng ta/em".
- **Giọng XẤU (đã bị người dùng chê "máy móc, ngắn gọn"; tránh)**: *minh hoạ dựng lại* — "Hạ bậc trích dẫn: nếu câu trích không có trong văn bản thì điểm bị giảm. Hàm `validate` kiểm tra bằng `contains`. Kết quả true/false. Xem file QuoteValidator.java." → lỗi: định nghĩa trần không ví dụ số, không nói vì sao, tên hàm trước khi giải nghĩa, không có hình ảnh, câu cụt, người đọc không tự nói lại được. **Bản tốt cùng ý:** mở bằng câu thầy hỏi "AI chấm 4/5 dựa vào đâu?", rồi ví dụ ứng viên nói gì, AI trích câu nào, câu trích đối chiếu ra sao, điểm tụt từ mấy xuống mấy (số khớp test thật), rồi mới đến lý thuyết và code.
- **Đọc code đời thường** (`doccode`): mỗi cụm ≤12 dòng code có 3 nhãn: **Nó làm gì** / **Vì sao** / **Ví dụ vào-ra** (số/chuỗi cụ thể); không gõ lại code (script lấy từ nguồn).
- **Ví dụ số**: từng bước 1 dòng, gắn "minh hoạ" nếu tự đặt, đối chiếu `src` tới test thật (B4/B5 bắt buộc, tự tính lại và ghi phép tính). Số từ báo cáo phải kèm `src` tới dòng chứa số đó.
- **Thuật ngữ**: giải nghĩa bằng lời ở lần đầu (không cú pháp `gl`; nhỏ glossary chung ở thư viện `domain-glossary.md`); tên hàm chỉ sau khi giải nghĩa.
- **Chưa kiểm / chưa làm**: ghi thẳng, kèm lý do. Mỗi khẳng định về code/số liệu có `src`/`doc`/`pdf` ngay sau.
- **Cấm**: số liệu không nguồn; suy đoán như sự thật; bí mật (mật khẩu demo, khoá API, token, `.env`); chép nguyên cả file; dữ liệu người dùng thật; nhắc "AI viết" ngoài B10/B12.
- **Phép thử chất lượng (bắt buộc mọi bài ưu tiên, T8; mỗi WP tự thử sơ bộ)**: một agent kiểm đọc CHỈ bài (không mở nguồn), trả lời "cho ví dụ cụ thể" và "vì sao" cho 3 khái niệm chính; trả lời mơ hồ → bài viết lại. Front-matter: `ma`, `tieu_de`, `thu_tu`.

## 5. Kiểm tự động trong build (chỉ 3 luật, thay L1–L9)
| Luật | Nội dung | Mức |
|---|---|---|
| K1 | Mọi trích dẫn (`src`, `doc`, `pdf`, `img`, `doccode`) phân giải được và KHỚP nguồn từng ký tự (số dòng, `q` PDF nằm trong trang) | LỖI |
| K2 | Đầu ra không chứa chuỗi giống bí mật (`AKIA…`, `password:`, `api_key`, `Bearer `, `sk-…`, đường dẫn `.env`/`application-*.yml`, tài khoản demo trong config) | LỖI |
| K3 | Liên kết tương đối/`doc`/`img` không chết; không nạp tài nguyên `http(s)` | LỖI |
Không còn: kiểm cấu trúc 6 phần, đếm quiz, đếm số in đậm, thời gian đọc, kiểm 2 lần dựng. Báo cáo: tóm tắt + bảng lỗi.

## Hợp đồng dữ liệu nội bộ (T1 ↔ T2 ↔ T3)
`dist` nhúng một JSON: `{commit, built_from, lessons:[{ma,title,order,html,toc:[{id,text}]}], citations:{<id>:{kind,path,l1,l2,text,hl,href_rel,href_gh,page_img}}, library:{md:[{path,title,html,headings}],pdf:[...],img:[...],docx:[...]}, glossary:{}, search:[{lesson,anchor,text_norm,snippet}], config:{ten,nhom,ngay_bao_ve,thu_tu}}`. Template (T2) chỉ đọc JSON này (có JSON mẫu `scripts/hoc/fixtures/sample.json` do T2 tự tạo để chạy độc lập).

## Cấu hình & ai sửa
| Giá trị | Chỗ | Ai sửa, ở đâu |
|---|---|---|
| tên, nhóm, ngày bảo vệ, thứ tự bài, danh sách chặn tài khoản demo, allowlist md thư viện | `docs/bao-ve/cong-hoc/config.yml` | Giang bằng Notepad (D6, chưa có UI sửa — theo yêu cầu, không đưa vào tasks) |
| Số bài, ngưỡng 40 dòng/60 khối/60MB | hằng ở đầu `build.py` | chỉ lập trình viên |

## Dữ liệu & migration
Không có DB/migration. `dist/` là sản phẩm sinh ra: thêm `docs/bao-ve/cong-hoc/dist/` vào commit hay `.gitignore`? Mặc định D9 (dưới): commit `dist/` để Giang mở ngay mà không cần Python.

## Bảo mật · Hiệu năng · Đồng thời
- Bảo mật: L4 quét đầu ra; chỉ nhúng đoạn trích ≤40 dòng; allowlist md; không copy `.env`/`application-*.yml`; HTML sinh qua escape (md `safe_mode` tương đương: tự `html.escape` văn bản code và tên file; chặn `<script>` trong md bài).
- Hiệu năng: HTML ước vài MB, JSON parse 1 lần; chỉ mục tìm là mảng đã chuẩn hoá, duyệt tuyến tính ≤ vài nghìn đoạn (<100ms). PDF 1 file ~ vài MB, chỉ mở khi bấm.
- Đồng thời: không có; ghi dist bằng thư mục tạm + đổi tên.

## Tương thích ngược, rollout & rollback
Thêm mới nên không có tương thích ngược. Rollback = xoá thư mục (revert commit). `docs/bao-ve/doc-hieu-code.md` giữ nguyên làm nguồn (B4/B5 trích từ đó; `file:dòng` cũ có thể lệch từ `3fbaeda` → script báo, tác giả sửa theo dòng thật).

## Chiến lược test (AC → test)
Không có mã sản phẩm; "test" = lệnh script + mở tay.
| AC | Loại | Vị trí / lệnh | Ghi chú |
|---|---|---|---|
| AC-1, AC-2 (cấu trúc), AC-3 (nhãn), AC-19, AC-15 (đếm) | S | `build.py --check` (L1,L3,L8) | lint |
| AC-2 (khớp test thật B4/B5) | T | `[[src …Test.java]]` + người tính lại; fact-check T16 | |
| AC-4, AC-16 | S | `scripts/hoc/tests/test_build.py`: dựng fixture, sửa 1 ký tự nguồn → phải FAIL, `dist` cũ còn nguyên | pytest/unittest stdlib |
| AC-6 | S+T | test PDF (`q` sai trang → FAIL) + T15 mở Chrome | |
| AC-5, 7, 8, 10, 17 | T | T15: mở `file://`, chụp 1366×768 và 390×844 (Chrome headless hoặc công cụ trình duyệt), `ui/soi.md` | đo tìm kiếm ≤1s |
| AC-9, 12 | S+T | L4, L6 + DevTools Network | |
| AC-11 | S | L5 + `{{count}}` | |
| AC-13, 14 | T | T17 fact-check B10 đối chiếu `specs/`, phản hồi thầy | |
| AC-18 | S | L7 + đo load 1 lần | |
| AC-20 | T | `specs/<id>/review.md` do T18 | |

## Mặc định thêm (design)
| Mã | Mặc định | Gõ để sửa |
|---|---|---|
| D9 (đã chốt) | KHÔNG commit `dist/` (`.gitignore`); commit nguồn và `build.py`; bản dựng giao người dùng bằng cách chép vào một thư mục dễ mở | — |
| D10 | Python = `C:\Users\Admin\anaconda3\python`; cần `markdown`, `PyMuPDF` | `D10: dùng stdlib` |
| D11 (đã chốt) | Cấu hình JSON hoặc YAML tuỳ T1 kiểm `import yaml` thực tế | — |
| D12 | Bài mới B12 "Review và đánh giá code" đặt thứ tự sau B9, trước B10 | `D12: đổi số/thứ tự` |

## Giả định cần xác nhận
| # | Giá trị | Chỗ | Ai xác nhận |
|---|---|---|---|
| G1 | Chrome là trình duyệt bảo vệ | T8 | Giang |
| G2 | `#page=n` qua file:// mở được; nếu không dùng ảnh trang (phương án chính) | panel PDF | T8 thử 1 ca thật |
| G3 | ≤40 dòng/khối, ≥16px/13px, độ dài bài MỀM (không ngưỡng từ cứng; ≤60 khối code, ≤60 MB toàn trang) | hằng `build.py`, `style.css` | Giang |
| G4 | Commit để kiểm khớp = HEAD nhánh khi dựng; file cần trích phải đã commit (PR #108, #109 đã gộp nên các file đó trích được) | `build.py` | Giang |
| G5 | Allowlist md thư viện: `docs/**/*.md` trừ `docs/anh-chup`, `docs/reports`; loại nếu chứa chuỗi giống bí mật | `config` | Giang |
| G6 | Có CSS in (đã chốt) | `style.css` | — |
| G7 | Ví dụ số tự đặt gắn "minh hoạ" | style guide | Giang |
| G8 | 9 docx đổi sang PDF bằng LibreOffice một lần; bố cục có thể lệch nhẹ so với bản Word | T1 | Giang |
| G9 | Ví dụ giọng XẤU ở mục 4 là bản dựng lại theo mô tả "máy móc, ngắn gọn" (chưa có văn bản gốc người dùng chê) | design mục 4 | Giang đưa mẫu thật nếu có |

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
Chưa xác minh: `#page=n` của Chrome PDF viewer qua file://; không tra web (phạm vi nội bộ, trần tool-use). Có phương án dự phòng (ảnh trang).

## Tự phản biện
- R1: Lỗi nội dung sai so với nguồn dù trích dẫn khớp (agent hiểu nhầm). Xử: AC-2 khớp test thật; T16/T17 fact-check; Giang đọc B3–B5, B10 (Q3=A).
- R2: Regex macro mong manh (dòng có `]]` trong code). Xử: macro chỉ ở md bài, code lấy từ nguồn; test_build.py có ca biên.
- R3: HTML quá nặng/Chrome chậm với PDF base64. Xử: PDF không nhúng base64 mà để `assets/`; chỉ mục tìm gọn; đo ở T15.

## Kiểm tra rủi ro
- Chạm hợp đồng công khai: không · Schema/migration dữ liệu: không · Tiền/bảo mật/phân quyền: không (rủi ro lộ bí mật qua nội dung: luật quét bí mật) · Lõi dùng chung: không.
- Khuyến nghị `risk: normal`: không đụng mã sản phẩm; rủi ro chính là sai/máy móc nội dung → phép thử "chỉ đọc bài" + fact-check ở T8 + Giang duyệt B4, B5, B10, B12.
- Rủi ro mới (bản 8 WP): chỉ 1 tester gộp nên ít vòng sửa (xử: nếu T8 báo bài trượt, orchestrator báo người dùng quyết thêm agent); docx→PDF có thể vỡ bố cục (xử: liệt kê + tải docx); không commit `dist/` nên người dùng phải nhận bản chép sẵn.
- Còn lại: trích lệch khi nguồn đổi → AC-16; Chrome chặn PDF/file:// → ảnh trang; dung lượng → đo ở T1/T8.

## Câu hỏi mở
Không có BLOCKING. Q1–Q3 đã duyệt = A (xem requirements).


## Lịch sử chỉnh sửa
- Theo advice.md (ĐIỀU CHỈNH): thêm B12 Review; cú pháp còn 5; lint còn K1–K3; mạch bài mềm thay 6 phần cứng + ví dụ giọng XẤU/TỐT + phép thử "chỉ đọc bài"; 8 WP; D9 không commit dist; docx→PDF (A5). Các mục Hợp đồng dữ liệu/Bố cục giữ nguyên, trừ bỏ `glossary`/quiz khỏi JSON (T1/T2 bỏ trường tương ứng).
