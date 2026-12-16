# Quy trình thiết kế và phát triển giao diện InterviewAI: Figma, Claude, frontend và backend

| Mục | Nội dung |
|---|---|
| Dự án | InterviewAI: luyện phỏng vấn bằng giọng nói, chấm điểm bằng AI |
| Phạm vi | Khu ứng viên và khu quản trị: từ tài liệu đặc tả, khảo sát hệ thống tương tự, thiết kế trong Figma, đến mã frontend và backend |
| Tài liệu đặc tả (đầu vào) | `docs/business/` (SRS, đặc tả use case, user story, rubric, danh mục ngành và vị trí, báo cáo khảo sát), `docs/api/openapi.yaml`, `docs/architecture/` |
| Tài liệu đi kèm | `docs/design/Thiet_Ke_UI_UX.md` (đặc tả từng màn hình), `docs/knowledge/` (kiến trúc, quy ước, luồng), `docs/rbac.md` (phân quyền) |

---

## 1. Mục đích và cách dùng tài liệu

Tài liệu mô tả cách dự án đi từ yêu cầu nghiệp vụ đến một sản phẩm chạy được, gồm ba phần nối với nhau:

1. **Quy trình thiết kế UX/UI** (mục 3 đến 12): lấy đặc tả và hệ thống tương tự làm đầu vào, thiết kế trong Figma, dùng Claude (plugin Figma) sinh thêm màn hình và sinh mã giao diện từ thiết kế.
2. **Quy trình phát triển frontend và backend** (mục 13 đến 18): cách làm một chức năng từ cơ sở dữ liệu, API đến giao diện, kèm chuẩn kỹ thuật dùng chung, phần riêng cho khu ứng viên (mục 15) và khu quản trị (mục 16).
3. **Tiêu chí hoàn thành và bài học** (mục 19, 20), cùng các phụ lục mẫu và bản đồ tệp.

Quy trình áp dụng cho **cả hai khu**: ứng viên và quản trị. Chỗ nào hai khu khác nhau thì nêu riêng.

Cách đọc:

| Bạn là | Đọc phần |
|---|---|
| Người làm phân tích, khảo sát | 2, 3 |
| Người thiết kế | 2 đến 12, 19.1, 20.1, phụ lục A, B |
| Lập trình frontend | 10 đến 14, 15.4 đến 15.6 hoặc 16.9, 17, 18, 19.2 |
| Lập trình backend | 13, 14.1, 15.2 và 15.3 hoặc 16.1 đến 16.8, 17, 18, 19.2 |
| Người duyệt hoặc quản lý | 1, 2, 13, 17.2, 18, 19, 20 |

Quy ước dùng trong tài liệu:

- **Nguồn chuẩn** được phân theo loại thông tin (mục 2.1). Khi các nguồn khác nhau, không tự sửa im lặng: ghi vào bảng điểm chưa khớp (mục 9.4) rồi người có thẩm quyền quyết định.
- Màn hình do plugin sinh được đánh dấu **⊕** trong tên và trong tài liệu.
- Tên component, biến, token, tệp được viết bằng phông chữ đơn cách (monospace).
- Mã trong các tài liệu đặc tả: `UC` (use case), `FR` (yêu cầu chức năng), `BR` (quy tắc nghiệp vụ), `AC` (tiêu chí chấp nhận), `UI` (yêu cầu giao diện), `DR` (yêu cầu dữ liệu), `AIR` (yêu cầu đặc thù AI), `SR` và `GAP` (yêu cầu và khoảng trống rút ra từ khảo sát), `SYS` (hệ thống được khảo sát).

---

## 2. Bức tranh tổng thể

### 2.1 Các nguồn sự thật và vai trò

| Nguồn | Nằm ở đâu | Là nguồn chuẩn về | Ai được sửa |
|---|---|---|---|
| Tài liệu đặc tả | `docs/business/SRS_Luyen_Phong_Van_AI_v1.0.docx`, `Dac_Ta_Use_Case.docx`, `User_Story.docx`, `Rubric_Cham_Diem.md`, `Danh_Muc_Nganh_Vi_Tri.md` | Nghiệp vụ: hệ thống *phải làm gì*, quy tắc, tiêu chí chấp nhận | Người phân tích, qua quyết định có ghi lại |
| Khảo sát hệ thống tương tự | `docs/business/2. Báo cáo khảo sat hệ thống.docx` | Chỉ là **tham khảo**: mẫu tốt, khoảng trống, bài học; không quyết định yêu cầu | Người làm khảo sát |
| Thiết kế | File Figma `InterviewAI-Prototype`, 3 trang: `ứng viên`, `component`, `admin` | Hình thức: bố cục, nội dung chữ, trạng thái, hệ thống thiết kế | Người thiết kế |
| Tài liệu thiết kế | `docs/design/Thiet_Ke_UI_UX.md` | Bản chữ của thiết kế: sitemap, luồng, đặc tả màn, điểm chưa khớp | Người thiết kế và lập trình (qua đề xuất) |
| Hợp đồng API | `docs/api/openapi.yaml`, `docs/architecture/Data_Dictionary.md` | Dữ liệu mà màn hình được phép đòi | Lập trình backend |
| Mã nguồn và kiểm thử | `frontend/src`, `backend/src` | Hành vi thật của hệ thống | Lập trình |

Nguyên tắc khi các nguồn mâu thuẫn:

1. Về nghiệp vụ: bản đặc tả mới nhất (SRS v1.0) và các quyết định đã ghi lại sau đó thắng bản nháp cũ (ví dụ bản nháp BRS/SRS v0.1, báo cáo khảo sát bản nháp).
2. Về hình thức: Figma thắng mã.
3. Về hành vi thật của hệ thống: mã và kiểm thử thắng tài liệu; tài liệu phải được sửa theo.
4. Mọi mâu thuẫn đều được **ghi vào bảng điểm chưa khớp** (mục 9.4) với người quyết định, không để lệch âm thầm.

### 2.2 Dòng chảy từ yêu cầu đến mã

```
[A] Chuẩn bị đầu vào
      ├─ Tài liệu đặc tả (SRS, use case, user story, rubric, danh mục, API)
      └─ Màn hình tham chiếu từ hệ thống tương tự (khảo sát, gap, bài học)
   │
   ▼
[B] Kiến trúc thông tin ── sitemap, luồng, điều hướng
   │
   ▼
[C] Hệ thống thiết kế trong Figma ── Variables, Text styles, Component
   │
   ▼
[D] Vẽ màn hình gốc ── từng màn, trạng thái chính
   │
   ▼
[E] Plugin Claude sinh màn bổ sung ⊕ ── lỗi, rỗng, tải, xác nhận, thành công
   │
   ▼
[F] Rà soát thiết kế ── đối chiếu đặc tả, tham chiếu, checklist
   │
   ▼
[G] Xuất ảnh và cập nhật tài liệu ── pics/, Thiet_Ke_UI_UX.md
   │
   ▼
[H] Claude sinh code từ Figma + làm backend nếu thiếu API
   │
   ▼
[I] Đối chiếu và kiểm tra trực quan ── so với Figma ở 1366 px và 390 px
   │
   ▼
[J] Phản hồi ngược ── sửa Figma hoặc ghi lệch có chủ đích vào tài liệu
   │
   └──► quay lại [A], [C] hoặc [D] khi có thay đổi
```

Các giai đoạn A đến J tương ứng mục 3 đến 12. Giai đoạn H có nhánh backend: khi màn hình đòi dữ liệu chưa có thì làm theo mục 13 đến 16.

### 2.3 Công cụ

| Công cụ | Dùng để | Ghi chú |
|---|---|---|
| Figma | Thiết kế, Variables, Text styles, Component, prototype | File gồm 3 trang; khung desktop rộng 1280 |
| Plugin Figma của Claude (máy chủ Figma MCP) | Claude đọc thiết kế (cấu trúc, ảnh, biến, ngữ cảnh) để sinh code; ghi ngược vào Figma khi cần | Claude Code gọi qua các công cụ `get_*`, `use_figma`; xem phụ lục A |
| `figma-admin-plugin` | Sinh hàng loạt màn trạng thái cho trang `admin` | Plugin riêng của dự án; đã sinh 24 màn bổ sung |
| Claude Code | Sinh và sửa mã frontend và backend, chạy kiểm tra, cập nhật tài liệu | Làm theo mục 10 và 13 |
| Trình duyệt thật (Chrome) | Đối chiếu bản chạy với Figma, đo tràn, chụp minh chứng | Bắt buộc khi đổi bố cục hoặc cuộn |
| Git và GitHub | Lưu phiên bản, review, CI | Commit không nhắc AI (theo `AGENTS.md`) |

Hai thứ dễ nhầm:

- **Plugin Figma của Claude (Figma MCP)** là cầu nối giúp Claude *đọc* thiết kế để viết code, và *ghi* vào Figma khi được yêu cầu.
- `figma-admin-plugin` là plugin riêng của dự án, chạy bên trong Figma để *sinh màn hình* trạng thái. Hai thứ này dùng ở hai giai đoạn khác nhau (E và H).

### 2.4 Hai khu: ứng viên và quản trị

| Khía cạnh | Khu ứng viên | Khu quản trị |
|---|---|---|
| Mục tiêu | Luyện tập, biết câu trả lời yếu ở đâu, thấy tiến bộ | Giữ chất lượng ngân hàng câu hỏi, theo dõi mức sử dụng, chi phí và vận hành |
| Phong cách giao diện | Rộng rãi, khích lệ; một hành động chính mỗi màn; giải thích điểm minh bạch | Bảng mật độ cao, lọc nhanh; xác nhận trước thao tác khó hoàn tác |
| Đặc tả chính | UC1 đến UC7; yêu cầu tài khoản, câu hỏi, ghi âm, chấm điểm, lịch sử | UC8, UC9; quản trị ngân hàng câu hỏi, thống kê hoạt động; quy tắc phân quyền và nhật ký |
| Hệ thống tương tự làm tham chiếu | Google Interview Warmup, Yoodli, Huru, Big Interview (đã khảo sát); X-Interview (`x-interview.com`) làm tham chiếu giao diện | Bằng chứng công khai hạn chế (GAP-03); dùng mẫu giao diện quản trị phổ biến, bộ tham chiếu phải được ghi lại (mục 3.2.8) |
| Trang Figma | `ứng viên` | `admin` (16 màn gốc, 24 màn ⊕) |
| Backend chính | `/auth`, `/questions`, `/practice-sessions`, `/history`; chấm điểm bất đồng bộ | `/admin/**`, `/account`; phân quyền theo permission, ghi nhật ký |
| Rủi ro chính | Ghi âm trên trình duyệt, độ trễ và lỗi dịch vụ AI, dữ liệu giọng nói | Thao tác phá huỷ, phân quyền, lộ dữ liệu nhạy cảm |
| Phần thực hiện | Mục 15 | Mục 16 |

---

## 3. Giai đoạn A: chuẩn bị đầu vào

Mục tiêu: trước khi mở Figma phải có ba thứ.

1. **Đặc tả**: để biết hệ thống *phải làm gì*, theo quy tắc nào, đạt tiêu chí nào.
2. **Màn hình tham chiếu từ hệ thống tương tự**: để biết người khác *làm như thế nào*, chỗ nào còn thiếu, và dự án nên khác ở đâu.
3. **Danh sách màn và trạng thái** suy ra từ hai thứ trên.

Thiết kế không bắt đầu từ trí nhớ hay sở thích cá nhân. Giai đoạn này áp dụng cho cả khu ứng viên và khu quản trị; mỗi khu có bộ đặc tả và bộ tham chiếu riêng.

### 3.1 Tài liệu đặc tả

#### 3.1.1 Bộ tài liệu và điều chúng cho thiết kế biết

| Tài liệu | Vị trí | Cho thiết kế biết |
|---|---|---|
| Proposal | `docs/business/Project_Proposal_Luyen_Phong_Van_AI.docx` | Mục tiêu, phạm vi, người dùng của dự án |
| SRS v1.0 | `docs/business/SRS_Luyen_Phong_Van_AI_v1.0.docx` | Phạm vi Release 1 và ngoài phạm vi; yêu cầu chức năng theo nhóm (tài khoản, ngân hàng câu hỏi, ghi âm, chấm điểm AI, phản hồi TTS, lịch sử, quản trị câu hỏi, thống kê); yêu cầu giao diện (`UI-xx`); quy tắc nghiệp vụ (`BR-xx`); yêu cầu dữ liệu (`DR-xx`); yêu cầu đặc thù AI (`AIR-xx`); yêu cầu phi chức năng (hiệu năng, bảo mật, tương thích); tiêu chí nghiệm thu (`AC-xx`); ma trận truy vết |
| Đặc tả use case | `docs/business/Dac_Ta_Use_Case.docx` | UC1 đến UC9: tác nhân, luồng chính, luồng thay thế, ngoại lệ. Mỗi luồng thay thế và ngoại lệ là **một trạng thái màn hình** cần thiết kế |
| User story | `docs/business/User_Story.docx` | Mục tiêu của người luyện tập và quản trị viên theo ngôn ngữ người dùng; dùng để đặt tên hành động và thứ tự ưu tiên |
| Rubric chấm điểm | `docs/business/Rubric_Cham_Diem.md` | Tiêu chí, trọng số theo loại câu hỏi, thang điểm, ngưỡng tốc độ nói và từ đệm: nội dung chữ và số trên màn Kết quả |
| Danh mục ngành và vị trí | `docs/business/Danh_Muc_Nganh_Vi_Tri.md` | Giá trị bộ lọc và biểu mẫu câu hỏi |
| Báo cáo khảo sát | `docs/business/2. Báo cáo khảo sat hệ thống.docx` | Hệ thống tham chiếu, khoảng trống, bài học thiết kế (mục 3.2) |
| Hợp đồng API và từ điển dữ liệu | `docs/api/openapi.yaml`, `docs/architecture/Data_Dictionary.md`, `ERD.md` | Dữ liệu và mã lỗi mà màn hình được phép dùng |
| Sơ đồ | `docs/diagrams/` (use case, activity, sequence, ERD...) | Luồng tổng thể để đối chiếu sitemap và luồng màn hình |

#### 3.1.2 Cách khai thác đặc tả cho thiết kế

1. **Đọc bản mới nhất** của từng tài liệu. Bản nháp cũ (BRS/SRS v0.1, báo cáo khảo sát bản nháp) chỉ để tham khảo lịch sử.
2. **Lập danh sách màn từ use case**: mỗi use case ra các màn; mỗi luồng thay thế, ngoại lệ ra thêm trạng thái. Ví dụ đang dùng trong dự án:

| Use case | Màn hình |
|---|---|
| UC1 Đăng ký | Đăng ký; Email đã được sử dụng |
| UC2 Đăng nhập, quên mật khẩu | Đăng nhập, hai lỗi đăng nhập; Quên mật khẩu; Đã gửi email; Đặt mật khẩu mới; Liên kết hết hạn; Đổi thành công |
| UC3 Chọn câu hỏi | Ngân hàng câu hỏi (và rỗng); gợi ý ở Tổng quan |
| UC4 Ghi âm trả lời | Phòng luyện tập các trạng thái: chưa có quyền micro, sẵn sàng, đang ghi, còn 30 giây, nghe lại và nộp |
| UC5 Chấm điểm, xem kết quả | Đang chấm, bốn loại lỗi chấm, kết quả, sửa transcript (luồng thay thế) |
| UC6 Nghe nhận xét | Nút "Nghe AI nhận xét" |
| UC7 Lịch sử, tiến độ | Lịch sử (và rỗng), Tổng quan, Hồ sơ |
| UC8 Quản lý câu hỏi | Admin: Quản lý câu hỏi và các hộp thoại; Cấu hình chấm điểm; Nhật ký |
| UC9 Theo dõi hoạt động | Admin: Tổng quan, Chi tiết người dùng, Xuất báo cáo |

3. **Rút ràng buộc từ yêu cầu giao diện, phi chức năng và nghiệp vụ** và ghi vào từng màn. Ví dụ:
   - Thời lượng ghi âm từ 10 giây đến 3 phút: màn ghi âm phải hiển thị giới hạn, mốc nhắc 02:30, tự dừng ở 03:00.
   - Kết quả AI phải có tuyên bố hỗ trợ luyện tập, không phải quyết định tuyển dụng: màn Kết quả phải có dòng này.
   - Câu hỏi đã có lượt luyện chỉ được ẩn, không xoá: hộp thoại xác nhận của admin phải nói rõ.
   - Một lần nộp chỉ tạo một phiên, hệ thống trả 202 và client theo dõi trạng thái: màn Đang chấm phải có tiến trình và các lối ra khi lỗi.
   - Quản trị viên chỉ xem số liệu luyện tập, không xem mật khẩu, token, bản ghi âm: màn admin không có trường nào hiển thị các dữ liệu này.
4. **Lấy nhãn và số liệu từ nguồn chuẩn**: tên tiêu chí, trọng số, ngưỡng từ rubric; ngành và vị trí từ danh mục; mã lỗi từ hợp đồng API.
5. **Truy vết**: mỗi màn ghi mã `UC`, yêu cầu (`FR`, `UI`) và quy tắc (`BR`, `AC`) liên quan vào bảng đầu vào (mục 3.3). Ma trận truy vết trong SRS là điểm xuất phát.
6. **Ghi mâu thuẫn giữa các tài liệu** vào bảng điểm chưa khớp, không tự chọn. Ví dụ đã gặp: báo cáo khảo sát bản nháp mô tả kết quả theo bốn thành phần STAR cố định, trong khi SRS v1.0 yêu cầu điểm theo tiêu chí rubric và rubric `rubric-v1.0` quy định tiêu chí khác nhau theo loại câu hỏi; màn Kết quả theo bản mới nhất.

### 3.2 Hệ thống tương tự làm điểm tham chiếu

#### 3.2.1 Mục đích

- Học mẫu đã được thị trường kiểm chứng (luồng, bố cục, cách xử lý lỗi) thay vì thiết kế từ đầu.
- Biết chỗ các hệ thống khác còn thiếu để đặt điểm khác biệt có lý do (khoảng trống, `GAP-xx`).
- Có căn cứ khi giải thích quyết định thiết kế với người duyệt.

Tham chiếu để **học nguyên tắc và mẫu tương tác**, không để sao chép (mục 3.2.9).

#### 3.2.2 Chọn hệ thống để khảo sát

1. Chọn **3 đến 5** hệ thống, đại diện cho các hướng tiếp cận khác nhau của cùng bài toán, không chọn năm bản sao của một hướng.
2. Điều kiện: cùng bài toán cốt lõi hoặc cùng loại màn hình đang thiết kế; có tài liệu công khai kiểm chứng được; còn hoạt động, hoặc là mốc lịch sử có nguồn rõ (ghi rõ trạng thái).
3. Gán mã (`SYS-01`, `SYS-02`...) và vai trò trong khảo sát (mốc tham chiếu về điều gì).

#### 3.2.3 Bộ tiêu chí

Mọi hệ thống được chấm trên **cùng một bộ tiêu chí** để tránh đánh giá cảm tính. Bộ tiêu chí của khu ứng viên:

| Nhóm | Tiêu chí | Câu hỏi đánh giá |
|---|---|---|
| Chức năng | Luyện tập | Có luyện theo câu hỏi, vị trí hoặc kịch bản không? |
| Đầu vào | Ghi âm hoặc video | Có thu và phát lại câu trả lời không? |
| AI | Transcript và phản hồi | Có transcript; phản hồi nội dung và cách trình bày không? |
| Phân tích | Cấu trúc, tốc độ nói, từ đệm | Chỉ số có đo lường và giải thích được không? |
| Cá nhân hoá | Vị trí hoặc mô tả công việc | Có tuỳ chỉnh theo vai trò không? |
| Theo dõi | Lịch sử và tiến bộ | Có lưu và theo dõi qua nhiều phiên không? |
| Ngôn ngữ | Tiếng Việt | Có bằng chứng hỗ trợ không? |
| Quản trị | Ngân hàng câu hỏi | Admin có quản lý nội dung và trạng thái không? |
| Tin cậy | Riêng tư và minh bạch | Có bảo vệ dữ liệu và giới hạn suy diễn của AI không? |

Khi tham chiếu thêm theo **loại màn hình** (ví dụ màn đăng nhập, màn bảng điều khiển), bổ sung tiêu chí riêng cho loại màn đó (mục 3.2.8).

#### 3.2.4 Quy tắc bằng chứng

