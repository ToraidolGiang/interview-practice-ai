# Tài liệu thiết kế UI/UX: InterviewAI (luyện phỏng vấn AI bằng giọng nói)

| Mục | Nội dung |
|---|---|
| Phiên bản | v0.2, viết lại theo Figma ngày 30/11/2026 |
| Nguồn chuẩn | Figma `InterviewAI-Prototype` (file key `PPxY06nZ616c9D6B5yDW2q`), 3 trang: `ứng viên`, `component`, `admin` |
| Nguồn đối chiếu | Mã nguồn `frontend/src`, backend, `docs/api/openapi.yaml`, SRS v1.0, Đặc tả use case |
| Quy ước | Khi Figma và mã khác nhau, mục 6-7 mô tả **Figma**; chỗ khác được ghi ở mục 9-11 |

## 0. Mức độ kiểm chứng

| Phần | Cách lấy | Độ chắc chắn |
|---|---|---|
| Chữ trên màn trang `ứng viên` | Đọc cấu trúc lớp qua công cụ Figma (một lần, ngày 30/11) | Cao với chữ trực tiếp; chữ bên trong component lồng nhau chỉ xem bằng mắt ở một số màn |
| Màu, kiểu chữ | Bảng Variables và Text styles trong Figma | Cao |
| Component trang `component` | Xem bằng mắt các mục chính | Trung bình: chưa mở từng biến thể của `Điều khiển / *`, `Ngôn ngữ / Bộ chọn` |
| 16 màn gốc trang `admin` | 5 màn mới xem trực tiếp; 11 màn còn lại theo ảnh xuất `pics/admin` | Trung bình đến cao: chưa so từng chi tiết 11 màn với Figma hiện tại |
| 24 màn bổ sung trang `admin` | Sinh bằng plugin `figma-admin-plugin`, đã xem trên Figma | Cao về bố cục; chữ nhiều màn chỉ xem ở cỡ thu nhỏ |
| Luồng prototype (liên kết bấm) | **Chưa kiểm** | Mục 3 suy từ nút bấm và tên màn |
| Đáp ứng di động, truy cập | Figma chỉ có khung rộng 1280 | Mục 8 lấy từ mã nguồn |

---

## 1. Tổng quan

### 1.1 Mục tiêu sản phẩm

Web app cho ứng viên luyện phỏng vấn bằng giọng nói tiếng Việt: chọn câu hỏi theo ngành và vị trí, ghi âm trả lời, AI chấm theo rubric (kèm trích dẫn, tốc độ nói, từ đệm), xem lịch sử và tiến độ. Quản trị viên quản lý ngân hàng câu hỏi, tài khoản và theo dõi mức sử dụng.

### 1.2 Người dùng

| Vai trò | Mục tiêu | Hệ quả thiết kế |
|---|---|---|
| Khách | Hiểu sản phẩm, đăng ký | Landing có so sánh, 3 bước, bảng giá, câu hỏi thường gặp |
| Ứng viên | Biết câu trả lời yếu ở đâu và sửa được ngay | Một hành động chính mỗi màn; giải thích điểm minh bạch; giọng khích lệ |
| Quản trị viên | Giữ chất lượng ngân hàng câu hỏi, theo dõi chi phí AI | Bảng mật độ cao, lọc nhanh, xác nhận trước thao tác khó hoàn tác |

### 1.3 Nguyên tắc thiết kế (rút ra từ màn hình)

1. **Một việc chính mỗi màn**: nút chàm đặc là hành động chính.
2. **Minh bạch cách chấm**: điểm đi kèm trọng số, lý do, trích dẫn, công thức tổng.
3. **Báo trước**: nói rõ giới hạn 10 giây đến 3 phút, mốc nhắc 02:30, bảng trọng số trước khi ghi.
4. **Lỗi luôn có lối ra**: mỗi lỗi chấm có tiêu đề, giải thích, mã lỗi và nút kế tiếp.
5. **Xác nhận trước thao tác ảnh hưởng người khác**: ẩn, xoá câu hỏi, khoá tài khoản, đăng xuất.
6. **Công bố giới hạn của AI**: "Kết quả do AI tạo ra, chỉ dùng để hỗ trợ luyện tập, không phải đánh giá tuyển dụng chính thức."
7. **Tôn trọng riêng tư**: quản trị viên chỉ xem số liệu luyện tập, không xem mật khẩu, token, bản ghi âm.

---

## 2. Kiến trúc thông tin

### 2.1 Sitemap theo Figma, kèm route trong mã

```
Khách
├── Landing page ................................ /
├── Đăng nhập ................................... /login
├── Đăng ký ..................................... /register
├── Quên mật khẩu ............................... /forgot-password
└── Đặt mật khẩu mới ............................ /reset-password

Ứng viên
├── Tổng quan ................................... /dashboard
├── Ngân hàng câu hỏi ........................... /questions
├── Phòng luyện tập ............................. /practice/:sessionId
│   └── Kết quả chấm điểm, Sửa transcript ....... /results/:sessionId
├── Lịch sử & Tiến độ ........................... /history
├── Hồ sơ cá nhân ............................... /profile
├── Cài đặt tài khoản ........................... /settings
└── Nâng cấp Pro, Thanh toán thành công ......... /upgrade, /upgrade/success

Quản trị
├── Tổng quan hoạt động ......................... /admin
│   └── Chi tiết người dùng (ngăn kéo) .......... /admin (ngăn phải)
├── Quản lý câu hỏi ............................. /admin/questions
├── Nhật ký thao tác ............................ /admin/audit-logs
├── Cấu hình chấm điểm (chỉ xem) ................ /admin/scoring-config
├── Tài khoản quản trị .......................... /admin/account
└── 403 Không có quyền .......................... mọi /admin/* khi không phải ADMIN
```

