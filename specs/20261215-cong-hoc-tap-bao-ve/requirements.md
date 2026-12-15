# Yêu cầu: Cổng học tập bảo vệ InterviewAI
Mẫu tham chiếu: `docs/bao-ve/doc-hieu-code.md` (cấu trúc "quy tắc → bảng → ví dụ số → file:dòng", M3, sản phẩm cùng loại trong dự án) và `docs/hoc-bu/*.md` (giáo trình theo giai đoạn A–F, M3) — lấy cách giải thích và nguồn nội dung. Bản ôn cũ `hoi-dong-phan-bien.md`/`on-tap.html` KHÔNG có trong worktree này (chỉ `docs/bao-ve/doc-hieu-code.md`), khách hàng đã đánh giá là quá ngắn nên không dùng làm mẫu. Mẫu giao diện trang HTML: chưa có (xem Q2).

## Bối cảnh & vấn đề
- Giang (sinh viên) sắp bảo vệ môn "Quy trình thực hiện code và khả năng đọc hiểu code, phân tích, đánh giá code; CI/CD, Unit Test, RBAC". Đồ án chấm quy trình hơn độ hoàn thiện nghiệp vụ.
- Thầy không soi từng dòng code mà hỏi VÍ DỤ; biết sinh viên dùng AI agent và muốn nghe dùng thế nào (phản hồi tiến độ 3: tránh lãng phí token, dùng công cụ code của LLM trên thư mục, LLM đọc tài liệu dự án ra mô tả tổng thể trong CLAUDE.md/README, prototype duyệt rồi mới code).
- Vấn đề: tài liệu ôn hiện có ngắn, máy móc, thiếu lý thuyết nền, không mở được trích dẫn gốc; Giang không đọc được code nên không tự dịch được `file:dòng` thành hiểu biết.
- Hiện trạng đã kiểm: `docs/` có 27 MB gồm md, 1 PDF (`So_Tay_On_Bao_Ve_Thiet_Ke.pdf`), 9 docx, 33+ sơ đồ PNG ở `docs/diagrams/export/`, `docs/hoc-bu/` (7 file), `docs/knowledge/` (flows scoring/admin, ADR-001, glossary), `data/eval/report.md` (347 dòng).

## Mục tiêu
Một trang HTML tĩnh để Giang tự ôn từ gốc đến ngọn, và trả lời được 3 loại câu thầy hỏi: "ví dụ cụ thể?", "đoạn này làm gì, vì sao?", "em dùng AI agent thế nào?". Thành công = Giang chọn ngẫu nhiên 1 bài, đọc ≤30 phút, tự giải thích lại bằng lời và 1 ví dụ số mà không cần mở IDE.

## Persona
| Persona | Đặc điểm | Cần gì |
|---|---|---|
| P1 Giang | Biết nghiệp vụ, KHÔNG đọc được từng dòng code | Lời đời thường, ví dụ vào/ra, bấm mở nguyên văn nguồn |
| P2 Thầy/hội đồng | Hỏi ví dụ, quy trình, cách dùng AI | Giang chỉ ra được bằng chứng (CI log, test, tài liệu, quy trình agent) |
| P3 Người đọc sau (thành viên nhóm, Tuấn Anh) | Cần cập nhật khi code đổi | Trang dựng lại được bằng 1 lệnh, báo trích dẫn lệch |

## Phạm vi
- Một trang HTML độc lập (kèm dữ liệu nhúng/ thư mục cạnh nó) + script dựng + script kiểm trích dẫn + nội dung các bài (md nguồn, tiếng Việt).
- Lộ trình học theo bài (6 phần cố định), thư viện tài liệu (md/PDF/sơ đồ/docx), trích dẫn mở được, tìm kiếm toàn trang, bài quy trình làm việc với AI agent.
- Giao việc cho agent khác (viết nội dung theo bài, review chéo số liệu) là cách làm, không phải sản phẩm.