1. Nguồn ưu tiên là trang sản phẩm chính thức, tài liệu trợ giúp công khai, thông báo của nhà cung cấp. Ghi **liên kết và ngày truy cập**.
2. Phân biệt ba loại thông tin: *chức năng quan sát được*, *tuyên bố của nhà cung cấp*, *nhận định của nhóm*. Không suy đoán chức năng chỉ từ thông điệp quảng cáo.
3. Dùng ba ký hiệu: **✓** đã xác nhận, **△** hỗ trợ một phần hoặc chưa rõ, **—** chưa xác nhận từ nguồn công khai. "—" không có nghĩa chắc chắn không tồn tại.
4. Ghi **giới hạn bằng chứng**: không đăng ký gói trả phí, không kiểm thử hộp đen toàn bộ sản phẩm thì đánh giá chỉ dựa trên điều được công bố.
5. Đề xuất rút ra từ khảo sát được phân loại ưu tiên: Must, Should, Could hoặc ngoài phạm vi (mục 3.2.6).

#### 3.2.5 Các hệ thống đã tham chiếu cho khu ứng viên

| Mã | Hệ thống | Vai trò làm tham chiếu | Điều học được | Điều không theo (và lý do) |
|---|---|---|---|---|
| `SYS-01` | Google Interview Warmup (mốc lịch sử) | Transcript, talking points, không chấm điểm | Luồng đơn giản, phản hồi dễ hiểu, không suy diễn quá mức | Không chấm điểm nên không đủ cho rubric; sản phẩm không còn ở địa chỉ cũ |
| `SYS-02` | Yoodli | Roleplay, câu hỏi tiếp theo, chỉ số trình bày | Chỉ số định lượng (tốc độ, độ súc tích), theo dõi tiến bộ, rubric tuỳ chỉnh | Roleplay thời gian thực phức tạp, tốn chi phí AI: để sau |
| `SYS-03` | Huru | Mock interview theo vị trí, STAR, thư viện câu hỏi | Gần bài toán nhất: luồng mock interview, thư viện câu hỏi, phản hồi STAR | Video và subscription làm tăng phạm vi; tuyên bố về độ tự tin cần kiểm chứng |
| `SYS-04` | Big Interview | Học, luyện, nhận phản hồi; lộ trình | Mô hình ba bước rõ; không chỉ cho điểm mà chỉ cách cải thiện | Body language cần webcam, dữ liệu nhạy cảm; phạm vi đào tạo quá lớn cho MVP |
| `SYS-05` | X-Interview (`x-interview.com`) | **Tham chiếu giao diện** cho khu ứng viên: sản phẩm tiếng Việt, cùng thị trường | Thẻ ba bước, mỗi bước có bản xem trước nhỏ; bảng phản hồi có thanh điểm từng tiêu chí kèm điểm mạnh và điểm cần cải thiện; "Câu 2 / 5" cho biết vị trí trong buổi luyện; bước kiểm tra thiết bị trước khi bắt đầu; mục hỏi đáp dạng xổ xuống; ghi rõ phản hồi AI chỉ để tham khảo; bộ câu hỏi theo vị trí và ngân hàng câu hỏi riêng | Gắn luyện phỏng vấn với tìm việc và tạo CV (ngoài phạm vi); luyện theo mô tả công việc dán vào và hội thoại tự nhiên (khác luồng một câu, một bản ghi); quyền luyện theo gói trả phí |

Ghi chú về `SYS-05`:

- **Phạm vi sử dụng: chỉ dừng ở mức tham khảo ý tưởng.** Chỉ học nguyên tắc bố cục và mẫu tương tác; không sao chép giao diện, nội dung, hình ảnh hay thương hiệu; không đưa ảnh chụp vào sản phẩm hoặc tài liệu công bố (mục 3.2.9). Kết quả quan sát không dùng làm căn cứ cho yêu cầu nghiệp vụ.
- **Nguồn và ngày truy cập (16/12/2026):** trang chủ công khai, và màn "Luyện tập phỏng vấn" (`/interview-sets`) xem khi đã đăng nhập bằng một tài khoản có sẵn trong trình duyệt. Chỉ đọc màn hình; không bắt đầu buổi luyện, không thay đổi dữ liệu.
- **Quan sát thêm ở màn Luyện tập phỏng vấn:** tiêu đề kèm số bộ câu hỏi; một khối giới thiệu "Giả lập phỏng vấn thực tế" có nút chính nổi bật và liên kết hướng dẫn; thanh tìm kiếm và bộ lọc (yêu thích, độ khó, vị trí, cấp độ) nằm trên danh sách; mỗi thẻ vị trí nêu số câu hỏi, số phút, độ khó, mô tả công việc rút gọn và một nút "Bắt đầu luyện tập"; cột phải có "Lịch sử gần đây" (tên bộ, thời gian, điểm, trạng thái) và gợi ý liên quan.
- **Chưa xác nhận:** ghi âm bằng giọng hay video, transcript, điểm tổng của cả buổi, màn kết quả thật, bảng giá, nội dung chính sách bảo mật. Bảng điểm ở trang chủ trông là ảnh minh hoạ. Các mục này chưa được kiểm vì chưa chạy thử một buổi luyện; việc đó sẽ tạo dữ liệu trên tài khoản đang dùng nên cần người phụ trách đồng ý trước.

#### 3.2.6 Khoảng trống và bài học thiết kế

Từ ma trận so sánh, rút ra khoảng trống để định vị sản phẩm. Các khoảng trống đã chốt:

| Mã | Khoảng trống | Hướng đáp ứng |
|---|---|---|
| `GAP-01` | Chưa có bằng chứng công khai mạnh về tiếng Việt | Ưu tiên nhận dạng giọng nói, phản hồi và từ điển từ đệm tiếng Việt |
| `GAP-02` | Một số sản phẩm có phản hồi nhưng rubric không minh bạch | Hiển thị tiêu chí, trọng số và giải thích kết quả |
| `GAP-03` | Quản trị ngân hàng câu hỏi không phải tính năng công khai | Quản trị thêm, sửa, ẩn câu hỏi, phân loại, nhật ký thao tác |
| `GAP-04` | Video và biểu cảm làm tăng dữ liệu nhạy cảm | Chỉ dùng âm thanh; không suy diễn cảm xúc |
| `GAP-05` | Roleplay thời gian thực tăng độ trễ và chi phí | Xử lý bất đồng bộ sau khi nộp |
| `GAP-06` | Người dùng cần thấy tiến bộ, không chỉ kết quả một lần | Lưu lịch sử, transcript, điểm và chỉ số |
| `GAP-07` | Lỗi dịch vụ AI có thể làm mất phiên hoặc tạo dữ liệu trùng | Trạng thái xử lý, thử lại có giới hạn, không tạo kết quả trùng |

Bài học thiết kế rút ra (áp dụng trực tiếp vào màn hình):

1. Giữ luồng chính ngắn: chọn câu hỏi, ghi âm, xem lại, nộp, nhận kết quả.
2. Phản hồi phải giải thích được: transcript, rubric, chỉ số, gợi ý cụ thể.
3. Ưu tiên luyện từng câu trước; hội thoại nhiều lượt để sau.
4. Cho nghe lại và ghi lại trước khi nộp để giảm lỗi đầu vào.
5. Hiển thị trạng thái xử lý, lỗi hiểu được và hành động tiếp theo.
6. Thiết kế dữ liệu và quyền truy cập trước khi lưu âm thanh và transcript.

#### 3.2.7 Cách đọc một màn hình tham chiếu

Với mỗi màn tham chiếu, ghi lại theo mẫu sau (mẫu đầy đủ ở phụ lục B4):

| Mục | Câu hỏi |
|---|---|
| Mục tiêu của màn | Người dùng làm được gì ở đây? |
| Hành động chính | Nút hoặc thao tác nổi bật nhất là gì? Có đúng một hành động chính không? |
| Thứ tự thông tin | Thông tin nào ở trên, nhóm nào đi cùng nhau? |
| Trạng thái | Rỗng, tải, lỗi, thành công được xử lý ra sao? Lỗi có lối ra không? |
| Từ ngữ | Giọng điệu, cách gọi tên chức năng |
| Điểm yếu | Chỗ nào khó dùng, gây hiểu nhầm? |

Sau đó ánh xạ sang màn của mình: **điều học** (nguyên tắc, mẫu tương tác), **điều không theo** và **lý do** (khác phạm vi, khác ngôn ngữ, rủi ro riêng tư, chi phí).

#### 3.2.8 Áp dụng cho khu quản trị

Khảo sát hiện có tập trung vào hệ thống luyện phỏng vấn dành cho người dùng cuối. Với khu quản trị, bằng chứng công khai rất hạn chế: ở ba trong bốn hệ thống, tính năng quản trị chỉ được đánh dấu "một phần" (△), chủ yếu ở bản dành cho tổ chức (`GAP-03`). Vì vậy:

1. **Bộ tham chiếu cho khu quản trị phải được ghi lại** trước khi thiết kế một loạt màn quản trị mới. Chọn 3 đến 5 mẫu giao diện quản trị phổ biến cho từng *loại màn*, không cần cùng ngành với dự án:

| Loại màn quản trị | Nên tham chiếu điều gì |
|---|---|
| Bảng dữ liệu | Bộ lọc, sắp xếp, phân trang, chọn nhiều dòng, thao tác hàng loạt, mật độ thông tin |
| Quản lý nội dung (ngân hàng câu hỏi) | Biểu mẫu thêm, sửa; kiểm trùng; trạng thái hiển thị hoặc ẩn |
| Bảng điều khiển số liệu | Thẻ số, biểu đồ theo thời gian, bộ chọn khoảng thời gian, xuất báo cáo |
| Thao tác phá huỷ | Hộp xác nhận nêu đối tượng và hậu quả, cách hoàn tác |
| Nhật ký kiểm toán | Cột thời gian, người thao tác, hành động, đối tượng, chi tiết; bộ lọc; chỉ xem |
| Quản lý người dùng và phân quyền | Khoá, mở khoá, đổi vai trò, chặn thao tác tự hại |
| Cấu hình hệ thống | Trang chỉ xem, trang chỉnh sửa có xác nhận, ghi nhật ký |

2. Dùng **bộ tiêu chí riêng** cho khu quản trị: mật độ và khả năng quét thông tin; lọc và tìm kiếm; thao tác hàng loạt; xác nhận và hoàn tác; ghi nhật ký; phân quyền; xuất dữ liệu; trạng thái rỗng, tải, lỗi; đáp ứng màn nhỏ.
3. Quy tắc bằng chứng (mục 3.2.4) và quy tắc sử dụng tham chiếu (mục 3.2.9) giữ nguyên.
4. Ghi bộ tham chiếu vào bảng ở phụ lục B4, đánh dấu khu `admin`. Câu hỏi "hệ thống tham khảo nào đã dùng khi thiết kế khu quản trị" còn để mở trong tài liệu thiết kế cho đến khi bộ tham chiếu này được ghi lại.

#### 3.2.9 Quy tắc sử dụng tham chiếu

- Học **nguyên tắc, luồng, mẫu tương tác**; không sao chép bố cục từng điểm ảnh, hình ảnh, biểu tượng, thương hiệu hoặc nội dung có bản quyền của hệ thống khác.
- Ảnh chụp màn hình hệ thống khác chỉ lưu để tham chiếu nội bộ, kèm liên kết nguồn và ngày truy cập; không đưa vào sản phẩm hoặc tài liệu công bố.
- Không bắt chước điều bị đánh giá là rủi ro: suy diễn cảm xúc từ giọng nói hoặc khuôn mặt, tuyên bố độ tự tin không có định nghĩa, hứa hẹn kết quả tuyển dụng.
- Mọi quyết định "theo" hoặc "không theo" một tham chiếu phải có lý do ghi lại (mục 3.3).

### 3.3 Bảng đầu vào thiết kế

Bảng này nối **đặc tả** với **tham chiếu** cho từng màn, và là thứ người thiết kế mở ra đầu tiên. Mẫu đầy đủ ở phụ lục B5. Ví dụ các dòng của dự án:

| Màn (khu) | Use case và yêu cầu | Quy tắc cần thể hiện | Trạng thái cần có | Tham chiếu và điều học |
|---|---|---|---|---|
| Ngân hàng câu hỏi (ứng viên) | UC3; chọn và lọc câu hỏi theo ngành, vị trí, độ khó | Chỉ câu hỏi đang hiển thị; giá trị lọc theo danh mục | Danh sách; không có kết quả | `SYS-03` thư viện câu hỏi theo vị trí; `SYS-04` bộ câu hỏi theo nhóm; `SYS-05` bộ câu hỏi theo vị trí và ngân hàng câu hỏi |
| Phòng luyện tập (ứng viên) | UC4; ghi âm 10 giây đến 3 phút | Giới hạn thời lượng, mốc nhắc, nghe lại và ghi lại trước khi nộp | Chưa có quyền micro, sẵn sàng, đang ghi, còn 30 giây, nghe lại | Bài học "cho nghe lại và ghi lại trước khi nộp"; luồng chọn, ghi, xem lại, nộp |
| Kết quả (ứng viên) | UC5; điểm tổng, điểm từng tiêu chí, tốc độ nói, từ đệm, gợi ý | Mỗi tiêu chí kèm lý do và trích dẫn; công thức tính; tuyên bố hỗ trợ luyện tập | Đang chấm; lỗi chấm; sửa transcript | `SYS-03` báo cáo STAR; `SYS-02` chỉ số trình bày; `SYS-01` transcript; `SYS-05` thẻ vị trí (số câu, số phút, độ khó) và thanh điểm từng tiêu chí; chỉ tham khảo ý tưởng |
| Lịch sử (ứng viên) | UC7; xem phiên của chính mình | Không xem được phiên của người khác | Có dữ liệu; rỗng | `SYS-02`, `SYS-03`, `SYS-04` theo dõi tiến bộ |
| Quản lý câu hỏi (admin) | UC8; thêm, sửa, ẩn, xoá | Câu đã có lượt luyện chỉ được ẩn; mọi thao tác ghi nhật ký | Thêm; sửa; trùng; xác nhận ẩn, xoá; rỗng | Bộ tham chiếu quản trị (mục 3.2.8) |
| Tổng quan hoạt động (admin) | UC9; số liệu sử dụng và chi phí AI | Không lộ dữ liệu nhạy cảm | Tải; không có dữ liệu; lỗi tải | Bộ tham chiếu quản trị (mục 3.2.8) |

Cách dùng:

1. Một dòng cho mỗi màn gốc; màn trạng thái ghi trong cột "Trạng thái cần có".
2. Cột tham chiếu nêu mã hệ thống và *điều học*; điều không theo ghi ở bảng tham chiếu.
3. Khi đặc tả đổi, cập nhật bảng này trước, rồi mới sửa Figma.

### 3.4 Trạng thái, nguyên tắc và giọng điệu

1. **Liệt kê trạng thái cho mỗi màn** theo sáu loại: mặc định, đang tải, rỗng, không có kết quả lọc, lỗi tải, lỗi nhập; thêm thành công và xác nhận khi màn có thao tác ghi.
2. **Chốt nguyên tắc thiết kế** (đang áp dụng trong dự án):
   1. Một việc chính mỗi màn: nút chàm đặc là hành động chính.
   2. Minh bạch cách chấm: điểm đi kèm trọng số, lý do, trích dẫn, công thức tổng.
   3. Báo trước giới hạn: thời lượng ghi âm 10 giây đến 3 phút, mốc nhắc 02:30.
   4. Lỗi luôn có lối ra: tiêu đề, giải thích, mã lỗi, nút kế tiếp.
   5. Xác nhận trước thao tác ảnh hưởng người khác: ẩn, xoá, khoá tài khoản, đăng xuất.
   6. Công bố giới hạn của AI.
   7. Tôn trọng riêng tư: quản trị viên chỉ xem số liệu luyện tập, không xem mật khẩu, token, bản ghi âm.
3. **Chốt giọng điệu**: tiếng Việt, xưng "bạn", khích lệ và cụ thể; lỗi nói rõ chuyện gì xảy ra và làm gì tiếp; hộp xác nhận nêu đối tượng, hậu quả, cách hoàn tác.
4. **Chốt thuật ngữ nhãn**: loại câu hỏi (Hành vi, Tình huống, Kỹ thuật, Giới thiệu); độ khó (Dễ, Trung bình, Khó); tiêu chí (Độ liên quan, Cấu trúc, Độ cụ thể, Đúng chuyên môn, Trình bày).

### 3.5 Sản phẩm đầu ra

- Bảng đầu vào thiết kế (mục 3.3).
- Bảng tham chiếu hệ thống tương tự, gồm bộ tham chiếu khu quản trị (mục 3.2).
- Bảng trạng thái cho từng màn và bảng thuật ngữ nhãn (mục 3.4).
- Các mâu thuẫn giữa đặc tả đã ghi vào bảng điểm chưa khớp (mục 9.4).

---

## 4. Giai đoạn B: kiến trúc thông tin và luồng

### 4.1 Việc cần làm

1. Vẽ **sitemap** theo ba khu: Khách, Ứng viên, Quản trị. Mỗi nút ghi tên màn và route dự kiến.
2. Vẽ **luồng chính** bằng sơ đồ chữ: luyện tập, xác thực, quản trị. Mỗi nhánh lỗi phải có lối ra.
3. Định nghĩa **điều hướng** cho từng khu: thanh chính, menu tài khoản, footer.
4. Với khu quản trị, quy ước riêng: huy hiệu **QUẢN TRỊ** ở header, footer riêng ("Chỉ tài khoản Quản trị viên được truy cập"), để người dùng không nhầm ngữ cảnh.

### 4.2 Ví dụ luồng luyện tập (rút gọn)

```
Chọn câu hỏi ──► [0 Chưa có quyền micro] ──► [1 Sẵn sàng] ──► [2 Đang ghi âm]
   ──► [2b Còn 30 giây] ──► [3 Nghe lại và nộp] ──► [4 Đang chấm]
        ├─ thành công ──► Kết quả ──► Luyện lại │ Chọn câu khác │ Sửa transcript
        ├─ [5 Chấm thất bại] ──► Ghi âm lại │ Chấm lại
        ├─ [6 Không nhận diện giọng nói] ──► Ghi âm lại
        ├─ [7 Quá ngắn] ──► Ghi âm lại
        └─ [8 Bị gián đoạn] ──► Ghi âm lại │ Chấm lại
```

### 4.3 Sản phẩm đầu ra

Sitemap, bộ luồng, bảng điều hướng. Các sản phẩm này nằm ở mục 2 và 3 của `docs/design/Thiet_Ke_UI_UX.md`.

---

## 5. Giai đoạn C: hệ thống thiết kế trong Figma

Hệ thống thiết kế phải xong trước khi vẽ màn hình. Nếu vẽ trước, màu và chữ sẽ bị gõ cứng và mất công sửa về sau.

### 5.1 Tổ chức file

| Trang | Nội dung |
|---|---|
| `ứng viên` | Màn hình khách và ứng viên |
| `component` | Thư viện component dùng chung |
| `admin` | Màn hình quản trị: màn gốc và màn bổ sung ⊕ |

Khung desktop rộng **1280**. Nội dung rộng 1184, lề 48. Header cao khoảng 64, footer 60. Chưa có khung di động hoặc tablet (xem mục 12.3).

### 5.2 Variables màu

Tạo một bộ biến tên `InterviewAI / Màu`. Đặt tên theo nhóm và vai trò, không theo màu.

| Nhóm | Biến | Giá trị | Token trong mã |
|---|---|---|---|
| brand | `primary` | `#3525CD` | `--primary` |
| brand | `primary-alt` | `#4F46E5` | `--primary-auth` |
| brand | `primary-soft` | `#EEF2FF` | `--primary-soft` |
| surface | `tint`, `page`, `card`, `neutral` | `#EFF4FF`, `#F8F9FF`, `#FFFFFF`, `#F1F5F9` | `--surface-tint`, `--page-bg`, `--surface`, `--surface-gray` |
| text | `strong` | `#0B1C30` | `--text-strong` |
| text | `body` | `#464555` | `--text-body` (mã đang là `#334155`, lệch) |
| text | `muted` | `#777587` | `--text-muted` (mã đang là `#64748b`, lệch) |
| border | `default`, `strong` | `#E2E7F0`, `#C7C4D8` | `--border` (lệch nhẹ); `strong` chưa có trong mã |
| status | `success`, `warning`, `danger` và bản `-soft` | `#047857`, `#B45309`, `#BE123C` | `--green`, `--amber`, `--rose` (lệch), `--red` |

Quy tắc ngữ nghĩa màu (giữ nguyên ở mọi màn):