Trong mã nhưng **không có frame Figma**: sảnh `/practice` (chưa có phiên) và trang 404.

### 2.2 Điều hướng

| Khu vực | Thanh chính | Menu tài khoản |
|---|---|---|
| Khách (Landing) | Trang chủ, Ngân hàng câu hỏi, Luyện tập phỏng vấn, Bảng giá, Đăng nhập, Đăng ký miễn phí, bộ chọn ngôn ngữ | Không có |
| Ứng viên | Tổng quan, Ngân hàng câu hỏi, Phòng luyện tập, Lịch sử & Tiến độ, chuông thông báo | Thẻ tên và gói ("Gói Miễn phí · còn 1/3 lượt"), Hồ sơ cá nhân, Cài đặt tài khoản, Lịch sử & Tiến độ, Nâng cấp Pro, Ngôn ngữ, Đăng xuất |
| Quản trị | Huy hiệu **QUẢN TRỊ**; Tổng quan, Quản lý câu hỏi, Nhật ký thao tác, Cấu hình chấm điểm | Tên, email, huy hiệu "Quản trị viên", Tài khoản quản trị, Nhật ký thao tác, Ngôn ngữ, Đăng xuất |

Footer: ứng viên có bản quyền bên trái và "Điều khoản sử dụng · Chính sách bảo mật · Hỗ trợ" bên phải; admin có "© 2026 InterviewAI · Trang quản trị" và "Chỉ tài khoản Quản trị viên được truy cập".

### 2.3 Use case ↔ màn hình

| UC | Tên | Màn hình |
|---|---|---|
| UC1 | Đăng ký | Đăng ký, Email đã được sử dụng |
| UC2 | Đăng nhập, quên mật khẩu | Đăng nhập (và 2 lỗi), Quên mật khẩu, Đã gửi email, Đặt mật khẩu mới, Liên kết hết hạn, Đổi thành công |
| UC3 | Chọn câu hỏi | Ngân hàng câu hỏi (và rỗng), gợi ý ở Tổng quan |
| UC4 | Ghi âm trả lời | Phòng luyện tập 0, 1, 2, 2b, 3 |
| UC5 | Chấm điểm, xem kết quả | Phòng luyện tập 4-8, Kết quả, Sửa transcript |
| UC6 | Nghe nhận xét | Nút "Nghe AI nhận xét" |
| UC7 | Lịch sử, tiến độ | Lịch sử (và rỗng), Tổng quan, Hồ sơ |
| UC8 | Quản lý câu hỏi | Admin › Quản lý câu hỏi và các hộp thoại; Cấu hình chấm điểm; Nhật ký |
| UC9 | Theo dõi hoạt động | Admin › Tổng quan, Chi tiết người dùng, Xuất báo cáo |

---

## 3. Luồng chính

### 3.1 Luyện tập

```
Tổng quan / Ngân hàng câu hỏi ── "Luyện tập" / "Luyện ngay" / "Chọn ngẫu nhiên"
  ▼
[0 Chưa có quyền micro] ── Thử lại ──► [1 Sẵn sàng] ── Bắt đầu ghi âm
  ▼
[2 Đang ghi âm] ── 02:30 ──► [2b Còn 30 giây] ── Dừng, hoặc tự dừng ở 03:00
  ▼
[3 Nghe lại & nộp] ── Ghi âm lại │ Nộp bài chấm điểm
  ▼
[4 Đang chấm điểm]: Tải bản ghi → Chuyển thành văn bản → Phân tích tốc độ, từ đệm → Chấm theo rubric
  ├── Thành công ──► Kết quả ── Luyện lại câu này │ Chọn câu hỏi khác │ Sửa transcript & chấm lại
  ├── [5 Chấm thất bại] ......... Ghi âm lại │ Chấm lại
  ├── [6 Không nhận diện] ....... Ghi âm lại
  ├── [7 Quá ngắn] .............. Ghi âm lại
  └── [8 Bị gián đoạn] .......... Ghi âm lại │ Chấm lại
```

### 3.2 Xác thực

```
Landing ─► Đăng ký ─► Đăng nhập
Đăng nhập ─► sai: "Email hoặc mật khẩu không chính xác"
          ─► sai 5 lần: "Tài khoản đang tạm khoá 15 phút" ─► Đặt lại mật khẩu
          ─► đúng: Tổng quan (ứng viên) hoặc khu quản trị (admin)
Quên mật khẩu ─► Đã gửi email (liên kết 30 phút) ─► Đặt mật khẩu mới ─► Đổi thành công
                                                 └► Liên kết hết hạn ─► Gửi lại
```

### 3.3 Quản trị