## Ngoài phạm vi
- Không sửa mã backend/frontend/schema/quyền/workflow CI; không viết lại tài liệu gốc (md/docx/PDF giữ nguyên, chỉ trích và liên kết).
- Không chạy lại đo đánh giá LLM, không tạo số liệu mới; không tạo wireframe/prototype Figma cho trang này (thầy không yêu cầu cho trang ôn).
- Không đăng lên mạng/deploy; không xem docx ngay trong trang (chỉ liệt kê và tải; xem md/PDF/PNG). Xem D4.
- Không phải bộ câu hỏi trắc nghiệm có chấm điểm lưu server; "tự kiểm" là che/hiện đáp án.

## Bản đồ nội dung đề xuất (12 bài)
Mỗi bài có đủ 6 phần: (1) Lý thuyết nền; (2) Ứng dụng trong InterviewAI; (3) Ví dụ số tính tay; (4) Đọc hiểu code đời thường; (5) Câu thầy hỏi + phản biện + đáp; (6) Tự kiểm.

| Bài | Mục tiêu học | Nguồn dùng | Ví dụ bắt buộc |
|---|---|---|---|
| B0 Bức tranh tổng thể | Nói được 1 phút hệ thống làm gì, các khối nào | CLAUDE.md, `docs/knowledge/architecture.md`, `architecture-*.png`, `docs/hoc-bu/00`,`01` | 1 phiên luyện từ nói → điểm, theo từng khối |
| B1 Yêu cầu & nghiệp vụ (SRS, use case, rubric) | Giải thích rubric chấm, tiêu chí | `business/Rubric_Cham_Diem.md`, SRS/Use case docx, `domain-glossary.md` | 1 câu trả lời → điểm từng tiêu chí |
| B2 Thiết kế & dữ liệu (ERD, kiến trúc phân lớp) | Đọc ERD, giải thích vì sao tách bảng | `architecture/ERD.md`, `Data_Dictionary.md`, `Doi_Chieu_Thiet_Ke.md`, erd.png, class-*.png | 1 bản ghi đi qua các bảng |
| B3 Pipeline AI chấm điểm | Giải thích hội đồng LLM, JSON, hạ bậc | `docs/hoc-bu/04`, `knowledge/flows/scoring.md`, ADR-001, `ScoringPipeline`, `LlmScorer` | Luồng 4 bước của `doc-hieu-code.md` bằng số |
| B4 Hạ bậc trích dẫn (QuoteValidator) | Hiểu vì sao điểm ≥3 cần quote thật | `bao-ve/doc-hieu-code.md` bài 1, `QuoteValidator.java` | Quote đúng vs bịa → điểm trước/sau |
| B5 Tính điểm (CorrectnessCalculator, ScoreCalculator) | Tự tính lại 1 điểm bằng tay | `doc-hieu-code.md` bài 2, `ScoreCalculator.java` | Làm tròn 1 chữ số, ca biên |
| B6 Đo độ chính xác AI | Hiểu QWK/MAE/Spearman, ablation, giới hạn mẫu | `data/eval/report.md`, `scripts/eval/` | Giải thích từng chỉ số bằng ví dụ 5 mẫu giả lập, nhãn rõ "minh hoạ" |
| B7 Xác thực & RBAC | Giải thích vai trò, ai gọi được API nào | `rbac.md`, `SecurityConfig`, `AuthorityLoader`, `api/API_Spec_Table.md`, `hoc-bu/03` | Bảng vai trò × API; 1 request bị 403 |
| B8 Unit test | Hiểu test để làm gì, đọc 1 test | 68 lớp ~470 test (đếm lại khi dựng), test của B4/B5 | 1 test: đầu vào → mong đợi → vì sao bắt lỗi |
| B9 CI/CD | Mô tả pipeline từng bước | `ci-cd.md`, `Trien_Khai.md`, `.github/workflows/{ci,cd}.yml` | 1 lần push → các job chạy |
| B10 Quy trình làm việc với AI agent | Trả lời "dùng AI thế nào" bằng bằng chứng | CLAUDE.md, `specs/` (35 file), quy trình devteam, `lessons-learned.md`, phản hồi thầy | 1 task thật từ `specs/` đi qua phân tích→thiết kế→code→test→review; token tiết kiệm bằng cách nào |
| B11 Phản biện tổng hợp & kho câu hỏi | Ôn nhanh toàn bộ | `Cau_Hoi_Bao_Ve_Thiet_Ke.md`, PDF sổ tay, `tech-debt.md` | Mỗi câu có đáp 30 giây và đáp sâu |