- Chàm: hành động chính và mục đang chọn.
- Xanh lá: tốt, đang hoạt động.
- Hổ phách: cần cải thiện, đã ẩn, cảnh báo.
- Đỏ: lỗi, khoá, xoá.
- Màu **không bao giờ** là tín hiệu duy nhất: luôn kèm chữ hoặc biểu tượng.

### 5.3 Text styles

| Nhóm | Cỡ / dòng | Dùng cho |
|---|---|---|
| Heading S | 16 | Tiêu đề thẻ |
| Body M | 14 / 20 | Nội dung chính |
| Body S | 13 / 19 | Nội dung phụ |
| Caption | 12 / 18 | Chú thích |
| Overline | 11 | Nhãn đầu bảng, nhãn số liệu |

Tiêu đề trang (khoảng 30 px, Plus Jakarta Sans đậm) phải có text style riêng (Heading M, Heading L); hiện còn thiếu và được ghi ở mục 9.4. Nội dung dùng Inter, tiêu đề dùng Plus Jakarta Sans, trùng với mã.

### 5.4 Component và biến thể

Đặt tên theo mẫu `Nhóm / Tên`. Biến thể dùng thuộc tính có tên rõ nghĩa, không đánh số.

| Component | Thuộc tính | Dùng ở |
|---|---|---|
| `Ứng viên / Header`, `Admin / Header` | Mục đang chọn | Mọi màn trong khu tương ứng |
| `App / Footer` | Chữ trái, chữ phải | Cả hai khu |
| `Ứng viên / Menu tài khoản`, `Admin / Menu tài khoản` | State: Đóng, Mở | Avatar |
| `Question Bank / Card` | Level: Dễ, Trung bình, Khó | Ngân hàng câu hỏi |
| `Rubric / Criterion Row` | Score 1 đến 5; STAR bật hoặc tắt | Kết quả, Landing |
| `Điều khiển / Dropdown`, `Chip`, `Phân trang`, `Segmented` | Trạng thái, mục đang chọn | Bộ lọc, danh sách |
| `Overlay - Xác nhận đăng xuất` | Khung 440×250 | Đăng xuất |

Quy tắc:

1. Mỗi thành phần xuất hiện từ hai lần trở lên phải là component.
2. Không có hai component cùng tên ở hai trang (đang còn một số trùng, xem mục 9.4, F2).
3. Mọi frame trong thư viện phải dùng ở ít nhất một màn. Frame mồ côi phải xoá hoặc bổ sung yêu cầu (đang có `Bộ lọc trạng thái`, `Menu hành động`, xem F1).

### 5.5 Hình khối

- Thẻ và hộp thoại bo 12 đến 16; ô nhập và nút bo 8 đến 10; nhãn trạng thái bo tròn.
- Bố cục hai cột (chính và phụ) ở Phòng luyện tập, Kết quả, Hồ sơ, Thanh toán; lưới thẻ 3 cột ở Ngân hàng câu hỏi; hàng 5 ô số liệu ở Tổng quan ứng viên, hàng 4 ô ở Tổng quan admin.

### 5.6 Ánh xạ Figma sang mã

Bảng ánh xạ là hợp đồng giữa thiết kế và code. Cập nhật mỗi khi đổi biến.

| Việc | Cách làm |
|---|---|
| Biến Figma mới | Thêm token cùng tên nghĩa vào `frontend/src/index.css` (khối `:root`) |
| Giá trị khác nhau giữa Figma và mã | Không tự chọn bên nào: ghi vào bảng điểm chưa khớp (M1), người thiết kế quyết |
| Text style | Tạo class tiêu đề tương ứng (`page-title`, `section-title`) hoặc token cỡ chữ |
| Component | Ghi cặp `Tên Figma` và `Tên file React` vào bảng ánh xạ component ở mục 10.4 |

### 5.7 Sản phẩm đầu ra

Bộ Variables, Text styles, thư viện component đã đặt tên; mục 4 của `Thiet_Ke_UI_UX.md` cập nhật theo.

---

## 6. Giai đoạn D: vẽ màn hình gốc

### 6.1 Quy tắc frame

1. **Tên frame**: `Khu - Màn - Trạng thái`, ví dụ `Admin - Quản lý câu hỏi - Xác nhận ẩn`. Không để tên cũ của sản phẩm trong frame (đang còn "TalentSTAR AI" ở một số màn, xem F3).
2. **Kích thước**: rộng 1280, cao theo nội dung. Mỗi màn admin gồm bốn lớp: `Header`, `Main Content`, `Footer`, `Menu tài khoản`.
3. **Auto layout** cho mọi nhóm có chiều rộng co giãn. Không đặt vị trí tuyệt đối trừ lớp phủ.
4. **Dùng component thật** cho header, footer, thẻ, hàng, điều khiển.
5. **Chữ thật**, không dùng chữ giả. Dữ liệu mẫu nhất quán: cùng một năm (2026), cùng một bộ người dùng và số liệu giữa các màn (đang còn chỗ ghi 2025, xem F4).
6. **Mỗi màn có đủ trạng thái** theo bảng ở mục 3.4.
7. **Prototype**: nối các nút chính theo luồng ở mục 4. Liên kết prototype chưa được kiểm tra hết; mục 3 của `Thiet_Ke_UI_UX.md` suy ra từ nút bấm và tên màn.

### 6.2 Nội dung phải khớp hệ thống

Đây là nguồn lỗi lặp lại nhiều nhất, nên kiểm ngay khi vẽ:

| Nội dung | Phải khớp với |
|---|---|
| Mã lỗi chấm | Mã thật của backend: `LLM_ERROR`, `INVALID_RESULT`, `PROCESSING_TIMEOUT`, `INTERNAL_ERROR`, `STT_ERROR`, `ANSWER_TOO_SHORT`, `SERVER_RESTART` (frame cũ ghi `LLM_TIMEOUT`, không tồn tại) |
| Giới hạn lượt | Quy tắc thật của backend (hiện giới hạn theo ngày, có thể chỉnh trên trang Vận hành) |
| Trọng số rubric | `rubric-v1.0` trong `docs/business/Rubric_Cham_Diem.md` và `RubricConfig` |
| Ngưỡng tốc độ nói, từ đệm | Hằng số của bộ chấm (hiện 140 đến 230 từ/phút được 5 điểm) |
| Danh mục ngành, vị trí | `taxonomy-v1.0` |
| Cam kết bảo mật | Chỉ ghi chứng nhận có thật |

### 6.3 Sản phẩm đầu ra

Các màn gốc trên trang `ứng viên` và `admin` (hiện có 16 màn gốc ở trang `admin`).

---

## 7. Giai đoạn E: dùng plugin Claude sinh màn bổ sung

Mục tiêu: sinh nhanh các màn *trạng thái* (lỗi, rỗng, đang tải, xác nhận, thành công) mà thiết kế tay thường bỏ sót, để lập trình viên không phải tự đoán khi viết code.

### 7.1 Khi nào dùng

- Màn gốc đã xong và đã có component.
- Cần phủ trạng thái cho nhiều màn cùng một kiểu (ví dụ mọi màn admin cần Đang tải, Không có dữ liệu, Lỗi tải).
- Không dùng để thiết kế màn mới từ đầu: phần này người thiết kế làm ở giai đoạn D.

### 7.2 Đầu vào bắt buộc

Một mô tả (prompt) có đủ các mục sau. Mẫu ở phụ lục B1.

1. Trang đích và danh sách màn gốc làm mẫu (tên frame).
2. Danh sách trạng thái cần sinh cho mỗi màn.
3. Hệ thống thiết kế: tên bộ Variables, Text styles, danh sách component được phép dùng.
4. Nội dung chữ tiếng Việt cần dùng (hoặc quy tắc giọng điệu ở mục 3.4).
5. Quy ước tên frame và kích thước (mục 6.1).
6. Dấu hiệu nhận biết màn do plugin sinh: thêm **⊕** vào tên.

### 7.3 Ràng buộc đầu ra (bắt buộc kiểm sau khi sinh)

| Yêu cầu | Lý do |
|---|---|
| Màu và chữ gắn **Variables** và **Text styles**, không dùng mã màu cứng | Đổi biến thì mọi màn đổi theo; đồng bộ được với token trong mã |
| Dùng component có sẵn cho header, footer, hộp thoại, điều khiển | Tránh sinh ra bản sao lệch |
| Biểu tượng lấy từ bộ biểu tượng của dự án | Biểu tượng vẽ lại thường lệch nét |
| Auto layout, đặt tên lớp rõ nghĩa | Lập trình viên đọc được cấu trúc |
| Nội dung chữ không tự bịa số liệu nghiệp vụ | Số liệu sai làm lập trình viên hiểu sai |

### 7.4 Kiểm tra sau khi sinh (checklist)

- [ ] Mở từng màn ⊕ ở cỡ 100%, đọc hết chữ (không chỉ xem bản thu nhỏ).
- [ ] Không có màu cứng: chọn từng lớp, xem Fill có gắn biến.
- [ ] Không có text style bị thiếu (đặc biệt tiêu đề lớn).
- [ ] Tên frame đúng quy ước và có ⊕.
- [ ] Nội dung khớp mục 6.2.
- [ ] Trạng thái "Lỗi tải" luôn có nút hành động; "Rỗng" luôn có gợi ý và nút.
- [ ] Hộp xác nhận nêu đối tượng, hậu quả, cách hoàn tác.

### 7.5 Điều đã gặp ở dự án

Lô 24 màn bổ sung của trang `admin` đã được xem trên Figma và đạt về bố cục, nhưng phần mới dùng **mã màu cứng, biểu tượng đơn giản, chưa gắn Variables và Text styles** (điểm F7 ở mục 9.4). Vì vậy bước 7.3 và 7.4 là bắt buộc, không phải khuyến nghị. Chữ của nhiều màn ⊕ mới chỉ được kiểm ở cỡ thu nhỏ.

### 7.6 Lưu trữ mô tả

Prompt đã dùng phải được lưu cùng tài liệu thiết kế (đề xuất thư mục `docs/design/figma-prompts/`, mỗi lô một file kèm danh sách màn đã sinh). Lý do: ở dự án hiện tại không còn tìm thấy file mô tả đã dùng để sinh lô 24 màn, nên không thể sinh lại đúng như cũ khi thiết kế đổi.

### 7.7 Cách khác: Claude ghi trực tiếp vào Figma

Với thay đổi nhỏ và cụ thể (thêm một frame, sửa chữ hàng loạt), có thể để Claude ghi trực tiếp vào Figma qua plugin Figma (công cụ `use_figma`). Thứ tự bắt buộc:

1. Xác định file đích và mở phiên làm việc (`create_session`) trước mọi công cụ khác.
2. Tìm component và biến sẵn có (`search_design_system`, `get_libraries`) để dùng lại.
3. Làm theo hướng dẫn kỹ năng `figma-use` trước khi gọi `use_figma`.
4. Chạy xong mở kết quả (`get_screenshot`) và kiểm theo checklist 7.4.

---

## 8. Giai đoạn F: rà soát thiết kế

Rà soát xảy ra *trước khi* lập trình viên viết code, để lỗi thiết kế không biến thành lỗi code.

### 8.1 Checklist rà soát

**Đầy đủ**

- [ ] Mỗi use case có đủ màn.
- [ ] Mỗi màn đã đối chiếu với use case, yêu cầu và quy tắc trong đặc tả (bảng đầu vào, mục 3.3).
- [ ] Mỗi màn có màn tham chiếu hoặc có lý do ghi lại vì sao không có (mục 3.2).
- [ ] Mỗi màn có đủ trạng thái ở mục 3.4.
- [ ] Mọi nút chính có đích đến (prototype hoặc ghi chú).

**Nhất quán**

- [ ] Tên sản phẩm đúng (InterviewAI), không còn tên cũ.
- [ ] Năm và số liệu mẫu nhất quán giữa các màn.
- [ ] Cùng một thao tác, cùng một nhãn ở mọi màn (ví dụ "Ẩn" và "Hiện lại").
- [ ] Quy tắc mật khẩu thống nhất giữa Đặt lại và Cài đặt.

**Khớp hệ thống** (xem mục 6.2)

- [ ] Mã lỗi, giới hạn lượt, trọng số, ngưỡng đều có nguồn trong backend hoặc tài liệu nghiệp vụ.
- [ ] Mọi dữ liệu hiển thị đều có API hoặc nằm trong danh sách "cần bổ sung API".

**Dùng được**

- [ ] Tương phản chữ phụ đủ (so giá trị Figma với mã, mục 5.2).
- [ ] Vùng bấm đủ lớn.
- [ ] Lỗi gắn đúng ô; có nhãn chữ cho mọi ô nhập.

**Đã kiểm chứng**

- [ ] Điền bảng "Mức độ kiểm chứng" (mục 9.2).

### 8.2 Kết quả rà soát: bảng điểm chưa khớp

Mỗi phát hiện ghi một dòng: mã, nội dung, đề xuất, người quyết. Phát hiện chia hai nhóm: lỗi nội bộ Figma (mã F) và lệch giữa Figma với mã hoặc tài liệu (mã M). Bảng thật ở mục 11 của `Thiet_Ke_UI_UX.md`. Ví dụ các loại phát hiện đã có:

| Loại | Ví dụ |
|---|---|
| Frame mồ côi | `Bộ lọc trạng thái`, `Menu hành động` không thuộc màn nào |
| Tên cũ | Frame còn "TalentSTAR AI" |
| Dữ liệu mẫu lệch | Năm 2025 và 2026 lẫn nhau |
| Chưa gắn biến | Màn ⊕ dùng mã màu cứng |
| Lệch với backend | Mã lỗi `LLM_TIMEOUT`; gói miễn phí "3 lượt mỗi tháng" khác quy tắc thật |
| Tuyên bố không có căn cứ | "Bảo mật ISO/IEC 27001" |

Mỗi dòng sau khi xử lý được đánh dấu xong; không xoá dòng để giữ lịch sử quyết định.

### 8.3 Quyết định khi có lệch

Đặt câu hỏi theo thứ tự:

1. Bên nào là nguồn chuẩn về điểm này? (hình thức: Figma; quy tắc nghiệp vụ: tài liệu nghiệp vụ và backend)
2. Sửa thiết kế rẻ hơn hay sửa hệ thống rẻ hơn?
3. Có phải thiết kế mở rộng ngoài phạm vi? (nếu có: ghi vào phạm vi, không làm âm thầm)

Hai lựa chọn khi màn hình đòi dữ liệu hoặc chức năng mà backend chưa có:

- **Làm theo Figma**: thêm API (hoặc cột dữ liệu) rồi mới làm giao diện. Quy trình ở mục 13 đến 16.
- **Sửa Figma theo hệ thống hiện có**, rồi cập nhật tài liệu.

---

## 9. Giai đoạn G: xuất ảnh và cập nhật tài liệu

### 9.1 Xuất ảnh

- Xuất PNG từng màn vào `pics/ứng viên` và `pics/admin`, tên file bằng tên frame.
- Ảnh dùng để người lập trình đối chiếu và để người duyệt xem mà không cần mở Figma.
- Xuất lại khi màn thay đổi; không để ảnh cũ trái với Figma.

### 9.2 Bảng "Mức độ kiểm chứng"

Đầu tài liệu thiết kế phải có bảng ghi *cách lấy* thông tin và *độ chắc chắn*. Ví dụ:

| Phần | Cách lấy | Độ chắc chắn |
|---|---|---|
| Chữ trên màn trang `ứng viên` | Đọc cấu trúc lớp qua công cụ Figma | Cao với chữ trực tiếp; chữ trong component lồng nhau chỉ xem bằng mắt |
| Màu, kiểu chữ | Bảng Variables và Text styles | Cao |
| Màn ⊕ | Plugin sinh, đã xem trên Figma | Cao về bố cục; chữ chưa xem hết |
| Luồng prototype | Chưa kiểm | Suy từ nút bấm |
| Đáp ứng di động | Figma chỉ có khung 1280 | Lấy từ mã |

Bảng này giữ cho người đọc biết phần nào tin được và phần nào còn phải kiểm.

### 9.3 Cập nhật `Thiet_Ke_UI_UX.md`

1. Đổi số phiên bản ở đầu tài liệu.
2. Cập nhật bản chữ cho từng màn đã đổi (mục 6 và 7).
3. Giữ bản cũ ở file `.bak` khi viết lại lớn.
4. Mục 9 (hiện trạng triển khai so với Figma) và mục 11 (điểm chưa khớp) cập nhật cùng lúc với mã, không để lệch.

### 9.4 Bảng điểm chưa khớp

Giữ ở mục 11 của `Thiet_Ke_UI_UX.md`, chia mục 11.1 (trong Figma, mã F) và 11.2 (Figma với mã, mã M). Mỗi dòng: mã, Figma, mã hoặc tài liệu, cần chốt gì. Khi một dòng xử lý xong, ghi "Xong" kèm cách xử lý; không xoá.

---

## 10. Giai đoạn H: Claude sinh code từ Figma

Nguyên tắc nền: **đầu ra của công cụ là bản tham chiếu, không phải mã cuối.** Claude đọc thiết kế rồi viết lại bằng token, component và quy ước của dự án, không chép nguyên mã sinh sẵn.

### 10.1 Chuẩn bị

1. Lấy liên kết Figma của màn cần làm. Tách `fileKey` và `nodeId` từ liên kết:
   - `figma.com/design/<fileKey>/<tên>?node-id=<a-b>`: `nodeId` là `a:b` (đổi dấu `-` thành `:`).
   - Liên kết nhánh `.../branch/<branchKey>/...`: dùng `branchKey` làm `fileKey`.
2. Mở phiên làm việc với file (`create_session`) trước mọi công cụ khác.
3. Nạp kỹ năng `figma-design-to-code` trước khi gọi `get_design_context`.
4. Đọc `docs/design/Thiet_Ke_UI_UX.md` mục tương ứng và `docs/knowledge/frontend.md` để biết quy ước mã.

### 10.2 Đọc thiết kế

Thứ tự đọc, từ tổng quát đến chi tiết:

| Bước | Công cụ | Mục đích |
|---|---|---|
| 1 | `get_metadata` | Cây lớp, kích thước, tên: biết màn gồm những khối nào |
| 2 | `get_screenshot` | Ảnh chuẩn để đối chiếu mắt ở bước kiểm |
| 3 | `get_design_context` | Mã tham chiếu, ghi chú, gợi ý ánh xạ component |
| 4 | `get_variable_defs` | Giá trị biến màu, chữ, khoảng cách đang dùng |
| 5 | `search_design_system`, `get_libraries` | Component và biến có sẵn để dùng lại |
| 6 | `get_code_connect_map`, `get_code_connect_suggestions` | Component Figma đã gắn với file React nào |

Mỗi lần chỉ đọc một màn hoặc một khối nhỏ. Màn lớn đọc từng khối để kết quả không bị cắt hoặc loãng.

### 10.3 Quy tắc chuyển thiết kế thành mã

**Dùng lại, không tạo mới**

| Cần | Dùng |
|---|---|
| Màu, khoảng cách, bo góc | Token trong `frontend/src/index.css` |
| Kiểu tiêu đề | Class `page-title`, `section-title` |
| Nút, thẻ, nhãn, ô nhập, thông báo | Class dùng chung `btn`, `card`, `pill`, `field`, `alert` |
| Hộp thoại form | `components/Modal` |
| Hộp xác nhận | `components/ConfirmDialog` |
| Thông báo thành công | `components/Toast` |
| Phân trang, breadcrumb | `components/Pagination`, `components/Breadcrumb` |
| Biểu tượng | `components/Icon` (SVG nhúng); không xuất ảnh biểu tượng từ Figma |

**Cách viết**

1. Mỗi màn một file `pages/<Tên>.jsx` kèm `<Tên>.module.css` (CSS Modules). Không thêm thư viện giao diện mới.
2. Bố cục dùng flex hoặc grid; **không** chép vị trí tuyệt đối từ Figma.
3. Mã sinh sẵn có thể dùng giá trị cứng (màu, cỡ chữ): thay bằng token trước khi lưu. Nếu không có token tương ứng, thêm token mới thay vì viết giá trị cứng.
4. Không dùng ảnh chụp màn Figma làm giao diện.
5. Tiếng Việt, nhãn đúng bảng thuật ngữ.

**Lỗi API hiển thị cho người dùng**

- Mọi văn bản lỗi đi qua `apiErrorMessage(err, fallback)` và bảng map trong `constants/scoring.js`. Không in `err.message` thô hay mã lỗi thô.
- Backend thêm mã lỗi mới thì thêm câu tiếng Việt vào `scoring.js` (chỉ thêm khoá, không đổi khoá cũ).
- 403 và 429 khi ghi không được làm mất dữ liệu người dùng đã nhập và không điều hướng. Chỉ 401 mới đăng xuất.
- Phân quyền ở giao diện (`isAdmin`, `RequireAdmin`) chỉ là tiện ích; backend mới chặn thật.