```
Câu hỏi:   Danh sách ─► Thêm / Sửa ─► Lưu ─► thông báo "Đã cập nhật ngân hàng câu hỏi"
           ├► Ẩn ─► xác nhận │ Hiện lại ─► xác nhận
           └► Xoá (chỉ câu chưa có lượt luyện) ─► xác nhận xoá vĩnh viễn
Tài khoản: Tổng quan ─► Xem chi tiết ─► Khoá / Mở khoá ─► xác nhận ─► thông báo, ghi Nhật ký
Báo cáo:   Tổng quan ─► Xuất CSV / Excel ─► chọn khoảng, định dạng, nội dung ─► Tải xuống
Đăng xuất: Menu ─► xác nhận ─► Đăng nhập
```

---

## 4. Hệ thống thiết kế

### 4.1 Màu (Variables, bộ `InterviewAI / Màu`, 20 biến)

| Nhóm | Biến | Giá trị | Token trong mã |
|---|---|---|---|
| brand | `primary` | `#3525CD` | `--primary` |
| brand | `primary-alt` | `#4F46E5` | `--primary-auth` |
| brand | `primary-soft` | `#EEF2FF` | `--primary-soft` |
| surface | `tint` | `#EFF4FF` | `--surface-tint` |
| surface | `page` | `#F8F9FF` | `--page-bg` |
| surface | `card` | `#FFFFFF` | `--surface` |
| surface | `neutral` | `#F1F5F9` | `--surface-gray` |
| text | `strong` | `#0B1C30` | `--text-strong` |
| text | `body` | `#464555` | **lệch**: `--text-body` là `#334155` |
| text | `muted` | `#777587` | **lệch**: `--text-muted` là `#64748b` |
| text | `neutral` | `#334155` | trùng giá trị `--text-body` |
| border | `default` | `#E2E7F0` | **lệch nhẹ**: `--border` là `#e2e8f0` |
| border | `strong` | `#C7C4D8` | chưa có |
| status | `success` / `success-soft` | `#047857` / `#ECFDF5` | `--green` / `--green-bg` |
| status | `warning` / `warning-soft` | `#B45309` / `#FFFBEB` | `--amber` / `--amber-bg` |
| status | `danger` / `danger-soft` | `#BE123C` / `#FFF1F2` | **lệch**: `--rose` là `#e11d48`; `--rose-bg` trùng |
| status | `danger-strong` | `#DC2626` | `--red` |

Ngữ nghĩa: chàm = hành động chính và mục đang chọn; xanh lá = tốt, đang hoạt động; hổ phách = cần cải thiện, đã ẩn; đỏ = lỗi, khoá, xoá. Màu luôn đi kèm chữ hoặc biểu tượng.

### 4.2 Chữ (Text styles)

| Nhóm | Cỡ / dòng | Độ đậm |
|---|---|---|
| Heading S | 16 / Auto | Display Bold |
| Body M | 14 / Auto, 14 / 20 | Semi Bold, Medium, Bold |
| Body S | 13 / Auto, 13 / 19 | Regular, Medium, Semi Bold, Bold |
| Caption | 12 / Auto, 12 / 18 | Regular, Medium, Semi Bold |
| Overline | 11 / Auto | Regular, Bold |

Tiêu đề trang (khoảng 30 px, Plus Jakarta Sans đậm) **chưa có text style**. Mã dùng Inter cho nội dung và Plus Jakarta Sans cho tiêu đề.

### 4.3 Lưới và hình khối

- Khung desktop rộng **1280**; nội dung rộng 1184, lề 48.
- Header cao khoảng 64; footer 60.
- Thẻ và hộp thoại bo 12-16; ô nhập và nút bo 8-10; nhãn trạng thái bo tròn.
- Hai cột (chính và phụ) ở Phòng luyện tập, Kết quả, Hồ sơ, Thanh toán; lưới 3 cột ở Ngân hàng câu hỏi; hàng 5 ô số liệu ở Tổng quan ứng viên, 4 ô ở Tổng quan admin.

### 4.4 Component

| Component | Biến thể, thuộc tính | Dùng ở |
|---|---|---|
| `Brand / InterviewAI Logo` | Tone: Tím, Trắng | Header, panel đăng nhập |
| `Ứng viên / Header` | Active: Không, Tổng quan, Ngân hàng, Phòng luyện tập, Lịch sử | Màn ứng viên |
| `Admin / Header` | Mục đang chọn | Màn admin |
| `App / Footer` | Chữ trái, phải | Cả hai khu |
| `Ứng viên / Menu tài khoản`, `Admin / Menu tài khoản` | State: Đóng, Mở | Avatar |
| `Ứng viên / Thông báo` | State: Đóng, Mở. Tiêu đề, "2 mới", "Đánh dấu đã đọc", 4 mục, "Xem lịch sử luyện tập" | Nút chuông |
| `Ngôn ngữ / Bộ chọn` | Ngôn ngữ VI/EN, Mở Có/Không | Landing, màn xác thực |
| `Auth / Side Panel` | Panel trái 640×1024: tiêu đề, mô tả, chỉ số, minh hoạ | Màn xác thực |
| `Question Bank / Card` | Level Dễ, Trung bình, Khó; Question, Type, Meta, Hint; "Tối đa 3 phút", nút Luyện tập | Ngân hàng câu hỏi |
| `Rubric / Criterion Row` | Score 1-5; Name, Weight, Reasoning, Quote, Contribution; STAR breakdown bật/tắt. Thanh 5 nấc: 1-2 đỏ, 3 cam, 4-5 xanh | Kết quả, Landing |
| `Dashboard / Suggested Question`, `Dashboard / Recent Session Row` | | Tổng quan |
| `Pricing / Feature Row` | | Landing |
| `Điều khiển / Dropdown`, `Chip`, `Phân trang`, `Segmented` | Trạng thái, trang hoặc mục đang chọn | Bộ lọc, danh sách |
| `Overlay - Xác nhận đăng xuất` (ứng viên, admin) | Khung 440×250 | Đăng xuất |