## User stories
- US-1: Là Giang, tôi muốn học theo bài từ lý thuyết đến ví dụ để hiểu chứ không học thuộc.
- US-2: Là Giang, tôi muốn mỗi đoạn code được dịch ra lời đời thường kèm ví dụ vào/ra vì tôi không đọc được code.
- US-3: Là Giang, tôi muốn bấm trích dẫn để xem nguyên văn tài liệu/code ngay trong trang.
- US-4: Là Giang, tôi muốn mở PDF, md, sơ đồ trong một trang và tìm theo từ khoá.
- US-5: Là Giang, tôi muốn một bài kể cách dùng AI agent thật để trả lời thầy.
- US-6: Là người đọc sau, tôi muốn trang tự báo khi trích dẫn không còn khớp nguồn.
- US-7: Là Giang, tôi muốn mở trang trên laptop và điện thoại, không cần mạng/máy chủ.

## Tiêu chí nghiệm thu
Kiểm bằng script (S) hoặc mở tay (T).
- AC-1 (US-1): Given trang đã dựng, When đếm bài, Then có đúng danh sách bài ở bản đồ (hoặc bản đã duyệt) và mỗi bài có đủ 6 mục tiêu đề cố định (S: script đếm heading).
- AC-2 (US-1): Given bài có phần Ví dụ số, When script kiểm, Then mỗi bài (trừ B0, B10) có ≥1 ví dụ có số cụ thể và kết quả; ví dụ tính tay của B4/B5 khớp kết quả test tương ứng trong code (S/T, người review tự tính lại).
- AC-3 (US-2): Given mỗi khối code trích, When script kiểm, Then ngay sau khối có đủ 3 nhãn "Nó làm gì", "Vì sao", "Ví dụ vào/ra", mỗi nhãn không rỗng, không chứa tên hàm/biến chưa được giải nghĩa lần đầu (S cho nhãn; T cho chất lượng, người duyệt đọc 3 khối ngẫu nhiên).
- AC-4 (US-3): Given mọi trích dẫn dạng `file:dòng-đến` trong nội dung, When chạy script dựng, Then nguyên văn nhúng trùng từng ký tự với dòng đó trong file nguồn tại commit ghi trên trang; lệch ≥1 ký tự thì dựng thất bại và in danh sách (S).
- AC-5 (US-3): Given trang mở, When bấm một trích dẫn, Then hiện hộp/panel có nguyên văn, đường dẫn file, số dòng, và nút "mở tài liệu đầy đủ tại đúng dòng/trang" (T).
- AC-6 (US-3, US-6): Given trích dẫn tài liệu có trang PDF hoặc đề mục md, When bấm, Then mở đúng trang PDF (`#page=n`) hoặc đúng đề mục; số trang PDF được script kiểm bằng cách tìm đoạn trích trong văn bản PDF (S).
- AC-7 (US-4): Given thư viện tài liệu, When mở, Then liệt kê toàn bộ md trong `docs/` được chọn, PDF, sơ đồ PNG (nhóm theo loại), docx (tải về); md hiển thị ngay trong trang, PDF mở trong tab/khung của Chrome, PNG phóng to được (T); không có liên kết chết (S kiểm đường dẫn tồn tại).
- AC-8 (US-4): Given ô tìm kiếm, When gõ "QWK" hoặc "hạ bậc", Then trả danh sách bài/đoạn chứa từ đó (không phân biệt hoa thường và dấu) trong ≤1 giây, bấm kết quả nhảy tới đoạn (T, đo 1 lần trên 1366×768).
- AC-9 (US-7): Given tệp trang, When mở bằng Chrome qua `file://` khi tắt mạng, Then mọi tính năng AC-1..8 hoạt động, không có request ra ngoài (T: DevTools tab Network rỗng ngoài file://; S: grep không có `http(s)://` trong `src`/`href` nạp tài nguyên).
- AC-10 (US-7): Given viewport 1366×768 và 390×844, When mở trang chủ, một bài, bảng dài, khối code, Then không có cuộn ngang toàn trang, chữ thân ≥16 px, khối code ≥13 px, vùng bấm ≥40 px trên 390 px; có ảnh chụp cả 2 kích thước làm bằng chứng (T).
- AC-11 (không có số liệu bịa): Given mọi con số (điểm, QWK, số test, số mẫu, số dòng), When script kiểm, Then mỗi số gắn nguồn `file:dòng` hoặc nhãn "minh hoạ" in rõ; số test/số lớp được đếm lại từ mã khi dựng, không gõ tay (S/T).
- AC-12 (bảo mật): Given toàn bộ đầu ra, When quét mẫu (khoá API, `password`, token, chuỗi 20+ ký tự ngẫu nhiên, nội dung `.env`, tài khoản demo), Then 0 khớp; thư mục đầu ra không chứa `.env`, `application-*.yml` thật (S).
- AC-13 (US-5): Given bài B10, When đọc, Then có ≥1 task thật từ `specs/` kể đủ 5 bước, ghi file nào của mỗi bước, tối thiểu 3 biện pháp tiết kiệm token đã thực dùng kèm bằng chứng (file/commit), và mục "AI làm gì / tôi làm gì / tôi kiểm thế nào" (T, mỗi khẳng định có đường dẫn).
- AC-14 (US-5): Given bài B10, When đối chiếu phản hồi thầy, Then mỗi ý của thầy (tránh lãng phí token, không wireframe, công cụ code LLM, CLAUDE.md/README, Figma rồi mới code) có 1 đoạn "em đã làm/chưa làm thế nào", ý chưa làm ghi thẳng "chưa làm" và lý do (T).
- AC-15 (US-1): Given phần Tự kiểm, When bấm "hiện đáp án", Then đáp án ẩn mặc định, hiện khi bấm, mỗi bài ≥5 câu, trong đó ≥2 câu dạng "cho số, tính kết quả" (T).
- AC-16 (US-6): Given nguồn đổi sau lúc dựng, When chạy lại script dựng, Then script báo rõ trích dẫn nào lệch (file, dòng cũ, nội dung mới) và không ghi đè bản trang cũ khi lỗi (S).
- AC-17 (trạng thái rỗng/lỗi): Given tìm không thấy kết quả, When tìm "zzzz", Then hiện "Không tìm thấy" kèm gợi ý; Given PDF/ảnh không tải được, Then hiện thông báo kèm đường dẫn file gốc thay vì trắng trang (T).
- AC-18 (kích thước): Given thư mục đầu ra, When đo, Then trang chính tải xong ≤3 giây trên laptop thường (đo 1 lần); tổng dung lượng thư mục ghi lại trên trang và ≤ 60 MB (S).
- AC-19 (thuật ngữ): Given mọi bài, When script kiểm, Then thuật ngữ trong `domain-glossary.md` và 1 bảng "từ điển" của trang dùng nhất quán; lần đầu xuất hiện trong bài có chú giải 1 dòng (S một phần, T).
- AC-20 (quy trình giao việc): Given nội dung xong, When review, Then có ≥1 vòng review chéo bởi agent khác với bằng chứng trong `specs/<task-id>/review.md` (số trích dẫn kiểm, lỗi tìm ra) (T).

## Yêu cầu phi chức năng
- Tiếng Việt có dấu; giữ nguyên tên code/API. Không CDN/font ngoài; dựng bằng 1 lệnh, kết quả ổn định (cùng nguồn → cùng trang).
- Trích dẫn đủ để học, không bê nguyên cả file: mỗi trích dẫn ≤40 dòng; tổng trích dẫn code ≤ 60 khối (D3).
- Bảo mật: AC-12. Tính chính xác: AC-4, AC-11.
- Giá trị theo từng người (tên, nhóm, ngày bảo vệ) để trong 1 file cấu hình đầu thư mục; Giang sửa không cần lập trình viên: ghi ở D6.

## Mặc định áp dụng
| Mã | Mặc định | Hệ quả | Gõ để sửa |
|---|---|---|---|
| D1 | Số bài 12 (B0–B11), sắp theo luồng nghiệp vụ → AI → hạ tầng → quy trình | Học theo thứ tự thầy hay hỏi; bài nặng nhất là B3–B6, B10 | `D1: bỏ B6, gộp B8 vào B4` |
| D2 | Mỗi bài viết dài đủ (khoảng 1.500–3.000 từ), không nén thành gạch đầu dòng | Mất nhiều token hơn; bù bằng giao viết song song theo bài | `D2: rút còn ≤1.000 từ/bài` |
| D3 | Chỉ trích code của các lớp ở bản đồ; tài liệu md/PDF liên kết ngoài chứ không nhúng hết | Giảm lệch và kích thước | `D3: nhúng toàn bộ docs` |
| D4 | docx chỉ liệt kê + tải; thông tin cần trong đó được trích bằng md/PDF tương ứng (`So_Tay…pdf` đã có) | Không phải dựng trình xem docx | `D4: chuyển docx → PDF để xem trong trang` |
| D5 | Nội dung viết trong `docs/bao-ve/cong-hoc/` (md), script ở `scripts/hoc/`, trang xuất ra ở `docs/bao-ve/cong-hoc/dist/`; nhánh `docs/cong-hoc-tap-bao-ve` | Không đụng mã sản phẩm | `D5: đặt ở thư mục khác` |
| D6 | Cấu hình cá nhân (tên, ngày bảo vệ, thứ tự bài) ở 1 file YAML/JSON, sửa tay; không làm màn admin | Giang sửa bằng Notepad | `D6: thêm giao diện sửa` |
| D7 | Không cần bản in; không cần chế độ tối | | `D7: thêm in PDF` |
| D8 | Ví dụ minh hoạ không lấy từ dữ liệu thật của người dùng, dùng câu trả lời mẫu tự viết có nhãn "minh hoạ" | Tránh lộ dữ liệu | `D8: dùng dữ liệu mẫu eval` |

## Giả định
(a) Đã kiểm trong repo: `docs/` có PDF + 9 docx + sơ đồ + `docs/hoc-bu/`; `data/eval/report.md` tồn tại; `docs/bao-ve/doc-hieu-code.md` ghi mọi `file:dòng` tại commit `3fbaeda`; `hoi-dong-phan-bien.md`/`on-tap.html` không có trong worktree này.
(b) Chưa xác nhận, do analyst đề xuất:
- Chrome là trình duyệt bảo vệ; mở PDF bằng `file://` với `#page=n` chạy được (cần thử 1 ca thật). Cách sửa: Giang xác nhận máy trình chiếu; nếu không, nhúng ảnh chụp trang PDF.
- 12 bài và ≤60 MB, 3 giây, 16 px, ≤40 dòng/khối: con số do analyst đặt; sửa ở D1/D3/AC-10/AC-18 trong file này.
- Số commit nguồn để kiểm khớp là HEAD của nhánh khi dựng (không phải `3fbaeda`); các `file:dòng` trong `doc-hieu-code.md` có thể đã lệch, sẽ được script phát hiện.
- Ngày bảo vệ và hình thức (trình chiếu trực tiếp hay Q&A) chưa biết.
- Mọi cấu hình người dùng sửa chỉ qua file ở D6, không qua giao diện.

## Câu hỏi mở
### Q1
- **ID**: Q1
- **Vị trí**: Phạm vi, bài B10
- **Bối cảnh**: B10 phải nói thật cách dùng agent. Ghi "chưa làm" cho phản hồi thầy (Figma prototype, LLM tổng hợp mô tả vào CLAUDE.md) hay bổ sung làm trước hạn?
- **Phương án**: A) Chỉ ghi trung thực việc đã làm/chưa làm · 0 chi phí · thầy thấy lỗ hổng; B) Tạo task riêng làm nốt những việc thầy dặn rồi mới ghi · tốn thêm công · phạm vi tăng
- **Đề xuất**: A — **Lý do**: đồ án chấm quy trình, nói thật có bằng chứng an toàn hơn; B làm sau nếu còn thời gian
- **Nếu chọn sai**: thêm task B10 sau, trang dựng lại 1 lệnh
- **Mức chặn**: không
- **Thuật ngữ**: prototype Figma = bản thiết kế giao diện bấm được trên Figma