**Đáp ứng (Figma chỉ có 1280)**

| Điểm ngắt | Hành vi |
|---|---|
| Khoảng 1000 đến 1180 px (tuỳ trang) | Lưới nhiều cột xếp lại: hàng ô số liệu 4 cột còn 2 cột, bố cục hai cột thành một cột |
| Dưới 600 px (khu quản trị) và khoảng 720 px (khu ứng viên) | Bảng thành thẻ xếp dọc, nhãn cột lấy từ thuộc tính `data-label`; nút xếp dọc |

Mốc cụ thể nằm trong tệp CSS của từng trang (có trang dùng 1000, 1100 hoặc 1180 px) và chưa được thống nhất thành một bộ chung; khi thêm trang mới, bám theo trang cùng khu. Nếu sau này Figma có khung di động thì Figma thắng.

**Quy tắc CSS bắt buộc** (từ `.claude/rules/frontend-css.md`)

- Không dùng margin âm bên trong phần tử có `overflow` auto, hidden hoặc scroll: trình duyệt coi là tràn và hiện thanh cuộn thừa.
- Thay đổi liên quan cuộn, tràn, bố cục phải kiểm bằng mắt trên trình duyệt thật, không chỉ chạy lint và build.
- Không đặt `display: flex` trực tiếp lên `<td>` (làm lệch đường kẻ hàng); đặt flex vào phần tử con.

**Truy cập**

- Mọi ô nhập có nhãn chữ; lỗi gắn `aria-describedby`; trạng thái động dùng `role="status"` hoặc `role="alert"`.
- Hộp thoại giữ focus, đóng bằng Esc, khoá cuộn nền.
- Cột sắp xếp được có `aria-sort`; nút chỉ có biểu tượng phải có `aria-label`.
- Màu không phải tín hiệu duy nhất.

### 10.4 Ánh xạ component (Code Connect)

Ghi ánh xạ để lần sau Claude tự dùng đúng component thay vì sinh bản mới:

| Component Figma | File React |
|---|---|
| `Admin / Header` và `Admin / Menu tài khoản` | `layouts/AdminLayout.jsx` |
| `Ứng viên / Header` | `layouts/AppLayout.jsx` |
| `Overlay - Xác nhận đăng xuất` | `components/ConfirmDialog.jsx` |
| `Điều khiển / Phân trang` | `components/Pagination.jsx` |
| `Question Bank / Card` | thẻ câu hỏi trong `pages/QuestionsPage.jsx` |
| `Rubric / Criterion Row` | hàng tiêu chí (`CriteriaCard`) trong `pages/ResultsPage.jsx` |

Gắn ánh xạ vào Figma bằng `add_code_connect_map` và `send_code_connect_mappings` khi nhóm đồng ý để dùng lâu dài.

### 10.5 Màn hình đòi dữ liệu chưa có

Khi màn Figma cần dữ liệu mà API chưa trả:

1. Liệt kê chỗ thiếu (bộ lọc, cột, số liệu, chức năng).
2. Đối chiếu bảng điểm chưa khớp (mục 9.4); thêm dòng mới nếu chưa có.
3. Xin quyết định theo mục 8.3.
4. Nếu làm theo Figma: làm backend trước (quy trình ở mục 13 đến 16), cập nhật `openapi.yaml`, rồi mới nối giao diện. Không dựng giao diện với dữ liệu giả rồi để đó.

### 10.6 Mẫu yêu cầu cho Claude

Dùng mẫu ở phụ lục B2. Yêu cầu phải nêu: liên kết Figma, trang và route, trạng thái cần làm, thành phần phải dùng lại, và điều không được làm.

---

## 11. Giai đoạn I: đối chiếu và kiểm tra trực quan

### 11.1 Đối chiếu với Figma

1. Chạy bản dev (`npm run dev`, hoặc `npm run dev:mock` khi chưa có backend).
2. Mở màn ở 1366 px, so với ảnh Figma: bố cục, khoảng cách, chữ, màu, trạng thái.
3. Lần lượt kiểm mọi trạng thái đã thiết kế: rỗng, lỗi, đang tải, xác nhận, thành công.

### 11.2 Kiểm đáp ứng và tràn

1. Kiểm ở 390 px. Nếu không đổi được cỡ cửa sổ, dùng iframe cùng origin rộng 390 px.
2. Đo tràn ngang: `document.documentElement.scrollWidth` phải bằng `clientWidth`. Khác nhau là có phần tử tràn; tìm phần tử có `getBoundingClientRect().right` vượt 390.
3. Với phần tử cuộn riêng (bảng, hộp thoại), đo `clientWidth` và `scrollHeight` so với kích thước container thật.

### 11.3 Kiểm bằng bàn phím và trình đọc

- Tab đi hết các điều khiển theo thứ tự hợp lý; hộp thoại không cho focus trượt ra ngoài.
- Esc đóng hộp thoại và menu.

### 11.4 Kiểm lint và build

```bash
cd frontend
./node_modules/.bin/oxlint
./node_modules/.bin/vite build
```

Cả hai phải sạch trước khi mở PR.

### 11.5 Minh chứng

Chụp ảnh ở 1366 px và 390 px cho mỗi màn làm xong, lưu ở `docs/anh-chup/<mã công việc>/`, tên file nêu màn và cỡ (ví dụ `T20-nguoi-dung-1366.png`). Ảnh là minh chứng cho Definition of Done của công việc.

---

## 12. Giai đoạn J: phản hồi ngược và chống lệch

Thiết kế và mã lệch nhau dần theo thời gian nếu không có vòng phản hồi.

### 12.1 Khi mã khác Figma

| Tình huống | Xử lý |
|---|---|
| Lệch **có chủ đích** (khác Figma vì lý do kỹ thuật hoặc nghiệp vụ) | Ghi vào mục 9 `Thiet_Ke_UI_UX.md` ("Khác Figma có chủ đích") với lý do; đề nghị người thiết kế cập nhật Figma |
| Lệch **do thiếu API** | Ghi vào bảng điểm chưa khớp; xử lý theo mục 10.5 |
| Lệch **do lỗi code** | Sửa code cho khớp Figma |
| Figma sai | Ghi vào mục 11.1, người thiết kế sửa Figma |

### 12.2 Đồng bộ ngược vào Figma

Khi chức năng đã chạy và có giao diện mới chưa có trong Figma (ví dụ màn đã làm thêm), đề xuất đưa vào Figma để Figma vẫn là nguồn chuẩn:

- Ghi lại thành frame mới theo quy ước ở mục 6.1; hoặc
- Dùng công cụ đẩy HTML hoặc mã vào Figma (`html_to_figma`, `send_code_to_figma`), rồi dọn lại theo mục 7.4 (gắn biến, đặt tên, dùng component).

### 12.3 Việc còn mở (đang ghi nhận)

- Chưa có khung di động và tablet trong Figma; mã đang tự suy ra bố cục.
- Chưa kiểm hết liên kết prototype.
- Chưa có mô tả (prompt) lưu lại cho lô màn ⊕ đã sinh.
- Bộ tham chiếu cho khu quản trị chưa được ghi lại (mục 3.2.8); câu hỏi "hệ thống tham khảo nào đã dùng" còn mở.
- Một số giá trị màu khác nhau giữa Figma và mã (M1) chờ quyết định.

---

## 13. Quy trình phát triển frontend và backend

Quy trình dưới đây dùng cho mọi chức năng, của khu ứng viên (mục 15) hoặc khu quản trị (mục 16). Chuẩn kỹ thuật chi tiết ở mục 14.

### 13.1 Nguyên tắc chung

1. **Hợp đồng trước, giao diện sau.** API thay đổi thì `openapi.yaml` thay đổi cùng lúc; giao diện không dựng trên dữ liệu giả rồi để đó.
2. **Backend là nơi chặn thật.** Quyền ở giao diện (`isAdmin`, `RequireAdmin`) chỉ để người dùng đỡ bấm nhầm. Mọi endpoint `/admin/**` có permission riêng trong `SecurityConfig`; đường dẫn chưa có quy tắc bị `denyAll`.
3. **Mọi thao tác thay đổi dữ liệu ghi nhật ký** (`audit_logs`) trong cùng transaction với thao tác, để thao tác lỗi không để lại dòng nhật ký (`AuditService`).
4. **Không lộ dữ liệu nhạy cảm.** Admin chỉ xem số liệu luyện tập, không xem mật khẩu, token, bản ghi âm, nội dung transcript.
5. **Thao tác hàng loạt là nhiều thao tác đơn**: mỗi mục một transaction, một mục lỗi không huỷ các mục khác, kết quả báo từng loại (đã đổi, không đổi, không tìm thấy, bị bỏ qua).
6. **Thao tác phá huỷ có xác nhận** ở giao diện, nêu đối tượng, hậu quả, cách hoàn tác.
7. **Lỗi có lối ra**: mọi lỗi API hiển thị bằng câu tiếng Việt qua `apiErrorMessage`, không lộ mã lỗi thô.
8. **Dữ liệu cũ phải còn đọc được** sau khi đổi cấu trúc: migration điền lại cột mới cho dòng cũ.
9. **Mọi thay đổi đều có test và tài liệu** đi kèm, không để sau.
10. **Đặc tả là đầu vào.** Mọi chức năng truy về được một use case hoặc yêu cầu trong đặc tả (mục 3.1). Chức năng không có căn cứ trong đặc tả phải được người phụ trách chấp thuận trước khi làm.

### 13.2 Quy trình 12 bước cho một chức năng

```
 1 Xác định yêu cầu và phạm vi
 2 Khảo sát mã hiện có
 3 Thiết kế dữ liệu và API
 4 Làm backend theo lớp
 5 Viết test backend
 6 Cập nhật hợp đồng API và dữ liệu mẫu
 7 Làm frontend
 8 Kiểm tra trên trình duyệt thật
 9 Lint, build, chạy test
10 Cập nhật tài liệu tri thức
11 Commit, mở PR, tự review
12 CI xanh, merge, dọn dẹp
```

#### Bước 1: xác định yêu cầu và phạm vi

1. Đọc đặc tả liên quan (use case, yêu cầu, quy tắc: mục 3.1) và bảng đầu vào thiết kế (mục 3.3). Mở thiết kế (Figma, ảnh trong `pics/admin` hoặc `pics/ứng viên`) và giao diện đang chạy, so cạnh nhau.
2. Liệt kê chênh lệch và phân loại:

| Loại | Ví dụ | Hướng xử lý |
|---|---|---|
| Thiếu API hoặc dữ liệu | Bộ lọc ngành, cột Lượt luyện, Nhật ký | Thêm backend rồi mới làm giao diện |
| Khác bố cục hoặc nhãn | "Tìm kiếm" thay vì "Từ khoá" | Sửa giao diện |
| Chủ đích khác thiết kế | Xuất Excel không làm | Ghi vào `Thiet_Ke_UI_UX.md` mục 9 |

3. Những điểm cần người quyết định (phạm vi, tính năng có làm hay không, chọn một trong hai hướng) phải được hỏi và ghi lại **trước khi** viết mã. Ví dụ đã chốt: chỉ xuất CSV (không Excel); cấu hình chấm điểm chỉ xem; mã lỗi hiển thị dùng mã thật của backend.
4. Chia công việc thành các nhóm độc lập, mỗi nhóm một nhánh git (xem bước 11).

#### Bước 2: khảo sát mã hiện có

Đọc trước khi viết, không đoán:

- Backend: controller, service, repository, entity, DTO của vùng liên quan; `SecurityConfig`; migration mới nhất; test tích hợp mẫu (`AbstractSessionApiTest`, `AdminAnalyticsIntegrationTest`).
- Frontend: trang gần giống nhất, file API của nhóm đó, component dùng chung, CSS của trang mẫu.
- Hợp đồng: phần liên quan trong `openapi.yaml`.
- Quy ước: `docs/knowledge/conventions.md`, `.claude/rules/*.md`.

Mục tiêu: tìm *mẫu có sẵn để bắt chước* và *những chỗ sẽ bị ảnh hưởng* (mọi nơi gọi hàm sắp đổi chữ ký, mọi test đang khẳng định hành vi sắp đổi).

#### Bước 3: thiết kế dữ liệu và API

**Dữ liệu**

1. Cần cột hay bảng mới thì viết migration mới (số kế tiếp). Đặt tên ràng buộc rõ: `ck_*` cho CHECK, `fk_*` cho khoá ngoại, `uq_*` cho duy nhất.
2. Cột mới trên bảng đã có dữ liệu: để cho phép NULL hoặc có giá trị mặc định, và **điền lại dữ liệu cũ** nếu giao diện cần (ví dụ `audit_logs.entity_label`).
3. Quyền mới: thêm dòng vào `permissions` và gán cho vai trò ADMIN trong `role_permissions`.
4. Thêm chỉ mục cho truy vấn mới lọc hoặc sắp xếp theo cột chưa có chỉ mục.

**API**

1. Đường dẫn theo tài nguyên: `/admin/<nhóm>`; thao tác đặc biệt là động từ ở cuối (`/bulk`, `/import`, `/retry-failed`).
2. Tham số phân trang có giới hạn trên: `page` tối đa 1.000.000, `size` từ 1 đến 100.
3. Mã lỗi mới ghi vào `openapi.yaml` và (nếu là mã trả cho người dùng cuối) thêm câu tiếng Việt vào `frontend/src/constants/scoring.js`.
4. Với dữ liệu thống kê, quyết định rõ cách tính khoảng ngày (ngày lịch theo múi giờ `app.scoring.day-zone`, tính cả hai đầu) và cách xử lý ngày không có dữ liệu (điền 0 thay vì bỏ trống).

#### Bước 4: làm backend theo lớp

Thứ tự từ dưới lên:

| Lớp | Việc | Quy ước |
|---|---|---|
| Entity | Thêm trường khớp migration | `ddl-auto: validate` nên lệch cột sẽ báo lỗi khi khởi động |
| Repository | Truy vấn | Dùng JPA `Specification` cho lọc động trên entity; dùng `NamedParameterJdbcTemplate` hoặc truy vấn native cho thống kê, gộp |
| DTO | `record` bất biến | Tên khớp schema trong `openapi.yaml` |
| Service | Logic, giao dịch, nhật ký | Xem mục 14.1 |
| Controller | Nhận tham số, kiểm hợp lệ, gọi service | Mỏng; không chứa logic |
| `SecurityConfig` | Gắn permission cho đường dẫn | Xem mục 17.2 |
| `Permissions` | Hằng chuỗi quyền | Nơi duy nhất khai báo chuỗi quyền |

#### Bước 5: viết test backend

Xem mục 17.3. Viết test cùng lúc với mã, không để sau.

#### Bước 6: cập nhật hợp đồng và dữ liệu mẫu

1. `docs/api/openapi.yaml`: thêm đường dẫn, tham số, schema, mã lỗi, mô tả quy tắc nghiệp vụ.
2. `frontend/mock/examples.js`: thêm ví dụ cho schema mới; chạy `node mock/build-mock-spec.mjs` để kiểm.
3. Kiểm toàn vẹn tham chiếu: mọi `$ref` phải trỏ tới schema tồn tại (chạy script đọc YAML và so tập tên schema).

#### Bước 7: làm frontend

Xem mục 14.2, rồi mục 15.4 (ứng viên) hoặc 16.9 (quản trị).

#### Bước 8: kiểm tra trên trình duyệt thật

Xem mục 17.1.

#### Bước 9: lint, build, chạy test

```bash
# Frontend
cd frontend
./node_modules/.bin/oxlint
./node_modules/.bin/vite build

# Backend: chỉ các test liên quan trước, bộ đầy đủ do CI chạy
cd backend
./mvnw test -Dtest='TênTest1,TênTest2'
```

Chạy test liên quan trước cho nhanh; bộ test đầy đủ chạy trên CI (mục 18.4).

#### Bước 10: cập nhật tài liệu tri thức

| Tài liệu | Cập nhật khi |
|---|---|
| `docs/api/openapi.yaml` | Mọi thay đổi API |
| `docs/knowledge/flows/admin.md` | Thêm hoặc đổi luồng, quy tắc, trường hợp biên |
| `docs/knowledge/frontend.md` | Thêm component dùng chung hoặc mẫu mới |
| `docs/knowledge/tech-debt.md` | Còn việc dở hoặc hạn chế đã biết |
| `docs/rbac.md` | Thêm quyền |
| `docs/design/Thiet_Ke_UI_UX.md` mục 9, 11 | Khác thiết kế hoặc đã xử lý điểm chưa khớp |

#### Bước 11: commit, mở PR, tự review

Xem mục 18.

#### Bước 12: CI xanh, merge, dọn dẹp

Xem mục 18.

---

## 14. Chuẩn kỹ thuật dùng chung

### 14.1 Backend

#### 14.1.1 Quy tắc bắt buộc của dự án

Rút từ `docs/knowledge/conventions.md`; áp dụng cho mọi khu.

1. **Chuyển trạng thái có điều kiện**: dùng `UPDATE ... WHERE id = :id AND status IN (...)` trả số dòng; 0 dòng nghĩa là thua cuộc đua và trả 409. Không "đọc rồi ghi". Truy vấn cập nhật khai báo `@Modifying(clearAutomatically = true, flushAutomatically = true)`.
2. **Vào ra bên ngoài nằm ngoài transaction**: gọi dịch vụ AI, lưu trữ tệp nằm ngoài `@Transactional`; transaction chỉ ngắn quanh lệnh ghi. Việc chạy nền nhận mã phiên hoặc DTO, không nhận entity tải lười.
3. **Không ghi nhật ký dữ liệu nhạy cảm**: không transcript, khoá API, khoá lưu trữ đầy đủ; nhật ký ứng dụng chỉ ghi mã phiên, mã người dùng, mã lỗi, tên lớp lỗi. DTO chứa transcript ẩn `toString`.
4. **Khoá lưu trữ do server sinh** (`audio/{userId}/{sessionId}/{uuid}.{đuôi}`), không dùng tên tệp của client, không công khai.
5. Thời gian lấy từ `Clock` được tiêm vào, không gọi `Instant.now()` trực tiếp, để test điều khiển được thời gian.
6. **Mọi lệnh gọi ra ngoài đi qua interface** (`SttClient`, `LlmClient`, `AudioStorage`, `DeliveryMetricsProvider`) để thay bằng đối tượng giả khi test.
7. **Cấu hình** dùng `record` gắn `@ConfigurationProperties` (mẫu `JwtProperties`, `AiProperties`).
8. **Mã lỗi mới** thêm vào `docs/api/openapi.yaml` (mô tả `ErrorResponse.code`), và `Data_Dictionary.md` nếu là `error_code` của phiên.
9. **Controller mỏng**: không chứa logic; kiểm quyền sở hữu tài nguyên chỉ qua lớp dùng chung (ví dụ `SessionAccess.requireOwned`).
10. **Phần tính toán thuần** (tính điểm, định dạng) không có vào ra, để kiểm thử đơn vị ở biên.

#### 14.1.2 Service và giao dịch

Mẫu thao tác ghi: kiểm, thay đổi, ghi nhật ký, trong cùng một transaction.

```java
@Transactional
public AdminQuestionDto update(UUID id, QuestionUpsertRequest request, AuthUser admin) {
    Question question = questions.findById(id).orElseThrow(AdminQuestionService::notFound);
    // kiểm và áp thay đổi
    save(question);                       // saveAndFlush: lỗi ràng buộc lộ ra tại đây
    audit(admin, "UPDATE", question, "Cập nhật nội dung");   // cùng transaction
    return AdminQuestionDto.from(question, usageOf(id));
}
```

Quy ước đi kèm:

- Thời điểm lấy từ `Clock` được tiêm vào, không gọi `Instant.now()` trực tiếp (để test điều khiển được thời gian).
- Lỗi nghiệp vụ ném `ApiException(status, code, message, fieldErrors)`; `GlobalExceptionHandler` đổi thành `ErrorResponse`.
- Trường hợp "đặt đúng trạng thái đang có" là thao tác thành công, không đổi gì và **không ghi nhật ký** (idempotent).
- Gọi một phương thức `@Transactional` của chính lớp từ bên trong lớp đó sẽ **không** mở transaction mới (proxy không bị qua). Khi cần transaction riêng cho từng mục của thao tác hàng loạt, dùng `TransactionTemplate`.

#### 14.1.3 Truy vấn an toàn