Hai frame `Bộ lọc trạng thái` và `Menu hành động` ở trang `component` **không khớp màn hình nào** (xem mục 11).

### 4.5 Trạng thái chung

| Trạng thái | Cách thể hiện |
|---|---|
| Đang tải | Thẻ có các thanh xám giữ chỗ (admin) |
| Rỗng | Thẻ: biểu tượng, tiêu đề, gợi ý, nút hành động |
| Không có kết quả lọc | Như rỗng, nút "Xoá bộ lọc" |
| Lỗi tải | Biểu tượng "!" đỏ, tiêu đề, giải thích, nút "Thử lại" |
| Lỗi trường | Chữ đỏ ngay dưới ô |
| Thành công | Thông báo nền đậm góc trên phải (admin); màn xác nhận riêng (xác thực, thanh toán) |
| Xác nhận | Hộp thoại trên nền mờ; nút huỷ viền, nút chính chàm hoặc đỏ khi phá huỷ |

---

## 5. Nội dung và giọng điệu

- Tiếng Việt, xưng "bạn", khích lệ và cụ thể ("Giữ nhịp thêm 1 phiên hôm nay nhé!").
- Lỗi nói chuyện gì xảy ra và làm gì tiếp.
- Xác nhận nêu đối tượng, hậu quả và cách hoàn tác nếu có.
- Nhãn loại câu hỏi: Hành vi, Tình huống, Kỹ thuật, Giới thiệu. Độ khó: Dễ, Trung bình, Khó.
- Tiêu chí: Độ liên quan, Cấu trúc, Độ cụ thể, Đúng chuyên môn, Trình bày.

Trọng số rubric (`rubric-v1.0`, khớp mã):

| Loại | Liên quan | Cấu trúc | Cụ thể | Chuyên môn | Trình bày | Khung cấu trúc |
|---|---|---|---|---|---|---|
| Hành vi | 20 | 30 | 40 | - | 10 | Tình huống → Nhiệm vụ → Hành động → Kết quả |
| Tình huống | 25 | 25 | 40 | - | 10 | Phân tích → Quyết định → Lý do |
| Kỹ thuật | 15 | 15 | 25 | 35 | 10 | Khái niệm → Giải thích → Ví dụ |
| Giới thiệu | 25 | 30 | 35 | - | 10 | Hiện tại → Quá khứ → Định hướng |

---

## 6. Đặc tả màn hình: khách và ứng viên

Kích thước ghi dạng rộng×cao.

### 6.1 Landing page (1280×6178)

Thứ tự khối theo nội dung: hero "Chinh phục mọi buổi phỏng vấn cùng InterviewAI" (nút *Thử phỏng vấn AI ngay (Miễn phí)*, *Xem ngân hàng câu hỏi*; số liệu 1,240+ câu hỏi, ≈12 giây, 4 loại) · Quy trình 3 bước (Lựa chọn, Mô phỏng, Đánh giá) · Kết quả bạn nhận được (thẻ mẫu 71.3/100) · So sánh với tự luyện (5 tiêu chí) · Bảng giá (Miễn phí 0đ, Pro 149.000đ/tháng, Doanh nghiệp liên hệ; chuyển Theo tháng/Theo năm −20%) · Câu hỏi thường gặp · Kêu gọi đăng ký · Footer 4 cột.
Vị trí chính xác từng khối chưa đối chiếu bằng mắt.

### 6.2 Nhóm xác thực (1280×1024, chia đôi: panel trái, biểu mẫu phải)

| Frame | Nội dung chính |
|---|---|
| Đăng nhập | Email, Mật khẩu, *Quên mật khẩu?*, Ghi nhớ đăng nhập, **Đăng nhập**, Đăng nhập với Google, Đăng ký ngay |
| Đăng nhập: sai thông tin | Banner "Email hoặc mật khẩu không chính xác." |
| Đăng nhập: tạm khoá | "Tài khoản đang tạm khoá 15 phút", giải thích 5 lần sai, *Đặt lại mật khẩu* |
| Đăng nhập (English) | Bản chữ tiếng Anh |
| Đăng ký | Họ và tên, Email, Mật khẩu, Xác nhận, đồng ý điều khoản, **Đăng ký**, Google |
| Đăng ký: email đã dùng | Lỗi dưới ô Email, liên kết *Đăng nhập?* |
| Quên mật khẩu | Email, **Gửi liên kết đặt lại**, *Quay lại đăng nhập* |
| Đã gửi email | Hộp xác nhận, liên kết hết hạn sau 30 phút, *Gửi lại* |
| Đặt mật khẩu mới | 2 ô; độ mạnh và 3 điều kiện (≥ 8 ký tự; chữ hoa và chữ số; ký tự đặc biệt); **Cập nhật mật khẩu** |
| Liên kết hết hạn | Một lần dùng, 30 phút; **Gửi lại liên kết** |
| Đổi mật khẩu thành công | Báo các thiết bị khác đã đăng xuất; **Đăng nhập ngay** |