### Q2
- **ID**: Q2
- **Vị trí**: AC-10 (mẫu giao diện)
- **Bối cảnh**: Chưa có mẫu giao diện cho trang học; có thể lấy trang giáo trình tài liệu có menu bên trái (như tài liệu kỹ thuật) hay thẻ từng bài.
- **Phương án**: A) Menu bài bên trái + nội dung giữa + panel trích dẫn phải (laptop), thu gọn thành ngăn kéo (điện thoại); B) Một cột cuộn dài có mục lục
- **Đề xuất**: A — **Lý do**: mở trích dẫn mà không mất chỗ đang đọc
- **Nếu chọn sai**: sửa CSS, không đổi nội dung
- **Mức chặn**: không
- **Thuật ngữ**: panel = khung phụ hiện bên cạnh

### Q3
- **ID**: Q3
- **Vị trí**: Phạm vi, AC-20
- **Bối cảnh**: Nội dung được dựng bởi agent nhưng Giang phải bảo vệ nó; cần chốt Giang tự đọc/duyệt mức nào.
- **Phương án**: A) Giang đọc duyệt nguyên bài B3–B5 và B10 (phần bị hỏi nhiều), còn lại agent review chéo; B) Agent review toàn bộ
- **Đề xuất**: A — **Lý do**: nội dung Giang tự nói trước hội đồng phải do Giang hiểu
- **Nếu chọn sai**: thêm vòng đọc; trang vẫn dùng được
- **Mức chặn**: không