| Nguy cơ | Cách phòng |
|---|---|
| SQL injection | Mọi giá trị người dùng qua tham số có tên; không nối chuỗi |
| Sắp xếp theo cột tuỳ ý | Danh sách cho phép (`Map` từ khoá sang biểu thức SQL); khoá lạ trả 400 |
| Ký tự `%`, `_`, `\` trong ô tìm kiếm | Escape trước khi đưa vào `LIKE`, khai báo `ESCAPE '\'` |
| Tham số có thể null trong truy vấn native | Ép kiểu rõ: `CAST(:x AS varchar) IS NULL OR cột = CAST(:x AS varchar)` để PostgreSQL biết kiểu |
| Truy vấn N+1 khi thêm số liệu cho danh sách | Một truy vấn gom theo tập id của trang (`GROUP BY question_id`), không truy vấn từng dòng |
| Giá trị ngoài danh mục | Kiểm với danh mục (`Taxonomy.isIndustry`); sai trả 400 trên đúng trường thay vì trả số 0 gây hiểu lầm |

Tìm kiếm dùng `ILIKE`: không phân biệt hoa thường với chữ ASCII, nhưng chữ tiếng Việt có dấu phải đúng hoa thường vì cơ sở dữ liệu dùng locale C. Đây là hạn chế đã ghi nhận.

### 14.2 Frontend

#### 14.2.1 Cấu trúc

| Thư mục | Vai trò |
|---|---|
| `src/api/` | Mỗi nhóm API một file; mọi lệnh gọi đi qua `client.js` (`request`, `downloadBlob`) |
| `src/layouts/` | `AuthLayout` (màn chia đôi xác thực), `AppLayout` (khu ứng viên), `AdminLayout` (khu quản trị: header `QUẢN TRỊ`, thanh điều hướng, menu tài khoản, xác nhận đăng xuất, footer riêng) |
| `src/pages/` | Mỗi màn một file `.jsx` và một `.module.css` |
| `src/components/` | Component dùng chung: `Modal`, `ConfirmDialog`, `Toast`, `Pagination`, `Breadcrumb`, `Icon`, `ChangePasswordCard`, `AnnouncementBanner` |
| `src/constants/` | `scoring.js` (thông điệp lỗi, rubric), `taxonomy.js` (ngành, vị trí, loại, độ khó) |
| `src/auth/` | Phiên đăng nhập, `RequireAuth`, `RequireAdmin` |

#### 14.2.2 Mẫu tải dữ liệu

Mọi trang danh sách theo cùng một mẫu để tránh lỗi đua dữ liệu:

```jsx
const key = `${JSON.stringify(filters)}|${keyword}|${page}|${reloadKey}`
useEffect(() => {
  let cancelled = false
  list({ ...filters, keyword, page, size })
    .then((data) => {
      if (cancelled) return
      if (data.content.length === 0 && page > 0) setPage(page - 1)   // xoá hết dòng cuối trang
      else setResult({ key, data, error: null })
    })
    .catch((error) => !cancelled && setResult({ key, data: null, error }))
  return () => { cancelled = true }
}, [filters, keyword, page, key])
const loading = result.key !== key       // khác khoá nghĩa là đang tải bản mới
```

- Cờ `cancelled` loại bỏ kết quả của lần gọi cũ khi bộ lọc đổi nhanh.
- Ô tìm kiếm có độ trễ 400 ms (`debounce`); đổi bộ lọc thì về trang đầu. Không gọi `setPage` bên trong hàm cập nhật của `setState` (hàm cập nhật phải thuần, StrictMode gọi hai lần).
- Tải lại sau thao tác bằng cách tăng `reloadKey`.
- Lỗi tải hiển thị cùng nút "Thử lại".

#### 14.2.3 Biểu mẫu và hộp thoại

- Biểu mẫu `noValidate`: chỉ kiểm phía người dùng những trường thiết kế đánh dấu bắt buộc; còn lại dựa vào `fieldErrors` của backend, hiển thị dưới đúng ô.
- Lỗi 409 trùng nội dung hiển thị dưới ô Nội dung, giữ nguyên dữ liệu đã nhập.
- Trong lúc đang lưu (`busy`), nút và việc đóng hộp thoại bị khoá; hộp thoại giữ focus.
- Hộp xác nhận (`ConfirmDialog`) nêu đối tượng trong khung trích dẫn, hậu quả, cách hoàn tác; nút nguy hiểm màu đỏ.
- Thông báo thành công dùng `Toast` (nền đậm, tự ẩn sau 4,5 giây). Hàm đóng truyền vào `Toast` phải ổn định (`useCallback`), nếu không bộ đếm giờ bị đặt lại mỗi lần gõ phím và thông báo không bao giờ tự ẩn.

#### 14.2.4 Quy tắc lỗi (bắt buộc)

Theo `.claude/rules/frontend-errors.md`:

1. Văn bản lỗi API hiển thị cho người dùng đi qua `apiErrorMessage(err, fallback)` và bảng trong `constants/scoring.js`. Không in `err.message` thô hay mã lỗi thô.
2. Backend thêm mã lỗi mới thì thêm câu tiếng Việt vào `scoring.js`; chỉ thêm khoá, không đổi hay xoá khoá cũ; không sửa `ApiError`.
3. 429 và 403 khi ghi không làm mất dữ liệu người dùng đã nhập và không điều hướng; khôi phục trạng thái nút sau lỗi.
4. Giao diện xử lý 403 bằng thông báo, chỉ 401 mới đăng xuất.

Ngoại lệ có chủ đích: thông báo lỗi cấp file khi nhập CSV (`INVALID_IMPORT_FILE`) do backend viết sẵn bằng tiếng Việt cụ thể (thiếu cột nào, sai mã hoá) và được hiển thị nguyên văn, vì nội dung thay đổi theo từng file.

#### 14.2.5 CSS và đáp ứng

- CSS Modules, dùng token (`--primary`, `--border`, `--text-strong`...) trong `index.css`; không giá trị màu cứng.
- Bảng admin chuyển thành thẻ xếp dọc dưới 600 px (nhãn cột lấy từ `data-label`); thanh điều hướng admin cuộn ngang và ẩn thanh cuộn trên màn hẹp vì có 7 mục.
- Quy tắc từ `.claude/rules/frontend-css.md`: không margin âm trong phần tử có `overflow`; không đặt `display: flex` trực tiếp trên `<td>`; thay đổi cuộn hoặc bố cục phải kiểm bằng mắt trên trình duyệt thật.
- Ngăn phải (`Modal` với `placement="right"`): dùng `align-items: flex-start` kèm `min-height: 100%`. Nếu dùng `stretch` thì chiều cao khoá bằng màn hình và nội dung dài tràn ra ngoài nền trắng.

Quy tắc CSS bắt buộc khi sinh code từ Figma nằm ở mục 10.3; mục này bổ sung phần khu quản trị.

### 14.3 Công nghệ

| Lớp | Công nghệ |
|---|---|
| Backend | Java 21, Spring Boot, Spring Security (JWT không trạng thái), Spring Data JPA và `NamedParameterJdbcTemplate`, Flyway, PostgreSQL |
| Frontend | React 19, Vite, `react-router` v7, CSS Modules, kiểm bằng `oxlint` |
| Kiểm thử | JUnit 5, Mockito, MockMvc, PostgreSQL thật cho test tích hợp |
| Hợp đồng | `docs/api/openapi.yaml`, dữ liệu mẫu cho mock Prism ở `frontend/mock/examples.js` |

---

## 15. Khu ứng viên: backend và frontend

Phần này áp dụng quy trình mục 13 và chuẩn mục 14 cho khu ứng viên: đăng ký, đăng nhập, chọn câu hỏi, ghi âm, chấm điểm, xem kết quả, lịch sử.

### 15.1 Màn hình, API và dữ liệu

| Route | Trang (`frontend/src/pages`) | File API (`src/api`) | Endpoint backend |
|---|---|---|---|
| `/` | `LandingPage` | không | không |
| `/login`, `/register` | `LoginPage`, `RegisterPage` | `auth.js` | `POST /auth/login`, `POST /auth/register` |
| `/forgot-password`, `/reset-password` | `ForgotPasswordPage`, `ResetPasswordPage` | `auth.js` | `POST /auth/forgot-password`, `POST /auth/reset-password` |
| `/dashboard` | `DashboardPage` (hook `useProgress`, `useSuggestions`) | `history.js`, `questions.js` | `GET /history`, `GET /questions` |
| `/questions` | `QuestionsPage` | `questions.js` | `GET /questions`, `GET /questions/random`, `GET /questions/{id}` |
| `/practice`, `/practice/:sessionId` | `PracticeLobby`, `PracticePage` (hook `useStartPractice`, `useAudioRecorder`, `useSessionResult`) | `practice.js` | `POST /practice-sessions`, `GET /practice-sessions/{id}`, `POST /{id}/answer`, `POST /{id}/evaluate` |
| `/results/:sessionId` | `ResultsPage` | `practice.js` | `GET /practice-sessions/{id}/result`, `POST /{id}/rescore` |
| `/history` | `HistoryPage` | `history.js` | `GET /history`, `GET /history/{id}` |
| `/profile`, `/settings` | `ProfilePage`, `SettingsPage` (tuỳ chọn luyện tập lưu ở `utils/preferences.js`; đổi mật khẩu qua `ChangePasswordCard`) | `account.js` | `PUT /account/password` |
| `/upgrade`, `/upgrade/success` | `UpgradePage`, `UpgradeSuccessPage` | không | chưa có cổng thanh toán |

Bảng dữ liệu chính của khu ứng viên:

| Bảng | Nội dung |
|---|---|
| `users`, `roles`, `user_roles` | Tài khoản, vai trò (đăng ký mới chỉ nhận `CANDIDATE`) |
| `questions` | Ngân hàng câu hỏi; ẩn bằng `status = HIDDEN` |
| `practice_sessions` | Một lượt luyện: trạng thái, khoá âm thanh, mã lỗi, mốc thời gian |
| `score_results`, `score_criteria`, `score_points`, `score_errors` | Kết quả chấm: điểm, tiêu chí, đối chiếu theo ý, lỗi kiến thức |
| `evaluation_attempts` | Mỗi lượt chấm thật, để tính hạn mức theo ngày |
| `api_usages` | Mỗi lần gọi dịch vụ AI: độ trễ, chi phí |
| `password_reset_tokens` | Token đặt lại mật khẩu (lưu băm) |

### 15.2 Backend khu ứng viên

#### 15.2.1 Kiến trúc

Ba lớp Controller, Service, Repository trên PostgreSQL và Flyway. Mọi lệnh gọi ra ngoài đi qua **interface (port)** để test thay bằng đối tượng giả:

| Port | Việc | Bản chạy thật |
|---|---|---|
| `SttClient` | Chuyển giọng nói thành văn bản | Gemini hoặc Groq (cấu hình `ai.provider`) |
| `LlmClient` | Chấm điểm theo tiêu chí | Gemini hoặc Groq |
| `KnowledgeErrorDetector` | Tìm phát biểu sai về chuyên môn (câu Kỹ thuật) | Gemini hoặc Groq |
| `AudioStorage` | Lưu âm thanh | S3, hoặc thư mục cục bộ khi dev |
| `DeliveryMetricsProvider` | Tốc độ nói, từ đệm | `DeliveryCalculator` (tính bằng code, không dùng AI) |

Phần tính điểm (`service/scoring`: `ScoreCalculator`, `RubricConfig`, `QuoteValidator`, `DeliveryCalculator`, `CorrectnessCalculator`) là **mã thuần, không I/O**, nên kiểm thử đơn vị ở biên.

Chấm điểm chạy **bất đồng bộ trong tiến trình**: `POST /evaluate` trả 202 ngay, một luồng nền chạy pipeline, trạng thái ở cơ sở dữ liệu là nguồn sự thật, client theo dõi bằng cách hỏi lại (quyết định ghi ở `docs/knowledge/decisions/ADR-001-cham-diem-bat-dong-bo.md`).

#### 15.2.2 Luồng luyện tập

```
Client                          API                              Nền (scoringExecutor)
  │ POST /practice-sessions ──► tạo phiên CREATED
  │ POST /{id}/answer (audio) ─► kiểm quyền, thời lượng, định dạng, dung lượng
  │                              lưu âm thanh, rồi markUploaded → UPLOADED
  │ POST /{id}/evaluate ───────► kiểm hạn mức; markProcessing → PROCESSING
  │ ◄── 202                      đưa việc vào hàng đợi ───────► ScoringPipeline.run:
  │                                                              1 lấy âm thanh
  │                                                              2 nhận dạng giọng nói
  │                                                              3 dưới 15 từ → FAILED
  │                                                              4 LLM chấm theo schema
  │                                                              5 kiểm trích dẫn, tính điểm
  │                                                              6 ghi kết quả → SCORED
  │ GET /{id} (hỏi lại mỗi 2 giây) ◄── trạng thái
  │ GET /{id}/result ◄── kết quả khi SCORED
```

#### 15.2.3 Máy trạng thái của phiên

| Trạng thái | Chuyển từ | Hàm chuyển (`PracticeSessionRepository`) |
|---|---|---|
| `CREATED` | (tạo mới) | |
| `UPLOADED` | `CREATED`, `UPLOADED`, `FAILED` | `markUploaded` |
| `PROCESSING` | `UPLOADED`, `FAILED` | `markProcessing` |
| `PROCESSING` (chấm lại transcript) | `SCORED`, `FAILED` đã có kết quả | `markRescoring` |
| `SCORED` | `PROCESSING` | `markScored` |
| `FAILED` | `PROCESSING` | `markFailed` |
| `UPLOADED` (hoàn tác khi hàng đợi đầy) | `PROCESSING` | `revertToUploaded` |

**Quy tắc bắt buộc**: mọi chuyển trạng thái là một `UPDATE ... WHERE id = :id AND status IN (...)` trả số dòng. 0 dòng nghĩa là thua cuộc đua: trả 409, không "đọc rồi ghi". Nhờ vậy hai yêu cầu đồng thời chỉ một bên thắng.

#### 15.2.4 Quy tắc từng bước

| Bước | Quy tắc |
|---|---|
| Quyền sở hữu | Chỉ qua `SessionAccess.requireOwned`: phiên không tồn tại trả 404, của người khác trả 403 |
| Upload | Thời lượng khai báo từ 10 đến 180 giây; MIME thuộc danh sách cho phép (webm, ogg, mpeg, wav...), kiểm cả đuôi tệp; tối đa 10 MB; khoá lưu trữ do **server** sinh, không dùng tên tệp của client; lưu xong mới `markUploaded`; nộp lại thì xoá tệp cũ (cố gắng hết sức) |
| Hạn mức | Tối đa 3 phiên đang chấm mỗi người (429 `TOO_MANY_PROCESSING`); tối đa 20 lượt chấm mỗi người mỗi ngày theo giờ Việt Nam (429 `DAILY_LIMIT_EXCEEDED`); cả hai chỉnh được ở trang Vận hành của admin |
| Hàng đợi | Executor 2 đến 4 luồng, hàng đợi 20; đầy thì hoàn tác về `UPLOADED` và trả 503 |
| Nhận dạng giọng nói | Thời gian chờ 15 giây, thử lại đúng 1 lần; transcript dưới 15 từ thì `FAILED` mã `ANSWER_TOO_SHORT` |
| Chấm bằng LLM | Trả JSON theo schema; điểm tiêu chí phải là số nguyên 1 đến 5; tối đa 2 lần gọi; câu Kỹ thuật có đáp án tham chiếu thì đối chiếu theo ý và chạy song song bộ tìm lỗi kiến thức (lỗi hay quá hạn của lượt này thì bỏ qua) |
| Trích dẫn | Tiêu chí từ 3 điểm trở lên mà trích dẫn không có trong transcript (đã chuẩn hoá) thì hạ xuống 2 điểm; hơn 50% trích dẫn sai thì thử lại LLM một lần |
| Tính điểm | **Server tự tính**: tổng = Σ trọng số × (điểm − 1) / 4; thiếu dữ liệu trình bày thì chia lại trọng số; lạc đề giới hạn tối đa 30; bỏ qua mọi tổng điểm do LLM trả |
| Nghi chèn lệnh | Vẫn chấm theo nội dung thật, đánh dấu `injection_suspected`, chỉ ghi nhật ký mã phiên và mã người dùng |
| Sửa transcript | `POST /{id}/rescore` nhận transcript đã sửa (ít nhất 15 từ), không gọi lại nhận dạng giọng nói; hàng đợi đầy thì hoàn tác về `SCORED`, kết quả cũ còn nguyên |
| Khôi phục | Khởi động lại khi đang chấm: phiên chuyển `FAILED` mã `SERVER_RESTART`; phiên chấm quá hạn bị đánh `PROCESSING_TIMEOUT` |

#### 15.2.5 Xác thực và câu hỏi

| Chức năng | Quy tắc |
|---|---|
| Đăng ký | Email duy nhất (không phân biệt hoa thường); mật khẩu tối thiểu 8 ký tự, băm; chỉ nhận vai trò `CANDIDATE` |
| Đăng nhập | JWT hiệu lực 24 giờ; sai mật khẩu 5 lần thì khoá tạm 15 phút (429 `ACCOUNT_LOCKED`); tài khoản bị quản trị viên khoá trả 403 `ACCOUNT_DISABLED` (chỉ báo khi đã đúng mật khẩu, để không lộ email nào tồn tại) |
| Quên mật khẩu | Luôn trả 200 dù email có tồn tại hay không; token một lần, hạn 30 phút, khoảng chờ 60 giây; đặt lại xong thì vô hiệu mọi token còn lại |
| Xác thực mỗi yêu cầu | Bộ lọc JWT chỉ lấy danh tính, nạp lại người dùng và quyền từ cơ sở dữ liệu ở **mỗi** yêu cầu; tài khoản không còn hoạt động coi như chưa đăng nhập |
| Danh sách câu hỏi | Chỉ câu hỏi đang hiển thị; lọc theo ngành, vị trí (kèm câu "Chung" của ngành), độ khó, loại, từ khoá; không trả đáp án tham chiếu |
| Lịch sử | Chỉ phiên của chính người gọi |

#### 15.2.6 Mã lỗi và ý nghĩa cho người dùng

| Mã | Tình huống | Người dùng làm gì |
|---|---|---|
| `ANSWER_TOO_SHORT` | Dưới 15 từ | Ghi âm lại, trả lời đầy đủ hơn |
| `STT_ERROR` | Không nhận dạng được giọng nói | Kiểm tra micro, ghi âm lại hoặc chấm lại |
| `LLM_ERROR`, `INVALID_RESULT`, `INTERNAL_ERROR` | Dịch vụ chấm lỗi hoặc kết quả không hợp lệ | Chấm lại sau ít phút |
| `SERVER_RESTART`, `PROCESSING_TIMEOUT` | Gián đoạn hoặc quá thời gian | Chấm lại |
| `SESSION_PROCESSING`, `SESSION_ALREADY_SCORED`, `SESSION_NOT_READY` | Trạng thái phiên không cho thao tác (409) | Đợi, hoặc xem kết quả |
| `TOO_MANY_PROCESSING`, `DAILY_LIMIT_EXCEEDED` | Hết hạn mức (429) | Đợi phiên đang chấm xong, hoặc quay lại ngày mai |
| `SERVICE_UNAVAILABLE` | Hàng đợi chấm đầy hoặc lưu trữ lỗi (503) | Thử lại sau |

Mã lỗi mới phải được thêm vào `openapi.yaml`, `Data_Dictionary.md` (nếu là `error_code`) và `frontend/src/constants/scoring.js`.

### 15.3 Thay đổi thường gặp ở khu ứng viên và nơi phải sửa

Nhiều giá trị xuất hiện ở cả backend, frontend và tài liệu. Đổi một nơi mà quên nơi kia là nguồn lệch phổ biến nhất.