Tên frame còn mang "TalentSTAR AI (Split Screen)" ở một số màn.

### 6.3 Tổng quan (1280×1022)

- Lời chào theo buổi, chuỗi ngày; nút **+ Bắt đầu phiên luyện mới**.
- Thẻ lớn chàm *Luyện lại để cải thiện điểm* (câu hỏi, điểm lần trước, **Luyện lại câu này**, *hoặc chọn câu khác*) cạnh *Mục tiêu tuần này* (8/10 phiên, 7 ngày).
- 5 ô: Điểm trung bình, Tốc độ nói (lý tưởng 100-170 WPM), Từ đệm/100 từ, Điểm yếu, Gói miễn phí (1/3 lượt, *Nâng cấp Pro*).
- *Đề xuất cho bạn* (3 thẻ, *Luyện ngay*, liên kết Ngân hàng) và *Phiên gần đây* (*Xem tất cả*).

### 6.4 Ngân hàng câu hỏi

| Frame | Nội dung |
|---|---|
| Danh sách (1280×1331) | Breadcrumb, *Chọn ngẫu nhiên*, ô tìm và nút Tìm kiếm, chip ngành (Tất cả, IT, Marketing, Kinh doanh/Bán hàng, Kế toán/Tài chính, Nhân sự, Chăm sóc khách hàng), Vị trí, Độ khó, Loại, *Xóa bộ lọc*, dòng "186 câu hỏi · IT › Backend Developer" kèm ghi chú gồm câu "Chung", sắp xếp, lưới 6 thẻ, phân trang "6 / trang" |
| Không có kết quả (1280×959) | "Không tìm thấy câu hỏi phù hợp", *Xoá bộ lọc*, *Chọn ngẫu nhiên trong ngành* |

### 6.5 Phòng luyện tập (1280×909)

Bố cục chung: breadcrumb *Ngân hàng câu hỏi › Luyện tập*, thẻ câu hỏi, thẻ ghi âm (nhãn trạng thái, tên micro); cột phải: *Gợi ý trả lời*, khung cấu trúc, *Bạn sẽ được chấm theo*, mẹo.

| Frame | Nhãn trạng thái | Nội dung riêng | Hành động |
|---|---|---|---|
| 0 Chưa có quyền micro | Chưa có quyền dùng micro | Hướng dẫn cấp quyền | Thử lại, Huỷ |
| 1 Sẵn sàng | Sẵn sàng ghi âm | Giới hạn 10 giây - 3 phút | **Bắt đầu ghi âm** |
| 2 Đang ghi âm | ● Đang ghi âm | 00:58/03:00, mốc 00:10, 02:30 | **Dừng ghi âm**, Huỷ |
| 2b Còn 30 giây | ● Còn 30 giây | Cảnh báo tự dừng | **Dừng ghi âm**, Huỷ |
| 3 Nghe lại & nộp | ✓ Đã ghi 01:12 | Trình phát; chấm khoảng 15 giây | Ghi âm lại, Huỷ, **Nộp bài chấm điểm** |
| 4 Đang chấm điểm | Đang chấm điểm… | 4 bước tiến trình | Không có |
| 5 Chấm thất bại | Chưa chấm được điểm | "Dịch vụ chấm điểm AI không phản hồi", mã `LLM_TIMEOUT` | Ghi âm lại, Chấm lại |
| 6 Không nhận diện | Chưa chấm được điểm | Mã `STT_ERROR` | Ghi âm lại |
| 7 Quá ngắn | Chưa chấm được điểm | Cần ít nhất 15 từ; mã `ANSWER_TOO_SHORT` | Ghi âm lại |
| 8 Bị gián đoạn | Chưa chấm được điểm | Máy chủ khởi động lại; mã `SERVER_RESTART` | Ghi âm lại, Chấm lại |

### 6.6 Kết quả chấm điểm

**Kết quả (1280×2082)**: vòng điểm 71.3/100 và câu hỏi; Nội dung, Trình bày, Thời lượng; *Luyện lại câu này*, *Chọn câu hỏi khác* · *Nhận xét của AI* với *Nghe AI nhận xét*, Điểm mạnh, Cần cải thiện · *Điểm nội dung theo tiêu chí* (hàng rubric có trích dẫn) · cột phải *Trình bày* (WPM, từ đệm và thang), *Cách tính tổng điểm*, *Thông tin phiên* (thời gian, loại, phiên bản chấm) · *Transcript* tô từ đệm và đoạn được trích, *Sửa transcript & chấm lại* · *Câu trả lời mẫu* kèm ghi chú do AI tạo · miễn trừ.
Công thức hiển thị: mỗi tiêu chí = trọng số × (điểm − 1) / 4.

**Sửa transcript (1280×2103)**: transcript thành ô sửa; **Lưu & chấm lại**, Huỷ; ghi chú không gọi lại nhận dạng giọng nói.

### 6.7 Lịch sử & Tiến độ