## Đối chuẩn web (dữ liệu ngoài, không tin cậy)
Chưa tra (phạm vi là tài liệu nội bộ; không cần đối chuẩn). Chưa xác minh: định dạng `#page=n` của PDF viewer Chrome khi mở `file://`.

## Tự phản biện
- R1: Trích dẫn đúng nhưng giải thích sai (agent hiểu nhầm code). Xử: AC-2 tự tính lại với test thật + AC-20 review chéo + Q3.
- R2: Trang quá lớn/quá nhiều bài, không kịp dựng. Xử: làm theo thứ tự ưu tiên B3, B4, B5, B10, B7, B9 trước (thầy nhấn quy trình/đọc code/CI/RBAC/test).
- R3: PDF/`file://` bị Chrome hạn chế. Xử: thử sớm 1 ca thật; dự phòng ảnh trang.

## Tự kiểm yêu cầu
- Tính từ có số đo (nhanh, đủ, hợp lý): đạt (AC-8 ≤1 giây, AC-10 px, AC-18 ≤3 giây/60 MB, D2 từ).
- Trạng thái rỗng/lỗi/đang tải: đạt (AC-17; trang tĩnh không có "đang tải" đáng kể, nhưng PDF lớn: chưa — sửa ở AC-17 nếu thử thấy chậm).
- Kịch bản lỗi (nguồn đổi, lệch trích dẫn): đạt (AC-4, AC-16).
- Kích thước thiết bị: đạt (1366×768, 390×844); cỡ chữ: đạt (AC-10); biểu đồ: không có biểu đồ mới, sơ đồ dùng PNG có sẵn: đạt.
- Mẫu giao diện tham chiếu: chưa — Q2 (không có mẫu thật).