| Thay đổi | Nơi phải sửa |
|---|---|
| Thêm mã lỗi chấm | Mã trong `ScoringPipeline`; `openapi.yaml` và `Data_Dictionary.md`; `FAILED_MESSAGES` trong `scoring.js`; frame Figma trạng thái lỗi; test pipeline |
| Đổi trọng số hoặc tiêu chí rubric | `RubricConfig` và `RUBRIC_VERSION`; `Rubric_Cham_Diem.md`; `WEIGHTS`, `CRITERIA` trong `scoring.js`; màn Kết quả trong Figma và `Thiet_Ke_UI_UX.md` |
| Đổi prompt chấm | `PROMPT_VERSION`; test prompt |
| Đổi ngưỡng tốc độ nói hoặc từ đệm | `DeliveryCalculator` (bảng ngưỡng); `wpmScore`, `fillerScore` trong `scoring.js`; màn Kết quả và Cấu hình chấm điểm |
| Đổi danh mục ngành, vị trí | `Taxonomy.java` và `frontend/src/constants/taxonomy.js` (phải khớp nhau); `Danh_Muc_Nganh_Vi_Tri.md`; bộ lọc trong Figma |
| Đổi giới hạn thời lượng ghi âm | `app.audio.min-seconds`, `max-seconds`; `MIN_RECORDING_SECONDS`, `MAX_RECORDING_SECONDS` trong `constants/practice.js`; `openapi.yaml`; màn ghi âm trong Figma |
| Thêm định dạng âm thanh | Danh sách MIME cho phép trong `PracticeSessionService`; cách đặt đuôi tệp trong `api/practice.js`; kiểm tra trên các trình duyệt |
| Đổi nhà cung cấp AI | `ai.provider` và cấu hình tương ứng; không đổi mã khác nhờ port |
| Đổi hạn mức chấm | Chỉnh ở trang Vận hành (không cần sửa mã); giá trị mặc định ở `application.yml` |

### 15.4 Frontend khu ứng viên

#### 15.4.1 Khung và phiên đăng nhập

- Hai khung: `AuthLayout` (màn chia đôi cho đăng nhập, đăng ký, quên mật khẩu) và `AppLayout` (header, footer sau đăng nhập; chứa `AnnouncementBanner` hiển thị thông báo của quản trị viên).
- Phiên đăng nhập (`auth/`): JWT 24 giờ; "Ghi nhớ đăng nhập" lưu ở `localStorage`, không chọn thì chỉ ở `sessionStorage` của tab. `RequireAuth` bảo vệ các route sau đăng nhập; `GuestOnly` chuyển người đã đăng nhập khỏi màn đăng nhập và đăng ký. Chỉ lỗi 401 khi đang có token mới phát sự kiện đăng xuất.
- Kiểm tra biểu mẫu phía client (`auth/validation.js`) theo `RegisterRequest` và `LoginRequest` trong hợp đồng; backend vẫn kiểm lại.
- Lỗi đăng nhập: `ACCOUNT_DISABLED` hiện màn tài khoản bị khoá; `ACCOUNT_LOCKED` hiện màn tạm khoá 15 phút; 401 hiện "Email hoặc mật khẩu không chính xác"; 400 gắn lỗi dưới từng ô.

#### 15.4.2 Phòng luyện tập

| Phần | Cách làm |
|---|---|
| Tạo phiên | `useStartPractice`: nhận một mã câu hỏi hoặc một hàm lấy câu ngẫu nhiên, gọi `POST /practice-sessions`, rồi chuyển tới `/practice/:sessionId` |
| Ghi âm | `useAudioRecorder` dùng `MediaRecorder`, chọn định dạng đầu tiên mà trình duyệt hỗ trợ trong danh sách ưu tiên; trạng thái `idle`, `requesting`, `recording`, `paused`, `stopped`; xin quyền micro và xử lý bị từ chối (màn "chưa có quyền micro") |
| Giới hạn | Từ 10 giây đến 3 phút (`constants/practice.js`); cảnh báo khi còn 30 giây; tự dừng khi hết giờ |
| Nghe lại | Trình phát cho phép nghe lại, ghi lại hoặc nộp |
| Nộp | `uploadAnswer` gửi `multipart/form-data` (phần `audio` và `durationSeconds`), đuôi tệp theo định dạng ghi được (`webm`, `ogg`, `m4a`); sau đó `evaluateSession` |
| Theo dõi | `useSessionResult` hỏi lại trạng thái mỗi 2 giây cho đến `SCORED` hoặc `FAILED`; trong lúc chờ hiện tiến trình bốn bước (tải bản ghi, chuyển thành văn bản, phân tích tốc độ và từ đệm, chấm theo rubric) |
| Lỗi chấm | Phiên `FAILED` hiện thông điệp từ `FAILED_MESSAGES[errorCode]` (mã lạ dùng câu chung, không lộ mã thô) kèm nút phù hợp: câu quá ngắn hoặc không nhận dạng được thì **Ghi âm lại**; lỗi dịch vụ, khởi động lại thì thêm **Chấm lại** |
| 409 khi thao tác | Phiên đang chấm hoặc đã chấm: theo dõi hoặc chuyển sang xem kết quả, không báo lỗi chung |

#### 15.4.3 Kết quả, lịch sử, tổng quan

- **Kết quả** (`ResultsPage`): vòng điểm tổng; từng tiêu chí (`CriteriaCard`) kèm trọng số, lý do, trích dẫn; chỉ số trình bày (tốc độ nói, từ đệm, thang điểm); công thức "trọng số × (điểm − 1) / 4"; tuyên bố kết quả do AI tạo ra chỉ hỗ trợ luyện tập. **Sửa transcript** mở ô sửa, gửi `rescore`, rồi theo dõi như lần chấm đầu.
- **Lịch sử** (`HistoryPage`): bảng phiên có tìm kiếm, bộ lọc, phân trang; xem chi tiết.
- **Tổng quan** (`DashboardPage`): lời chào, mục tiêu tuần, số liệu tổng hợp, câu hỏi gợi ý, phiên gần đây.
- **Hồ sơ, cài đặt**: mục tiêu luyện tập (ngành, vị trí) và tuỳ chọn hiển thị lưu ở trình duyệt theo từng người dùng; đổi mật khẩu gọi API thật.

#### 15.4.4 Quy tắc riêng cho giao diện ứng viên

1. Mọi lỗi API đi qua `apiErrorMessage` (mục 14.2); mã lỗi chấm có câu tiếng Việt riêng trong `FAILED_MESSAGES`.
2. Màn có thao tác bất đồng bộ phải có đủ trạng thái: chưa bắt đầu, đang xử lý, thành công, lỗi có lối ra (nguyên tắc thiết kế số 4).
3. Không bao giờ chỉ dựa vào màu để báo điểm tốt hay yếu: thanh điểm kèm số và nhãn.
4. Hiển thị giới hạn trước khi người dùng làm (thời lượng, số lượt còn lại), không đợi lỗi mới báo.
5. Kiểm trên trình duyệt thật cả luồng ghi âm (xin quyền micro, dừng, nghe lại), vì phần này không kiểm được bằng lint hay build.
6. Khi chưa có backend, chạy với dữ liệu mẫu từ hợp đồng: `npm run dev:mock` (mục 17.1).

### 15.5 Quy trình thêm hoặc đổi một chức năng ứng viên

Làm theo 12 bước ở mục 13, với các lưu ý riêng:

1. **Bước 1 (yêu cầu)**: đối chiếu use case và quy tắc trong đặc tả (mục 3.1), xem tham chiếu liên quan (mục 3.2) và bảng đầu vào (mục 3.3) đã cập nhật chưa.
2. **Bước 3 (API)**: nếu chạm luồng chấm điểm, xác định rõ giá trị nào nằm ở bảng "nơi phải sửa" (mục 15.3).
3. **Bước 4 (backend)**: tuân thủ quy tắc mục 14.1: cập nhật có điều kiện, I/O ngoài transaction, đi qua port, không ghi nhật ký dữ liệu nhạy cảm.
4. **Bước 5 (test)**: không test nào được gọi dịch vụ AI hoặc S3 thật; dùng `@MockitoBean` cho các port; test đồng thời cho chuyển trạng thái; test mã lỗi mới ở cả ba lớp (pipeline, API, frontend).
5. **Bước 7 (frontend)**: bám Figma; nếu đổi luồng ghi âm hoặc theo dõi trạng thái, đọc `useAudioRecorder` và `useSessionResult` trước.
6. **Bước 8 (trình duyệt)**: kiểm thật các trạng thái lỗi (từ chối quyền micro, mất mạng, lỗi chấm) ở 1366 px và 390 px.

### 15.6 Hạn chế đã biết của khu ứng viên

- Nút "Nghe AI nhận xét" vẫn gọi endpoint `feedback/audio`, endpoint này đã bị bỏ khỏi hợp đồng vì chưa có dịch vụ đọc nhận xét; theo mã hiện tại nút sẽ báo lỗi. Cần quyết định: ẩn nút hoặc làm lại endpoint.
- Lịch sử gọi `GET /questions/{id}` cho từng dòng để lấy nội dung câu hỏi (N+1) vì phiên không mang nội dung câu hỏi; lọc theo từ khoá chỉ trong trang hiện tại.
- Tệp ghi âm của lịch sử chưa có đường dẫn phát lại hợp lệ trong hợp đồng, nên nút nghe lại có thể bị khoá.
- Thời lượng ghi âm do client khai (`durationSeconds`) nên tốc độ nói có thể bị làm giả.
- Chỉ chạy được một bản backend (hàng đợi chấm nằm trong bộ nhớ): khởi động lại làm mất việc đang chạy, được bù bằng mã `SERVER_RESTART`.
- Trang Nâng cấp chưa có cổng thanh toán.

Danh sách đầy đủ và cập nhật ở `docs/knowledge/tech-debt.md`.

---

## 16. Khu quản trị: backend và frontend

Phần này áp dụng quy trình mục 13 và chuẩn mục 14 cho khu quản trị: thống kê, quản lý câu hỏi và người dùng, nhật ký, giám sát, vận hành.

### 16.1 Trang, API, dữ liệu và quyền

#### 16.1.1 Các trang admin, API và quyền

| Route | Trang (`frontend/src/pages`) | File API (`frontend/src/api`) | Controller backend | Quyền cần có |
|---|---|---|---|---|
| `/admin` | `AdminOverviewPage` (kèm `AdminUserActivity` bản rút gọn) | `adminAnalytics.js`, `adminUsers.js`, `adminScoring.js` | `AdminAnalyticsController`, `AdminUserController` | `analytics.read`, `users.read` |
| `/admin/users` | `AdminUsersPage` (`AdminUserActivity` bản đầy đủ), `AdminUserDetail` | `adminUsers.js` | `AdminUserController`, `AdminRoleController` | `users.read`, `users.lock`, `users.reset`, `roles.manage` |
| `/admin/questions` | `AdminQuestionsPage`, `QuestionInsightsPanel`, `QuestionImportDialog` | `adminQuestions.js`, `adminAuditLogs.js` | `AdminQuestionController` | `questions.write`, `questions.restore` (hiện lại) |
| `/admin/audit-logs` | `AdminAuditLogPage` | `adminAuditLogs.js` | `AdminAuditLogController` | `audit.read` |
| `/admin/scoring-config` | `AdminScoringConfigPage` | `adminScoring.js` | `AdminScoringConfigController` | `scoring.read` |
| `/admin/monitoring` | `AdminMonitoringPage` | `adminMonitoring.js` | `AdminMonitoringController` | `monitoring.read`, `scoring.retry` |
| `/admin/operations` | `AdminOperationsPage` | `adminOperations.js` | `AdminOperationsController` | `operations.manage` |
| `/admin/account` | `AdminAccountPage`, `ChangePasswordCard` | `account.js` | `AccountController` | chỉ cần đăng nhập |
| Mọi `/admin/*` khi không phải ADMIN | `ForbiddenPage` | | | |

Ngoài ra `AnnouncementController` (`GET /announcements/active`) phục vụ băng thông báo ở app ứng viên (`AnnouncementBanner`), chỉ cần đăng nhập.

#### 16.1.2 Danh sách endpoint admin

| Nhóm | Endpoint |
|---|---|
| Thống kê | `GET /admin/analytics/overview`, `/breakdown`, `/users/{userId}`, `/export` |
| Người dùng | `GET /admin/users`, `GET /admin/users/export`, `POST /admin/users/bulk-status`, `POST /admin/users/{id}/password-reset`, `PATCH /admin/users/{id}/status` |
| Vai trò | `GET /admin/roles`, `PUT /admin/users/{id}/roles` |
| Câu hỏi | `GET/POST /admin/questions`, `PUT/DELETE /admin/questions/{id}`, `POST /{id}/restore`, `GET /stats`, `GET /insights`, `GET /export`, `POST /bulk`, `POST /import` |
| Nhật ký | `GET /admin/audit-logs`, `GET /admin/audit-logs/admins` |
| Cấu hình chấm | `GET /admin/scoring-config` |
| Giám sát | `GET /admin/monitoring`, `POST /admin/monitoring/retry-failed` |
| Vận hành | `GET/POST /admin/announcements`, `PUT/DELETE /admin/announcements/{id}`, `GET/PUT /admin/limits`, `GET /admin/login-events` |
| Tài khoản cá nhân | `GET /account`, `PUT /account/profile`, `PUT /account/password` |

#### 16.1.3 Migration cơ sở dữ liệu của khu admin

Flyway, đánh số liên tiếp, **không sửa migration đã chạy**; mọi thay đổi là một file mới.

| File | Nội dung |
|---|---|
| `V6__rbac.sql` | Bảng `roles`, `permissions`, `user_roles`, `role_permissions` và dữ liệu seed |
| `V7__audit_detail.sql` | Cột `audit_logs.detail` |
| `V8__admin_figma.sql` | `questions.updated_at`, `users.last_login_at`, `audit_logs.entity_label` (điền lại cho dòng cũ); quyền `audit.read`, `scoring.read` |
| `V9__monitoring.sql` | Quyền `monitoring.read`, `scoring.retry`; chỉ mục phiên `FAILED` |
| `V10__users_reset.sql` | Quyền `users.reset` |
| `V11__operations.sql` | Bảng `announcements`, `app_settings`, `login_events`; quyền `operations.manage` |

#### 16.1.4 Quyền (RBAC)

Quyền dạng `tài_nguyên.hành_động`. ADMIN có toàn bộ 14 quyền; CANDIDATE chỉ có `questions.read`, `sessions.own`. Nguồn sự thật là bảng `user_roles` và `role_permissions`; cột cũ `users.role` được giữ để tương thích. Chi tiết và ý nghĩa từng quyền ở `docs/rbac.md`.

### 16.2 Nhật ký thao tác

`AuditService.record(adminId, action, entityType, entityId, label, detail)`:

| Tham số | Ý nghĩa |
|---|---|
| `action` | `CREATE`, `UPDATE`, `HIDE`, `RESTORE`, `DELETE`, `LOCK`, `UNLOCK`, `ASSIGN_ROLE`, `REVOKE_ROLE`, `RETRY_SCORING`, `SEND_RESET` |
| `entityType` | `QUESTION`, `USER`, `ROLE_ASSIGNMENT`, `SCORING`, `ANNOUNCEMENT`, `SETTING` |
| `label` | Nhãn đối tượng **lúc thao tác** (nội dung câu hỏi, email); giữ lại để dòng nhật ký còn đọc được khi đối tượng đã bị xoá hoặc đổi nội dung |
| `detail` | Mô tả thay đổi bằng tiếng Việt ("Hiển thị → Ẩn", danh sách trường đã sửa, "20 → 35") |

Hệ quả thiết kế:

- Ẩn câu đã có phiên luyện ghi `HIDE` (không phải `DELETE`) vì dữ liệu không bị xoá thật.
- `label` và `detail` bị cắt cho vừa cột (255 và 500 ký tự), không cắt giữa cặp ký tự đại diện.
- Một số đối tượng không có id (`SETTING`, `SCORING`): để `entityId` rỗng, `label` nêu rõ.
- Giao diện chọn nhãn hành động theo cả `action` và `entityType` vì `CREATE`, `UPDATE`, `DELETE` dùng chung cho nhiều loại.

### 16.3 Thao tác hàng loạt

Dùng cho: ẩn, hiện lại, xoá câu hỏi; khoá, mở khoá tài khoản; chấm lại phiên lỗi.

```java
for (UUID id : new LinkedHashSet<>(ids)) {          // bỏ trùng, giữ thứ tự
    try {
        Outcome outcome = tx.execute(status -> processOne(id, admin));   // mỗi mục một transaction
        counts.merge(outcome, 1, Integer::sum);
    } catch (ApiException e) {
        if (e.getStatus() != HttpStatus.NOT_FOUND) throw e;
        notFound++;                                  // một mục mất không huỷ cả lô
    }
}
```

- Giới hạn số mục mỗi lần (200 cho câu hỏi và người dùng, 20 cho chấm lại).
- Quyền đặc biệt kiểm **trước khi** đổi gì (ví dụ hiện lại hàng loạt cần `questions.restore`).
- Kết quả trả về chia loại, giao diện dùng để báo "đã ẩn 5, bỏ qua 2".

### 16.4 Nhập và xuất CSV

**Nhập** (`QuestionImportService`):

1. Bắt buộc UTF-8: giải mã với `CodingErrorAction.REPORT`; sai thì báo "File phải là CSV mã hoá UTF-8" kèm hướng dẫn Excel.
2. Đọc bằng `CsvParser` (RFC 4180: ô trong ngoặc kép, dấu phẩy, xuống dòng, nháy kép thoát). Không thêm thư viện.
3. Giới hạn 1 MB và 500 dòng; tên cột chấp nhận cả tiếng Anh và tiếng Việt; giá trị chấp nhận cả mã (`MEDIUM`) và nhãn ("Trung bình").
4. Hai chế độ: `dryRun=true` (mặc định) chỉ kiểm từng dòng; `dryRun=false` kiểm lại rồi lưu các dòng hợp lệ trong một transaction. Dòng lỗi bị bỏ qua và báo lý do theo số dòng trong file.
5. Kiểm trùng: trong file (khoá vị trí và nội dung) và với cơ sở dữ liệu (một truy vấn theo `md5(content)`, khớp chỉ mục duy nhất `uq_questions_position_content`). Nếu một câu trùng xuất hiện giữa lúc xem trước và lúc lưu, ràng buộc cơ sở dữ liệu chặn và API trả 409 `DUPLICATE_QUESTION`, không câu nào được lưu.

**Xuất** (`CsvCells`):

- UTF-8 có BOM để Excel đọc đúng tiếng Việt.
- Ô bắt đầu bằng `=`, `+`, `-`, `@`, tab, xuống dòng được thêm dấu nháy đơn phía trước (chống formula injection).
- Xuất ngân hàng câu hỏi dùng đúng cột và nhãn của file nhập; bộ nhập bỏ dấu nháy đơn đã thêm, nên xuất rồi nhập lại khớp nguyên văn.
- Có giới hạn số dòng (10.000 câu hỏi, 20.000 người dùng); vượt thì báo lọc bớt.

### 16.5 Thống kê

- Dùng `NamedParameterJdbcTemplate`, tổng hợp ở cơ sở dữ liệu, không kéo dữ liệu về rồi cộng.
- Khoảng ngày: `[from, to]` là ngày lịch theo múi giờ cấu hình, đổi thành `[đầu ngày from, đầu ngày to+1)`.
- Biểu đồ theo ngày điền đủ mọi ngày trong khoảng (ngày không có dữ liệu là 0); giới hạn tối đa 366 ngày để chuỗi không quá dài.
- Lọc theo ngành: chỉ tính phiên luyện câu thuộc ngành (`question_id IN (SELECT id FROM questions WHERE industry = :industry)`); số liệu không gắn với ngành (tổng người dùng, tài khoản mới) không đổi theo ngành và giao diện ghi chú rõ.
- Độ trễ trung bình và p95: `percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)`.

### 16.6 Chấm lại hàng loạt (giám sát)

- Chỉ chọn phiên `FAILED` có mã lỗi thử lại được (không gồm `ANSWER_TOO_SHORT`, vì cần người dùng ghi âm lại) và còn audio.
- Giành quyền chấm bằng `markProcessing`, một `UPDATE ... WHERE status IN (...)` có điều kiện: nếu người dùng vừa tự chấm lại thì trả 0 và bỏ qua phiên đó.
- Đưa việc vào hàng đợi chấm; hàng đợi đầy (`TaskRejectedException`) thì trả phiên về `FAILED` với mã lỗi cũ và dừng.
- Không tính vào hạn mức lượt chấm trong ngày của người dùng (admin quyết định), nhưng mỗi lượt vẫn tốn chi phí AI; giao diện nói rõ.
- Tiêm executor bằng interface `TaskExecutor` (không phải lớp cụ thể) vì các test thay bằng đối tượng giả.

### 16.7 Cấu hình sửa được và thông báo

- **Giới hạn chấm điểm** (`SettingsService`): đọc từ bảng `app_settings` ở mỗi lần dùng (một truy vấn theo khoá chính), nếu không có dòng thì dùng giá trị trong `application.yml`. Đổi trên giao diện có hiệu lực ngay, không cần khởi động lại. Có kiểm khoảng giá trị (1 đến 500 lượt/ngày, 1 đến 20 phiên đồng thời).
- **Thông báo cho ứng viên** (`AnnouncementService`): lọc theo "đang bật và trong khoảng thời gian"; mốc trống nghĩa là không giới hạn phía đó; tối đa 3 thông báo, cảnh báo xếp trước.
- **Lịch sử đăng nhập quản trị** (`LoginAuditService`): ghi trong transaction riêng (`REQUIRES_NEW`) để không bị cuốn theo khi đăng nhập thất bại; lỗi khi ghi chỉ ghi log, không làm hỏng đăng nhập; chỉ ghi cho email thuộc ADMIN; giữ 90 ngày.