**Có dữ liệu (1280×1452)**: *Luyện phiên mới*; biểu đồ điểm theo tuần; *Điểm trung bình theo tiêu chí* và lời khuyên; tìm kiếm và 3 bộ lọc (thời gian, ngành, mức điểm); bảng Câu hỏi, Thời gian, Tổng điểm, Bản ghi âm, *Xem chi tiết*; phân trang.
**Chưa có bài (1280×687)**: "Bạn chưa có phiên luyện tập nào", *Chọn câu hỏi*.

### 6.8 Hồ sơ và Cài đặt

**Hồ sơ (1280×794)**: thẻ người dùng; Họ và tên, Email (khoá); Mục tiêu luyện tập (Ngành, Vị trí); *Lưu thay đổi*; cột phải Tóm tắt luyện tập và gói.
**Cài đặt (1280×1287)**: Ngôn ngữ giao diện (Tiếng Việt, English chỉ giao diện); Đổi mật khẩu (3 ô); Thông báo qua email (2 công tắc); Dữ liệu của bạn (bản ghi tự xoá sau 6 tháng).

### 6.9 Nâng cấp Pro

**Theo tháng / Theo năm (1280×1044)**: 1 Chu kỳ (149.000đ; hoặc 119.000đ/tháng = 1.428.000đ/năm, −20%) · 2 Phương thức (MoMo, VNPay, Thẻ quốc tế) · 3 Hoá đơn (họ tên, email, VAT) · Tóm tắt đơn (mã giảm giá, tổng; năm: 1.788.000đ − 360.000đ).
**Thành công (1280×817)**: gói, số tiền, phương thức, mã giao dịch, ngày gia hạn; *Về Bảng điều khiển*, *Bắt đầu luyện ngay*.

---

## 7. Đặc tả màn hình: quản trị

Trang `admin` có 16 màn gốc và 24 màn bổ sung. Mọi màn gốc gồm `Header`, `Main Content`, `Footer`, `Menu tài khoản`.

### 7.1 Đăng nhập và tài khoản

| Frame | Nội dung |
|---|---|
| Đăng nhập (quản trị viên) | Dùng chung biểu mẫu đăng nhập; "hệ thống chuyển trang theo vai trò"; Google, chọn ngôn ngữ, nút giao diện tối |
| Admin - Tài khoản quản trị (1280×1265) | Ngôn ngữ giao diện; hồ sơ (Họ và tên, Email khoá, đăng nhập gần nhất, *Lưu thay đổi*); Đổi mật khẩu (3 ô, *Cập nhật mật khẩu*); ghi chú tài khoản do nhóm vận hành cấp |
| …- Lỗi họ tên ⊕ | "Họ và tên không được để trống" |
| …- Đã lưu hồ sơ ⊕ | Thông báo thành công |
| …- Lỗi đổi mật khẩu ⊕ | Mật khẩu hiện tại không đúng; xác nhận không khớp |
| …- Đã đổi mật khẩu ⊕ | Thông báo thành công |
| Overlay - Xác nhận đăng xuất (admin) | "Đăng xuất khỏi trang quản trị?", cảnh báo mất thay đổi chưa lưu |
| Admin - 403 Không có quyền ⊕ | Không có header admin; *Về trang ứng viên* |

⊕ = màn bổ sung bằng plugin.

### 7.2 Tổng quan hoạt động (1280×1700)

Khối: chọn khoảng (Hôm nay, Tuần này, Tháng này, Tùy chọn) và **Xuất CSV / Excel** · 4 ô số liệu (Người dùng, Lượt luyện, Điểm TB, Lượt gọi API AI kèm chi phí ước tính) · biểu đồ lượt luyện theo ngày; lượt gọi STT, LLM, TTS · điểm TB theo 5 tiêu chí; phiên chấm lỗi theo mã · bảng Hoạt động người dùng (tìm, lọc trạng thái; Số bài, Điểm TB, Hoạt động gần nhất, Trạng thái; *Xem chi tiết*, *Khoá/Mở khoá*; phân trang) · ghi chú riêng tư.

| Frame | Nội dung |
|---|---|
| Chi tiết người dùng | Ngăn kéo phải: người dùng, trạng thái, vai trò; Số bài, Điểm TB, Tham gia; hoạt động gần nhất; phiên gần đây; **Khoá tài khoản** |
| …(đã khoá) ⊕ | Nhãn "Đã khoá", nút **Mở khoá tài khoản** |
| …(chưa có phiên) ⊕ | 0 bài, điểm "—", khối "Chưa có phiên luyện tập nào" |
| Xuất báo cáo | Khoảng thời gian; CSV hoặc Excel; chọn nội dung (Tổng quan số liệu, Hoạt động người dùng, Lượt gọi AI, Phiên chấm lỗi); *Tải xuống* |
| Xác nhận khoá | "Khoá tài khoản Nguyễn Văn A?", hậu quả và cách mở lại |
| Xác nhận mở khoá ⊕ | Đăng nhập lại được ngay; ghi Nhật ký |
| Đã khoá tài khoản ⊕ | Thông báo thành công |
| Đang tải ⊕, Không có dữ liệu ⊕, Lỗi tải ⊕ | Giữ tiêu đề và bộ chọn khoảng; thay phần dữ liệu |
| Chọn khoảng ngày ⊕ | Popover Từ ngày, Đến ngày, *Áp dụng* |
| Không tìm thấy người dùng ⊕ | Thay bảng bằng trạng thái rỗng, *Xoá bộ lọc* |

### 7.3 Quản lý câu hỏi

Danh sách: số Tổng, Đang hiển thị, Đã ẩn; **+ Thêm câu hỏi**; lọc Tìm kiếm, Ngành, Vị trí, Độ khó, Loại, Trạng thái, *Xoá lọc*; cột Nội dung, Ngành·Vị trí, Loại, Độ khó, Trạng thái, Lượt luyện, Thao tác (*Sửa*; *Ẩn* hoặc *Hiện lại*; *Xoá* khi 0 lượt); 20 dòng mỗi trang; ghi chú quy tắc ẩn/xoá và nhật ký.

| Frame | Nội dung |
|---|---|
| Thêm câu hỏi | Nội dung*, Ngành*, Vị trí*, Độ khó*, Loại*, dòng trọng số, Gợi ý trả lời, Đáp án tham chiếu* (câu Kỹ thuật), Trạng thái Hiển thị/Ẩn; *Lưu câu hỏi* |
| Sửa câu hỏi | Ghi số phiên đã dùng; *Lưu thay đổi* |
| Lỗi trùng câu hỏi | Lỗi dưới ô Nội dung, nêu vị trí bị trùng |
| Xác nhận ẩn | Số phiên đã dùng, hiện lại được |
| Xác nhận xoá | "Xoá vĩnh viễn câu hỏi?", không hoàn tác |
| Đã lưu | Thông báo "Đã cập nhật ngân hàng câu hỏi" |
| Đang tải ⊕, Không có kết quả ⊕, Lỗi tải ⊕ | Giữ tiêu đề và bộ lọc |
| Thiếu trường bắt buộc ⊕ | Lỗi dưới Nội dung và Đáp án tham chiếu |
| Xác nhận hiện lại ⊕, Xác nhận bỏ thay đổi ⊕ | Hộp thoại xác nhận |

### 7.4 Nhật ký thao tác (chỉ xem)

Lọc: Tìm kiếm, Hành động, Quản trị viên, Thời gian (30 ngày qua). Cột: Thời gian, Quản trị viên, Hành động, Đối tượng, Chi tiết. Hành động: Thêm, Sửa, Ẩn, Đổi trạng thái, Xoá câu hỏi.
Màn ⊕: *Thao tác tài khoản* (thêm Khoá, Mở khoá), *Không có kết quả*, *Lỗi tải*.

### 7.5 Cấu hình chấm điểm (chỉ xem)

Banner: muốn đổi trọng số phải cập nhật cấu hình và tăng phiên bản; kết quả cũ giữ nguyên. Nội dung: trọng số theo loại; thang WPM (100-170 = 5; 80-99, 171-190 = 4; 60-79, 191-210 = 3; 40-59, 211-240 = 2; còn lại 1); từ đệm trên 100 từ (≤2, ≤4, ≤6, ≤9, >9 tương ứng 5 đến 1); danh sách `filler-vi-v1` và từ không tính (thì, là, mà); quy tắc đặc biệt; phiên bản đang dùng.
Màn ⊕: *Lỗi tải*.

---

## 8. Đáp ứng và khả năng truy cập

Figma **chưa có** frame di động hoặc tablet. Trong mã: lưới 2 cột xếp 1 cột dưới khoảng 1000 px; lưới thẻ 3→2→1; bảng admin thành thẻ dưới 600 px.