### 16.8 Tài khoản cá nhân

- Đổi mật khẩu: sai mật khẩu hiện tại được cộng vào `failed_login_count` giống đăng nhập sai; đủ 5 lần khoá tạm 15 phút. Mục đích: phiên bị chiếm không dò được mật khẩu qua trang này.
- Gửi email đặt lại mật khẩu cho người dùng dùng lại đúng đường tạo token của "Quên mật khẩu" (cùng hạn 30 phút, cùng khoảng chờ); tài khoản đang bị khoá trả 409 `USER_LOCKED`.

### 16.9 Frontend khu quản trị

Thêm một trang admin mới gồm: file trang, file CSS, file API (nếu nhóm mới), route trong `App.jsx` (bên trong `RequireAdmin` và `AdminLayout`), mục trong `NAV_ITEMS` của `AdminLayout.jsx`.

#### 16.9.1 Chọn nhiều, sắp xếp, lọc

- Chọn nhiều dòng chỉ trên trang hiện tại; đổi trang hoặc bộ lọc thì bỏ chọn (gắn lựa chọn với khoá danh sách).
- Tiêu đề cột sắp xếp được là nút trong `<th>` kèm `aria-sort`; cột đang chọn hiện mũi tên theo chiều.
- Bộ lọc phụ thuộc nhau: đổi ngành thì xoá vị trí; ô vị trí chỉ liệt kê vị trí của ngành đã chọn.

#### 16.9.2 Phân quyền ở giao diện

- `RequireAdmin` hiển thị trang 403 cho người không phải ADMIN. Đây chỉ là tiện ích; quyền thật do backend kiểm.
- Ẩn nút khi chắc chắn sẽ bị từ chối (ví dụ không hiện "Khoá" cho quản trị viên khác hay chính mình), nhưng backend vẫn chặn.
### 16.10 Giải thích thiết kế theo khu

| Khu | Quyết định | Lý do |
|---|---|---|
| Câu hỏi: ẩn và xoá | Một nút, backend quyết: đã có phiên luyện thì ẩn, chưa có thì xoá vĩnh viễn | Giữ nguyên lịch sử và kết quả đã chấm; giao diện chỉ hiển thị nhãn phù hợp từ `practiceCount` |
| Câu hỏi: số liệu luyện tập | `practiceCount`, `averageScore`, `failedCount` lấy bằng một truy vấn gom cho cả trang | Tránh N+1 |
| Câu hỏi: "Cần chú ý" | Điểm trung bình thấp chỉ tính câu có từ 3 phiên đã chấm | Một phiên điểm thấp không nên kéo câu lên đầu danh sách |
| Câu hỏi: nhân bản | Mở biểu mẫu Thêm điền sẵn, không có API riêng | Câu trùng vẫn bị chặn bởi kiểm trùng có sẵn |
| Câu hỏi: xem trước | Dựng ở giao diện bằng `QuestionPills` | Không cần API; hiển thị đúng thứ ứng viên thấy, không có đáp án tham chiếu |
| Nhật ký: lịch sử từng câu | Dùng lại `GET /admin/audit-logs?entityId=` | Không tạo bảng lịch sử riêng |
| Tổng quan: lọc ngành | Chỉ lọc số liệu gắn với phiên | Tài khoản không có ngành; giao diện ghi chú thẻ nào không lọc |
| Cấu hình chấm điểm | Đọc từ hằng số của bộ chấm | Luôn khớp cách hệ thống thật tính điểm; ngưỡng WPM và từ đệm được chuyển thành bảng dữ liệu để một nơi quyết định |
| Giám sát | Đếm chất lượng, không hiển thị transcript | Giữ đúng nguyên tắc riêng tư |
| Người dùng: khoá hàng loạt | Bỏ qua và liệt kê quản trị viên và chính mình | Cùng quy tắc với khoá từng người |
| Vận hành: giới hạn | Lưu ở `app_settings`, đọc mỗi lần dùng | Có hiệu lực ngay; nếu cần hiệu năng sau này có thể thêm bộ nhớ đệm có hạn |
| Vận hành: IP đăng nhập | Lấy từ `getRemoteAddr()` | Sau reverse proxy là IP của proxy; cần bật forward headers khi triển khai (đã ghi trong `tech-debt.md`) |

---

## 17. Kiểm thử và bảo mật

### 17.1 Kiểm tra trên trình duyệt thật

Lint và build không bắt được lỗi bố cục, cuộn, tràn, và không kiểm được luồng ghi âm bằng micro. Mỗi thay đổi giao diện phải kiểm thật.

#### 17.1.1 Chạy môi trường kiểm

1. Bật PostgreSQL cổng 5433 (xem phụ lục C), chờ `pg_isready -p 5433` báo sẵn sàng.
2. Chạy backend với biến môi trường đã nạp từ `.env` và `AUDIO_STORAGE=local`.
3. Chạy Vite (`vite --port 5173`).
4. Dùng **tài khoản thử riêng** do bạn tạo cho việc kiểm (đăng ký qua giao diện hoặc API; với khu quản trị thì nâng thành ADMIN trong CSDL local). Không dùng hoặc sửa tài khoản thật.
5. Chưa có backend: chạy `npm run dev:mock` (mock Prism dựng từ `openapi.yaml`, dữ liệu mẫu ở `frontend/mock/examples.js`). Mock trả dữ liệu cố định nên không thay được bước kiểm với backend thật.

#### 17.1.2 Việc cần kiểm

| Việc | Cách |
|---|---|
| Luồng chính từng chức năng | Làm thật: lọc, thêm, sửa, ẩn, hiện lại, nhập CSV, khoá, đổi vai trò... |
| Mọi trạng thái | Rỗng, lỗi, đang tải, xác nhận, thành công |
| Tràn ngang ở 390 px | Mở trang trong iframe cùng origin rộng 390 px và so `scrollWidth` với `clientWidth` |
| Ngăn và hộp thoại dài | Cuộn xuống cuối, kiểm nội dung không tràn ra ngoài nền |
| Bàn phím | Tab, Esc, focus trong hộp thoại |
| Nhật ký | Thao tác vừa làm có dòng đúng nhãn, chi tiết đúng không |

Riêng khu ứng viên, kiểm thêm: xin quyền micro và bị từ chối; ghi, dừng, nghe lại, ghi lại; mốc nhắc còn 30 giây và tự dừng; nộp bài và theo dõi trạng thái; từng loại lỗi chấm; sửa transcript rồi chấm lại; đăng nhập sai, tạm khoá, quên và đặt lại mật khẩu.

#### 17.1.3 Dọn dẹp sau khi kiểm

- Hoàn lại dữ liệu đã thử (hiện lại câu đã ẩn, xoá câu và thông báo nhập thử, trả vai trò về như cũ).
- Tắt backend và Vite; tắt PostgreSQL nếu không còn dùng.
- Xoá tài khoản thử khi xong hẳn. Bảng nhật ký không cho xoá người dùng còn dòng nhật ký (`ON DELETE RESTRICT`), nên xoá dòng nhật ký của tài khoản đó trước.

Lưu ý bộ nhớ: máy yếu có thể bị hệ thống dừng tiến trình nền khi thiếu bộ nhớ. Chỉ bật các dịch vụ khi cần và tắt ngay sau khi kiểm xong.

### 17.2 Bảo mật

#### 17.2.1 Gắn quyền vào đường dẫn

Trong `SecurityConfig`, quy tắc cụ thể phải đặt **trước** quy tắc chặn mặc định `.requestMatchers("/admin/**").denyAll()`. Quên đặt quy tắc cho đường dẫn mới nghĩa là mọi người, kể cả ADMIN, nhận 403.

```java
.requestMatchers(HttpMethod.GET, "/admin/users", "/admin/users/export")
    .hasAuthority(Permissions.USERS_READ)
.requestMatchers(HttpMethod.POST, "/admin/users/bulk-status").hasAuthority(Permissions.USERS_LOCK)
.requestMatchers(HttpMethod.POST, "/admin/users/*/password-reset").hasAuthority(Permissions.USERS_RESET)
...
.requestMatchers("/admin/**").denyAll()
```

Đường dẫn con dùng chung nhóm (như `/admin/users/export`) vẫn cần khai báo riêng nếu quyền hoặc phương thức khác nhóm cha.

#### 17.2.2 Checklist bảo mật khi thêm endpoint

- [ ] Có permission riêng; đã thêm vào `Permissions`, migration, `SecurityConfig`, `docs/rbac.md`.
- [ ] Người không có quyền nhận 403 (có test).
- [ ] Không có nối chuỗi SQL với dữ liệu người dùng; cột sắp xếp lấy từ danh sách cho phép.
- [ ] Mọi tham số có giới hạn (độ dài, kích thước trang, số mục hàng loạt, kích thước file).
- [ ] Xuất CSV chống formula injection.
- [ ] Phản hồi không chứa mật khẩu, token, khoá lưu trữ, nhận xét AI, bản ghi âm.
- [ ] Tài khoản "Hệ thống" không xuất hiện trong danh sách hay số liệu.
- [ ] Thao tác nguy hiểm bị chặn đúng ở backend: không khoá quản trị viên khác hay chính mình; không tự thu hồi quyền ADMIN của mình; không thu hồi ADMIN hoạt động cuối cùng.
- [ ] Thao tác thay đổi dữ liệu có ghi nhật ký.

#### 17.2.3 Bảo mật riêng của khu ứng viên

- [ ] Mọi thao tác trên phiên luyện tập đi qua kiểm quyền sở hữu: phiên của người khác trả 403, không tồn tại trả 404.
- [ ] Khoá lưu trữ âm thanh do server sinh; không dùng tên tệp của client; không công khai.
- [ ] Không ghi nhật ký transcript, khoá API, khoá lưu trữ đầy đủ.
- [ ] Danh sách câu hỏi và kết quả trả cho ứng viên không chứa đáp án tham chiếu.
- [ ] Đăng nhập không lộ email nào tồn tại (đăng nhập, quên mật khẩu); khoá tạm sau nhiều lần sai.
- [ ] Mật khẩu băm, giới hạn độ dài theo thuật toán băm (72 byte), không ghi nhật ký.
- [ ] Hạn mức chấm theo người dùng và theo ngày để chặn một người lấp đầy hàng đợi hoặc làm tăng chi phí AI.
- [ ] Mọi lệnh gọi dịch vụ AI có giới hạn thời gian và số lần thử lại; kết quả AI luôn qua kiểm schema và kiểm trích dẫn.
- [ ] Giao diện không in thông báo lỗi thô của server cho người dùng.

### 17.3 Kiểm thử backend

#### 17.3.1 Loại test

| Loại | Dùng cho | Ví dụ |
|---|---|---|
| Unit (Mockito) | Logic thuần của service, trường hợp biên | `AdminQuestionServiceTest`, `AdminUserServiceTest` |
| Tích hợp (MockMvc, PostgreSQL thật) | Toàn luồng HTTP, quyền, truy vấn thật | `AdminFigmaApiIntegrationTest`, `AdminQuestionBankIntegrationTest`, `AdminMonitoringIntegrationTest`, `AdminUsersManagementIntegrationTest`, `AdminOperationsIntegrationTest` |
| Tham số hoá hoặc biên | Bộ phân tích, định dạng, phần tính điểm | `CsvParserTest`, `ScoreCalculatorTest`, `QuoteValidatorTest`, `DeliveryCalculatorTest` |
| Luồng ứng viên | Tạo phiên, tải lên, chấm, kết quả, quyền sở hữu, đồng thời | `PracticeSessionCreateIntegrationTest`, `PracticeSessionUploadIntegrationTest`, `PracticeSessionEvaluateIntegrationTest`, `EvaluationPipelineIntegrationTest`, `EvaluateConcurrencyTest` |

#### 17.3.2 Quy tắc viết test tích hợp

1. Kế thừa `AbstractSessionApiTest` (tạo sẵn hai người dùng `owner`, `other`, một câu hỏi, MockMvc, JDBC).
2. Tạo admin riêng trong `@BeforeEach` và gán role bằng `grantRole`; dọn trong `@AfterEach`.
3. **Dữ liệu theo ngày riêng** (ví dụ 2001-05-05) cho test thống kê, để khoảng `from=to` cho số liệu chính xác dù CSDL phát triển có dữ liệu thật.
4. **Dọn dữ liệu đúng thứ tự khoá ngoại**: nhật ký của admin phải xoá trước khi xoá admin (`audit_logs.admin_id ... ON DELETE RESTRICT`); chỉ xoá dữ liệu do chính test tạo (ví dụ giới hạn theo `updated_by` của admin test), không xoá cả bảng.
5. Với test cần so khớp văn bản có dấu, chọn phần ASCII (mã ngẫu nhiên) để không phụ thuộc hoa thường của dấu.
6. Test về chấm điểm không gọi AI thật: thay executor bằng đối tượng giả (`@MockitoBean(name = "scoringExecutor") TaskExecutor`).
7. Mỗi quy tắc nghiệp vụ một test: thành công, lỗi 400, 403 (người dùng không đủ quyền), 404, 409, trường hợp biên.
8. Test phân quyền: khi thêm permission, cập nhật `RbacMigrationIntegrationTest` (danh sách permission) và `AdminRoleApiIntegrationTest` (số permission của ADMIN).

#### 17.3.3 Chạy test

```bash
cd backend
export JAVA_HOME="$HOME/.jdks/openjdk-23.0.1"
# nạp .env từng dòng (có ký tự & trong DATABASE_URL, không dùng source):
while IFS='=' read -r k v; do v="${v%$'\r'}"; [[ -z "$k" || "$k" == \#* || -z "$v" ]] && continue; export "$k=$v"; done < ../.env
./mvnw test -Dtest='AdminQuestionBankIntegrationTest,AdminQuestionServiceTest'
```

- Bỏ qua biến rỗng khi nạp `.env`: biến rỗng đè giá trị giả trong cấu hình test và làm hàng loạt test lỗi.
- Chạy theo nhóm test liên quan khi làm việc; bộ test đầy đủ chạy trên CI.
- Trên máy phát triển, `AdminConcurrencyIntegrationTest` có thể hỏng nếu CSDL cục bộ có sẵn nhiều admin (kiểm admin cuối cùng đếm toàn CSDL); CI qua. Không sửa tài khoản thật để cho test qua.

---

## 18. Git, PR, review và merge

### 18.1 Nhánh và commit

- Mỗi nhóm công việc một nhánh `feature/<tên-ngắn>`, tạo từ `main` mới nhất. Nhánh nối tiếp nhau (nhánh sau tạo từ nhánh trước) được phép khi công việc phụ thuộc, nhưng phải merge đúng thứ tự hoặc gộp thành một PR.
- Commit theo từng bước có nghĩa (API, giao diện, tài liệu), mô tả thay đổi bằng tiếng Việt không dấu như lịch sử hiện có.
- **Không** thêm dòng `Co-Authored-By`, "Generated with" hay nhắc đến AI trong commit hoặc mô tả PR (quy định ở `AGENTS.md`).
- Không commit tệp chứa bí mật (`.env`, khoá). Thư mục `pics/` (ảnh xuất từ Figma) chưa được theo dõi bởi git, không commit nếu chưa có yêu cầu.
- Chỉ push khi người phụ trách yêu cầu; commit cục bộ thì không cần hỏi.

### 18.2 Mô tả PR

Gồm: mục tiêu; thay đổi chia theo backend và frontend; điều cần lưu ý khi triển khai (migration mới, quyền mới cấp cho ADMIN, cấu hình mới); cách đã kiểm tra (test chạy, trình duyệt, cỡ màn hình); tài liệu đã cập nhật; hạn chế đã biết.

### 18.3 Tự review

Đọc lại toàn bộ diff như người ngoài, tập trung vào:

| Hạng mục | Câu hỏi |
|---|---|
| Quyền | Mỗi đường dẫn mới có permission đúng và có test 403? |
| SQL | Giá trị luôn qua tham số? Cột sắp xếp trong danh sách cho phép? |
| Giao dịch | Thao tác hàng loạt mỗi mục một transaction? Nhật ký cùng transaction? |
| Đồng thời | Có "đọc rồi ghi" cần đổi thành cập nhật có điều kiện? Hai người cùng thao tác thì sao? |
| Dữ liệu | Migration điền lại dữ liệu cũ? Có thể chạy trên CSDL đã có dữ liệu? |
| Giao diện | Trạng thái nút sau lỗi? Lỗi 403/429 có mất dữ liệu người dùng đã nhập? Bộ đếm giờ và `useEffect` có phụ thuộc đúng? |
| Hạn chế | Ghi trong `tech-debt.md` chưa? |

Phát hiện lỗi thì **sửa trước khi merge**, đẩy commit sửa, để CI chạy lại; ghi tóm tắt review lên PR (lỗi đã sửa và phần đã soát).

### 18.4 CI và merge

1. CI gồm backend (bộ test đầy đủ), docker-backend, frontend; cả ba phải xanh.
2. Kiểm trạng thái hợp nhất sạch (không xung đột).
3. Merge bằng merge commit (đúng lịch sử hiện có).
4. Sau merge: cập nhật `main` ở máy, xoá nhánh đã merge cả ở máy lẫn trên GitHub (chỉ nhánh mình tạo, và đã chắc không còn commit nào ngoài `main`).
5. CD tự chạy sau CI trên `main` (đẩy image backend); migration mới tự chạy khi ứng dụng khởi động. Cần báo trước nếu migration cấp quyền mới hoặc đổi dữ liệu.

---

## 19. Tiêu chí hoàn thành

### 19.1 Một màn hình trong Figma được coi là xong khi

- [ ] Đã có bảng đầu vào và tham chiếu cho màn (mục 3.2, 3.3) và đã đối chiếu đặc tả.
- [ ] Có đủ trạng thái (mục 3.4).
- [ ] Dùng Variables, Text styles, component; không còn mã màu cứng.
- [ ] Tên frame đúng quy ước.
- [ ] Nội dung khớp hệ thống (mục 6.2).
- [ ] Đã qua checklist rà soát (mục 8.1) và các điểm lệch đã vào bảng.
- [ ] Đã xuất ảnh và cập nhật `Thiet_Ke_UI_UX.md`.

### 19.2 Một màn hình trong mã được coi là xong khi

- [ ] Dùng token và component có sẵn; không giá trị cứng.
- [ ] Mọi trạng thái đã thiết kế đều có.
- [ ] Lỗi API qua `apiErrorMessage`; mã lỗi mới đã có câu tiếng Việt.
- [ ] Đáp ứng ở 390 px, không tràn ngang.
- [ ] Truy cập bàn phím và nhãn đầy đủ.
- [ ] `oxlint` và `vite build` sạch.
- [ ] Đã kiểm trên trình duyệt thật ở 1366 px và 390 px; có ảnh minh chứng.
- [ ] Lệch có chủ đích đã ghi vào `Thiet_Ke_UI_UX.md`.
- [ ] Nếu đổi hợp đồng dữ liệu: `openapi.yaml` và dữ liệu mẫu cho mock đã cập nhật.

### 19.3 Backend

- [ ] Migration mới đúng số thứ tự, có điền lại dữ liệu cũ nếu cần.
- [ ] Quyền mới: `Permissions`, migration, `SecurityConfig`, `docs/rbac.md`, test RBAC.
- [ ] Service có `@Transactional` đúng chỗ; thao tác hàng loạt mỗi mục một transaction.
- [ ] Nhật ký có `label` và `detail`.
- [ ] Mọi tham số có giới hạn; SQL an toàn.
- [ ] Test: thành công, 400, 403, 404, 409, biên.
- [ ] `openapi.yaml` đã cập nhật; mọi `$ref` hợp lệ.

### 19.4 Frontend

- [ ] File API đúng nhóm; trang theo mẫu tải dữ liệu (cờ `cancelled`, `key`).
- [ ] Mọi lỗi hiển thị qua `apiErrorMessage`; mã lỗi mới có câu tiếng Việt trong `scoring.js`.
- [ ] Đủ trạng thái: tải, rỗng, lỗi (có Thử lại), không có kết quả lọc, xác nhận, thành công.
- [ ] Thao tác phá huỷ có hộp xác nhận.
- [ ] Đáp ứng ở 390 px, không tràn ngang; bảng thành thẻ dưới 600 px.
- [ ] Nhãn, `aria-*`, focus hộp thoại, bàn phím.
- [ ] `oxlint` và `vite build` sạch.
- [ ] Đã kiểm trên trình duyệt thật và hoàn lại dữ liệu thử.