Đã có trong mã: landmark và `aria-label`; menu đóng bằng Esc; `role="alert"`/`status`; lỗi gắn `aria-describedby`; hộp thoại giữ focus và khoá cuộn nền (PR #23); màu không là tín hiệu duy nhất.
Cần rà: tương phản của chữ phụ, vì giá trị trong Figma khác mã.

---

## 9. Hiện trạng triển khai so với Figma

| Mức | Màn |
|---|---|
| Có route và trang | Landing, nhóm xác thực, Tổng quan, Ngân hàng, Phòng luyện tập, Kết quả, Lịch sử, Hồ sơ, Cài đặt, Nâng cấp (mức khớp từng màn **chưa đo**) |
| Đã làm theo Figma (16/12/2026) | Toàn bộ khu admin: Tổng quan (số liệu, biểu đồ theo ngày, lượt gọi AI, điểm theo tiêu chí, phiên lỗi, Hoạt động người dùng, Chi tiết người dùng, khoá/mở khoá), Quản lý câu hỏi (chip đếm, 6 bộ lọc, Lượt luyện, Ẩn / Xoá vĩnh viễn / Hiện lại, form có Trạng thái, toast "Đã lưu"), Nhật ký thao tác, Cấu hình chấm điểm, Tài khoản quản trị, xác nhận đăng xuất, 403 |
| Khác Figma có chủ đích | Xuất báo cáo là nút "Xuất CSV" theo khoảng đang chọn, không có hộp thoại chọn nội dung và Excel (M8); "Phiên chấm lỗi" dùng mã thật của backend (M2); ngưỡng WPM ở Cấu hình chấm điểm lấy từ mã (140-230 cho 5 điểm), không phải 100-170 như frame; menu hành động "Nhân bản", "Xem lịch sử can thiệp" và trạng thái "Chờ duyệt" (F1) không làm |
| Giới hạn đã biết | Thanh toán chưa có cổng; Figma chưa có frame di động cho admin, bố cục 390px lấy theo mã |

---

## 10. Quyết định thiết kế

| # | Quyết định | Lý do suy ra |
|---|---|---|
| D1 | Tổng điểm do hệ thống tính từ điểm 1-5 và trọng số | Lặp lại được, giải thích được |
| D2 | Trình bày tách riêng, tính bằng số đo | Không phụ thuộc AI |
| D3 | Điểm từ 3 trở lên phải có trích dẫn | Chống chấm tuỳ tiện |
| D4 | Sửa transcript rồi chấm lại | Nhận dạng giọng nói có thể sai |
| D5 | Hiện trọng số trước khi ghi âm | Giảm lo lắng |
| D6 | Câu đã có lượt luyện chỉ ẩn | Giữ lịch sử |
| D7 | Cấu hình chấm chỉ xem | Truy vết theo phiên bản rubric |
| D8 | Khu quản trị có header, footer riêng | Tránh nhầm ngữ cảnh |

---

## 11. Điểm chưa khớp cần xử lý

### 11.1 Trong Figma

| # | Vấn đề | Đề xuất |
|---|---|---|
| F1 | Frame `Bộ lọc trạng thái` (có "Chờ duyệt") và `Menu hành động` ("Sửa tiêu chí STAR", "Nhân bản", "Xem lịch sử can thiệp") không có trong màn nào hay yêu cầu nào | Xoá, hoặc bổ sung yêu cầu |
| F2 | Một số component trùng tên ở cả trang `ứng viên` và `component` | Chốt một bản gốc |
| F3 | Tên frame còn "TalentSTAR AI" | Đổi thành InterviewAI |
| F4 | Lịch sử và Phiên gần đây ghi năm 2025, màn khác ghi 2026 | Thống nhất dữ liệu mẫu |
| F5 | Điều kiện mật khẩu khác nhau giữa Đặt lại (có ký tự đặc biệt) và Cài đặt; SRS chỉ bắt buộc ≥ 8 | Chốt một chính sách |
| F6 | Admin khoá tài khoản nói "liên hệ quản trị viên", nhưng đăng nhập ứng viên chỉ có màn khoá 15 phút | Thêm frame "bị quản trị viên khoá" |
| F7 | Phần mới trong 24 màn ⊕ dùng mã màu cứng, biểu tượng đơn giản, chưa gắn Variables và Text styles | Gắn lại trước khi bàn giao |
| F8 | Tiêu đề lớn chưa có text style | Bổ sung Heading M, L |

### 11.2 Figma với mã và tài liệu

| # | Figma | Mã hoặc tài liệu | Cần chốt |
|---|---|---|---|
| M1 | Màu `body`, `muted`, `danger`, `border` | Giá trị khác trong `index.css` (mục 4.1) | Bên nào là chuẩn |
| M2 | Mã lỗi `LLM_TIMEOUT` | Backend dùng `LLM_ERROR`, `INVALID_RESULT`, `PROCESSING_TIMEOUT`, `INTERNAL_ERROR` | Mã đã dùng mã backend; còn sửa frame Figma |
| M3 | Không có frame hết lượt hoặc quá số phiên đang chấm | Backend trả `DAILY_LIMIT_EXCEEDED`, `TOO_MANY_PROCESSING` | Thêm frame |
| M4 | Gói miễn phí 3 lượt mỗi tháng | Backend giới hạn 20 lượt mỗi ngày | Chốt quy tắc |
| M5 | Khoá, mở khoá bởi admin | Đã có API `PATCH /admin/users/{id}/status` và giao diện | Xong |
| M6 | Nhật ký có cột "Chi tiết" và hành động tài khoản | Đã có `audit_logs.detail` (V7) và `entity_label` (V8), API `GET /admin/audit-logs` | Xong |
| M7 | Cấu hình chỉ xem | Đã chốt chỉ xem (16/12/2026); UC8 cần sửa câu "admin cấu hình tiêu chí" | Sửa đặc tả |
| M8 | Xuất báo cáo chọn nội dung, có Excel | Đã chốt chỉ CSV theo khoảng ngày (16/12/2026) | Sửa frame Figma |
| M9 | Bản ghi âm tự xoá sau 6 tháng | Chưa xác minh có cơ chế xoá | Kiểm tra trước khi công bố |
| M10 | Landing ghi "Bảo mật ISO/IEC 27001" | Dự án đồ án; không thấy căn cứ chứng nhận | Gỡ nếu không có chứng nhận |
| M11 | Màn "Rubric" ghi `rubric-v1.0` | Tài liệu rubric đã là v1.1, prompt chấm còn v1.0 | Cập nhật khi đổi prompt |
| M12 | Không có frame sảnh `/practice` và 404 | Mã có | Bổ sung frame |

---

## 12. Câu hỏi cần tác giả trả lời

1. Hệ thống tham khảo nào đã dùng khi thiết kế (báo cáo khảo sát ở `docs/business/2. Báo cáo khảo sat hệ thống.docx`)?
2. ~~Các màn admin chưa có trong mã thuộc phạm vi đồ án hay là thiết kế mở rộng?~~ Đã trả lời 16/12/2026: làm theo Figma, đã hiện thực (mục 9).
3. Mức hỗ trợ di động mục tiêu?
4. Tiếng Anh và giao diện tối có nằm trong lộ trình?