### 19.5 Tài liệu và PR

- [ ] `flows/admin.md`, `frontend.md`, `tech-debt.md`, `Thiet_Ke_UI_UX.md` mục 9 và 11 cập nhật.
- [ ] Dữ liệu mẫu cho mock (`examples.js`) cập nhật.
- [ ] PR có mô tả đủ; đã tự review và sửa lỗi; CI xanh trước khi merge.

### 19.6 Riêng khu ứng viên

- [ ] Luồng chính chạy hết: chọn câu hỏi, ghi âm, nghe lại, nộp, theo dõi trạng thái, xem kết quả.
- [ ] Mọi mã lỗi chấm có câu tiếng Việt và nút hành động phù hợp (ghi âm lại hoặc chấm lại).
- [ ] Giới hạn (thời lượng, hạn mức) được hiển thị trước khi người dùng gặp lỗi.
- [ ] Các giá trị dùng chung nhiều nơi đã đồng bộ theo bảng "nơi phải sửa" (mục 15.3).
- [ ] Đã kiểm thật bằng micro, ở 1366 px và 390 px.
- [ ] Không test nào gọi dịch vụ AI hoặc lưu trữ thật.

---

## 20. Rủi ro và lỗi thường gặp

### 20.1 Thiết kế và sinh code

| Rủi ro | Biểu hiện | Cách phòng |
|---|---|---|
| Màu cứng trong Figma | Lô màn ⊕ không gắn biến | Bước 7.3 và 7.4 bắt buộc |
| Chỉ xem bản thu nhỏ | Chữ nhiều màn ⊕ chưa đọc kỹ | Xem 100% trước khi đóng |
| Nội dung không khớp hệ thống | `LLM_TIMEOUT`, "3 lượt mỗi tháng", ISO 27001 | Mục 6.2 trước khi vẽ |
| Tên cũ còn sót | "TalentSTAR AI" | Tìm theo tên khi rà soát |
| Mất dấu mô tả sinh màn | Không còn prompt của lô 24 màn | Lưu prompt cùng tài liệu (mục 7.6) |
| Mã khác Figma mà không ai biết | Khu admin từng chỉ có trang Thống kê trong khi Figma có Tổng quan, Nhật ký, Cấu hình đầy đủ | Mục 12.1: mọi lệch phải có dòng ghi |
| Tin vào mã sinh sẵn | Mã tham chiếu thường có vị trí tuyệt đối và giá trị màu cứng | Mục 10.3: viết lại bằng token và component |
| Thiết kế đòi dữ liệu chưa có | Bộ lọc ngành, cột Lượt luyện, Nhật ký | Mục 10.5: quyết định rồi mới làm |
| Chỉ chạy lint và build | Lỗi cuộn thừa chỉ lộ trên Chrome Windows | Mục 11.2: kiểm trên trình duyệt thật |
| Tràn ở cỡ nhỏ | Thanh điều hướng 7 mục ở 390 px | Cho cuộn ngang, ẩn thanh cuộn, đo tràn |
| Thiết kế từ trí nhớ, không có đặc tả hay tham chiếu | Màn thiếu trạng thái, quy tắc không khớp nghiệp vụ | Bảng đầu vào và bảng tham chiếu trước khi vẽ (mục 3) |
| Sao chép giao diện của hệ thống khác | Rủi ro bản quyền, mất nét riêng | Chỉ học nguyên tắc, ghi lý do theo và không theo (mục 3.2.9) |
| Bộ tham chiếu khu quản trị chưa được ghi lại | Quyết định giao diện admin không có căn cứ | Ghi bộ tham chiếu trước khi thiết kế loạt màn admin mới (mục 3.2.8) |
| Đặc tả mâu thuẫn nhau (bản nháp và bản mới) | Kết quả chấm theo STAR cố định so với tiêu chí rubric | Theo bản mới nhất, ghi vào bảng điểm chưa khớp (mục 3.1.2) |

### 20.2 Phát triển frontend và backend

| Tình huống | Nguyên nhân | Cách tránh |
|---|---|---|
| Endpoint mới trả 403 cho cả ADMIN | Thiếu quy tắc trong `SecurityConfig` nên rơi vào `denyAll` | Thêm matcher cụ thể trước `/admin/**` |
| Danh sách dài tải chậm | Truy vấn số liệu từng dòng (N+1) | Một truy vấn gom theo tập id của trang |
| Test thống kê chập chờn | Dùng dữ liệu của ngày hiện tại hoặc CSDL phát triển có dữ liệu thật | Dữ liệu theo ngày riêng, lọc đủ hẹp |
| Test xoá người dùng lỗi | Khoá ngoại `RESTRICT` từ `audit_logs` | Xoá dòng nhật ký của người đó trước |
| Truy vấn native với tham số null báo lỗi kiểu | PostgreSQL không đoán được kiểu của `null` | `CAST(:x AS varchar)` |
| Executor giả làm hỏng ngữ cảnh Spring | Tiêm lớp cụ thể trong khi test thay bằng interface | Tiêm bằng interface `TaskExecutor` |
| `@Transactional` không có tác dụng | Gọi phương thức của chính lớp (không qua proxy) | `TransactionTemplate` |
| Thông báo không tự ẩn | Hàm đóng mới mỗi lần render làm bộ đếm giờ khởi động lại | `useCallback` cho hàm truyền vào |
| Nội dung ngăn phải tràn ra ngoài nền | `align-items: stretch` khoá chiều cao | `flex-start` kèm `min-height: 100%` |
| Cột thao tác bảng lệch đường kẻ | `display: flex` đặt trên `<td>` | Đặt flex vào phần tử con |
| Thanh cuộn thừa trên Chrome Windows | Margin âm trong phần tử có `overflow` | Không dùng margin âm; vẽ đường kẻ bằng `box-shadow: inset` |
| Xuất CSV mở trong Excel chạy công thức | Ô bắt đầu bằng `=`, `+`, `-`, `@` | Thêm dấu nháy đơn (`CsvCells`) |
| Nhập CSV từ Excel báo sai mã hoá | Excel lưu theo ANSI | Hướng dẫn "CSV UTF-8" |
| Tìm kiếm tiếng Việt bỏ sót | `ILIKE` với locale C không phân biệt hoa thường chữ có dấu | Hạn chế đã biết, ghi trong tài liệu |
| Nhập `.env` làm hàng loạt test lỗi | Biến rỗng đè giá trị giả | Bỏ qua biến rỗng khi nạp |
| Máy thiếu bộ nhớ khi kiểm | Chạy đồng thời CSDL, backend, Vite, trình duyệt | Bật khi cần, tắt ngay sau khi kiểm; chạy test theo nhóm |

### 20.3 Riêng khu ứng viên

| Tình huống | Nguyên nhân | Cách tránh |
|---|---|---|
| Hai nơi có cùng một giá trị nhưng lệch nhau | Đổi trọng số, ngưỡng, danh mục, giới hạn thời lượng ở một nơi mà quên nơi khác | Bảng "nơi phải sửa" (mục 15.3) |
| Phiên kẹt ở "đang chấm" | Đọc rồi ghi trạng thái, hoặc lỗi giữa chừng không hoàn tác | Cập nhật có điều kiện; hàng đợi đầy thì hoàn tác; khôi phục khi khởi động |
| Người dùng bấm "Nghe AI nhận xét" và gặp lỗi | Nút gọi endpoint đã bỏ khỏi hợp đồng | Quyết định ẩn nút hoặc làm lại endpoint (mục 15.6) |
| Ghi âm không chạy trên một số trình duyệt | Định dạng `MediaRecorder` khác nhau giữa trình duyệt | Chọn định dạng hỗ trợ đầu tiên trong danh sách ưu tiên; kiểm nhiều trình duyệt |
| Lỗi chấm hiện mã thô hoặc câu chung chung | Mã lỗi mới chưa có trong `FAILED_MESSAGES` | Thêm câu tiếng Việt cùng lúc với mã lỗi |
| Test chạm dịch vụ AI thật, chập chờn và tốn tiền | Quên thay bằng đối tượng giả | `@MockitoBean` cho các port; cấu hình test dùng giá trị giả |
| Một người dùng làm nghẽn hàng đợi chấm | Không có hạn mức | Hạn mức theo người dùng và theo ngày, chỉnh ở trang Vận hành |

---

## Phụ lục A: công cụ Figma qua plugin Claude

| Nhóm | Công cụ | Dùng khi |
|---|---|---|
| Mở phiên | `create_session` | Đầu mọi công việc với một file |
| Đọc thiết kế | `get_metadata`, `get_screenshot`, `get_design_context`, `get_variable_defs` | Giai đoạn H |
| Tìm thư viện | `search_design_system`, `get_libraries` | Trước khi tạo hoặc sinh code |
| Ánh xạ mã | `get_code_connect_map`, `get_code_connect_suggestions`, `get_context_for_code_connect`, `add_code_connect_map`, `send_code_connect_mappings` | Gắn component Figma với file React |
| Ghi vào Figma | `use_figma` | Tạo hoặc sửa nội dung trong Figma (mục 7.7) |
| Đưa mã vào Figma | `html_to_figma`, `send_code_to_figma` | Đồng bộ ngược (mục 12.2) |
| Tài nguyên | `upload_assets`, `download_assets` | Ảnh, biểu tượng |
| Tương tác, chuyển động | `get_interaction_context`, `get_motion_context` | Màn có hoạt ảnh hoặc prototype |
| Phản hồi | `get_comments`, `set_comment_resolved_state` | Xử lý nhận xét trong file |
| Phiên bản | `save_file_version`, `create_branch` | Mốc thiết kế quan trọng, thử nghiệm không ảnh hưởng bản chính |

Kỹ năng bắt buộc nạp trước: `figma-design-to-code` (trước `get_design_context`), `figma-use` (trước `use_figma`).

---

## Phụ lục B: mẫu yêu cầu và bảng

### B1. Mẫu mô tả cho plugin sinh màn bổ sung

```
Trang đích: admin
Màn gốc làm mẫu: <danh sách tên frame>
Cần sinh các trạng thái cho mỗi màn: Đang tải, Không có dữ liệu, Lỗi tải,
  Xác nhận <hành động>, Thành công <hành động>
Hệ thống thiết kế: bộ Variables "InterviewAI / Màu"; Text styles Heading S,
  Body M, Body S, Caption, Overline; chỉ dùng component trong trang "component".
Nội dung: tiếng Việt, xưng "bạn", nêu đối tượng và hậu quả, có lối ra.
Tên frame: "Admin - <Màn> - <Trạng thái> ⊕", rộng 1280.
Bắt buộc: gắn Variables và Text styles, không dùng mã màu cứng, auto layout,
  không tự bịa số liệu nghiệp vụ.
Đầu ra: danh sách frame đã tạo và frame nào chưa gắn biến.
```

### B2. Mẫu yêu cầu cho Claude sinh code từ Figma

```
Làm màn: <tên màn> (route <đường dẫn>)
Figma: <liên kết có node-id>
Trạng thái cần làm: <mặc định, rỗng, lỗi, đang tải, ...>
Đọc trước: docs/design/Thiet_Ke_UI_UX.md mục <số>, docs/knowledge/frontend.md
Phải dùng lại: token trong index.css, Modal, ConfirmDialog, Toast, Pagination, Icon
Dữ liệu: <API đã có / cần thêm>
Không được: thêm thư viện, dùng vị trí tuyệt đối, chép giá trị cứng từ mã sinh sẵn,
  in thông báo lỗi thô của server
Kiểm sau khi làm: oxlint, vite build, đối chiếu 1366 px và 390 px, đo tràn
Báo lại: chỗ nào khác Figma và vì sao
```

### B3. Mẫu dòng trong bảng điểm chưa khớp

| Mã | Figma | Mã hoặc tài liệu | Cần chốt | Quyết định |
|---|---|---|---|---|
| M? | <điều Figma vẽ> | <điều hệ thống đang có> | <câu hỏi> | <người quyết và kết quả> |

### B4. Mẫu bảng tham chiếu hệ thống tương tự

Mỗi hệ thống hoặc mẫu một dòng; mỗi màn tham chiếu thêm một dòng ở bảng thứ hai.

| Mã | Khu | Hệ thống hoặc mẫu | Vai trò làm tham chiếu | Liên kết nguồn | Trạng thái | Giới hạn bằng chứng |
|---|---|---|---|---|---|---|
| `SYS-??` | ứng viên hoặc admin | <tên> | <mốc tham chiếu về điều gì> | <đường dẫn> | Đang hoạt động, mốc lịch sử hoặc không còn | <điều không kiểm chứng được> |

| Màn của mình | Màn tham chiếu (`SYS-??`) | Điều học | Điều không theo | Lý do | Ghi chú |
|---|---|---|---|---|---|
| <tên màn> | <màn nào, ở đâu> | <nguyên tắc, mẫu tương tác> | <điều không theo> | <phạm vi, ngôn ngữ, riêng tư, chi phí> | <ngày truy cập, người ghi> |

### B5. Mẫu bảng đầu vào thiết kế

| Màn (khu) | Use case và yêu cầu | Quy tắc cần thể hiện | Trạng thái cần có | Tham chiếu và điều học |
|---|---|---|---|---|
| <tên màn> (ứng viên hoặc admin) | `UC?`, `FR-?`, `UI-?` | `BR-?`, `AC-?`: <quy tắc hiển thị> | <mặc định, rỗng, tải, lỗi, xác nhận, thành công> | `SYS-??`: <điều học> |

---

## Phụ lục C: lệnh thường dùng

```bash
# PostgreSQL của dự án (cổng 5433); lệnh khởi động giữ đầu ra nên dùng pg_isready để biết đã sẵn sàng
D:/Database/PostgreSQL/app/bin/pg_ctl -D D:/Database/PostgreSQL/interview-data -l D:/Database/PostgreSQL/interview-data/server.log start
D:/Database/PostgreSQL/app/bin/pg_isready -p 5433
D:/Database/PostgreSQL/app/bin/pg_ctl -D D:/Database/PostgreSQL/interview-data stop -m fast

# Backend (sau khi nạp .env như mục 9.3)
cd backend && AUDIO_STORAGE=local ./mvnw spring-boot:run

# Frontend
cd frontend && ./node_modules/.bin/vite --port 5173        # proxy /api tới backend
cd frontend && npm run dev:mock                             # chưa có backend: mock Prism từ openapi.yaml

# Kiểm tra
cd frontend && ./node_modules/.bin/oxlint && ./node_modules/.bin/vite build
cd backend && ./mvnw test -Dtest='TênTest'

# PR
gh pr create --base main --head <nhánh> --title "..." --body-file <tệp>
gh pr checks <số>
gh pr merge <số> --merge
```

PostgreSQL cổng 5432 là của người dùng máy, không dùng cho dự án.

---

## Phụ lục D: bản đồ tệp

### Khu quản trị: backend (`backend/src/main/java/com/example/interviewpractice`)

| Thư mục | Tệp chính của khu admin |
|---|---|
| `controller/` | `AdminAnalyticsController`, `AdminQuestionController`, `AdminUserController`, `AdminRoleController`, `AdminAuditLogController`, `AdminScoringConfigController`, `AdminMonitoringController`, `AdminOperationsController`, `AccountController`, `AnnouncementController` |
| `service/` | `AdminQuestionService`, `QuestionImportService`, `AdminUserService`, `AdminRoleService`, `AnalyticsService`, `AuditService`, `AuditLogService`, `ScoringConfigService`, `MonitoringService`, `SettingsService`, `AnnouncementService`, `LoginAuditService`, `AccountService`, `PasswordResetService` |
| `dto/` | `AdminQuestionDto`, `QuestionInsights`, `QuestionImportResult`, `BulkResult`, `AdminUserItem`, `UserActivity`, `AuditLogItem`, `MonitoringReport`, `ScoringConfigDto`, `OperationsDtos`, ... |
| `util/` | `CsvParser`, `CsvCells` |
| `security/` | `Permissions`, `AuthUser`, `JwtAuthenticationFilter` |
| `config/` | `SecurityConfig`, `AsyncConfig` |
| `resources/db/migration/` | `V1` đến `V11` |

### Khu quản trị: frontend (`frontend/src`)

| Thư mục | Tệp chính của khu admin |
|---|---|
| `pages/` | `AdminOverviewPage`, `AdminUsersPage`, `AdminUserActivity`, `AdminUserDetail`, `AdminQuestionsPage`, `QuestionInsightsPanel`, `QuestionImportDialog`, `AdminAuditLogPage`, `AdminScoringConfigPage`, `AdminMonitoringPage`, `AdminOperationsPage`, `AdminAccountPage`, `ForbiddenPage` |
| `api/` | `adminAnalytics`, `adminQuestions`, `adminUsers`, `adminAuditLogs`, `adminScoring`, `adminMonitoring`, `adminOperations`, `account` |
| `components/` | `Modal`, `ConfirmDialog`, `Toast`, `Pagination`, `Breadcrumb`, `Icon`, `ChangePasswordCard`, `AnnouncementBanner` |
| `layouts/` | `AdminLayout` |
| `constants/` | `scoring.js`, `taxonomy.js` |

### Tài liệu

| Tệp | Nội dung |
|---|---|
| `docs/api/openapi.yaml` | Hợp đồng API |
| `docs/rbac.md` | Quyền |
| `docs/knowledge/flows/admin.md` | Luồng và quy tắc nghiệp vụ admin |
| `docs/knowledge/frontend.md` | Cách tổ chức mã giao diện |
| `docs/knowledge/tech-debt.md` | Hạn chế và việc còn dở |
| `docs/design/Thiet_Ke_UI_UX.md` | Đặc tả màn hình, điểm chưa khớp |

### Khu ứng viên: backend (`backend/src/main/java/com/example/interviewpractice`)

| Thư mục | Tệp chính |
|---|---|
| `controller/` | `AuthController`, `PasswordResetController`, `QuestionController`, `PracticeSessionController`, `HistoryController` |
| `service/` | `AuthService`, `PasswordResetService`, `QuestionService`, `PracticeSessionService`, `EvaluationService`, `ScoringPipeline`, `ScoreResultWriter`, `ResultService`, `HistoryService`, `SessionRecoveryRunner`, `SessionAccess` |
| `service/ai/` | `SttClient`, `LlmClient`, `LlmScorer`, `PromptBuilder`, `LlmResultValidator`, `KnowledgeErrorDetector`, các bản Gemini và Groq, `OneRetry`, `ApiUsageRecorder` |
| `service/scoring/` | `ScoreCalculator`, `RubricConfig`, `QuoteValidator`, `DeliveryCalculator`, `CorrectnessCalculator`, `ReferencePoints` |
| `service/storage/` | `AudioStorage`, `S3AudioStorage`, `LocalAudioStorage` |
| `config/` | `AsyncConfig` (executor chấm), `AiProperties`, `AudioProperties`, `AwsProperties`, `JwtProperties` |

### Khu ứng viên: frontend (`frontend/src`)

| Thư mục | Tệp chính |
|---|---|
| `pages/` | `LandingPage`, `LoginPage`, `RegisterPage`, `ForgotPasswordPage`, `ResetPasswordPage`, `DashboardPage`, `QuestionsPage`, `PracticeLobby`, `PracticePage`, `ResultsPage`, `HistoryPage`, `ProfilePage`, `SettingsPage`, `UpgradePage`, `UpgradeSuccessPage`, `NotFoundPage` |
| `hooks/` | `useAudioRecorder`, `useStartPractice`, `useSessionResult`, `useProgress`, `useSuggestions` |
| `api/` | `auth.js`, `questions.js`, `practice.js`, `history.js`, `account.js` |
| `layouts/` | `AuthLayout`, `AppLayout` |
| `constants/`, `utils/` | `practice.js`, `scoring.js`, `taxonomy.js`, `plans.js`, `format.js`, `preferences.js`, `fillers.js` |

### Tài liệu đặc tả và thiết kế

| Tệp | Nội dung |
|---|---|
| `docs/business/` | SRS v1.0, đặc tả use case, user story, rubric, danh mục ngành và vị trí, báo cáo khảo sát, proposal |
| `docs/design/Thiet_Ke_UI_UX.md` | Đặc tả màn hình, hệ thống thiết kế, điểm chưa khớp |
| `docs/architecture/` | Từ điển dữ liệu, ERD, kiến trúc hệ thống |
| `docs/knowledge/flows/scoring.md` | Luồng tạo phiên, tải lên, chấm điểm |

