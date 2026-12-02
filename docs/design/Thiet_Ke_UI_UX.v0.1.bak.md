# Tài liệu thiết kế UI/UX — InterviewAI (Luyện phỏng vấn AI bằng giọng nói)

> **Trạng thái:** bản viết lại (reverse-engineered) từ giao diện đã xây dựng, v0.1.
> **Nguồn đối chiếu:** mã nguồn `frontend/src` (route, layout, component, token CSS, chuỗi hiển thị), ảnh chụp màn hình trong `pics/ứng viên` và `pics/admin`, đặc tả use case `docs/business/Dac_Ta_Use_Case.docx`, rubric `docs/business/Rubric_Cham_Diem.md`.
> **Lưu ý trung thực:** tài liệu thiết kế gốc không được lưu lại, nên mục "lý do thiết kế" là suy ra từ giao diện và use case, **không phải ghi chép lại quyết định lúc đó**. Những chỗ cần tác giả xác nhận được đánh dấu `[CẦN XÁC NHẬN]`.

---

## 1. Tổng quan

### 1.1 Mục tiêu sản phẩm

Web app cho ứng viên **luyện phỏng vấn bằng giọng nói tiếng Việt**: chọn câu hỏi theo ngành/vị trí → ghi âm trả lời → AI chấm theo rubric (kèm trích dẫn, tốc độ nói, từ đệm) → xem lịch sử & tiến độ. Quản trị viên quản lý ngân hàng câu hỏi và theo dõi số liệu sử dụng.

### 1.2 Người dùng (persona)

| Vai trò | Mục tiêu | Ngữ cảnh dùng | Hệ quả thiết kế |
|---|---|---|---|
| **Ứng viên** (người tìm việc, sinh viên mới ra trường) | Biết câu trả lời yếu ở đâu và sửa được ngay | Laptop, có micro, thường luyện buổi tối; có thể hồi hộp, ngại bị phán xét | Chỉ một hành động chính mỗi màn; giải thích điểm minh bạch; giọng điệu khích lệ, không phán xét |
| **Quản trị viên** | Giữ chất lượng ngân hàng câu hỏi, theo dõi chi phí AI | Desktop, làm việc theo lô | Bảng dữ liệu mật độ cao, lọc nhanh, xác nhận trước thao tác không hoàn tác |

### 1.3 Nguyên tắc thiết kế (rút ra từ giao diện)

1. **Một việc chính mỗi màn hình.** Nút chính (màu chàm đặc) chỉ xuất hiện một lần trong vùng nhìn đầu tiên: *Bắt đầu phiên luyện mới*, *Luyện tập*, *Nộp bài chấm điểm*, *Luyện lại câu này*.
2. **Minh bạch cách chấm.** Mọi điểm đều đi kèm trọng số, lý do, trích dẫn nguyên văn và công thức tổng (`Cách tính tổng điểm`). Người dùng không phải tin vào "hộp đen".
3. **Báo trước, đừng bất ngờ.** Trước khi ghi âm đã nói rõ giới hạn 10 giây – 3 phút, mốc nhắc 30 giây cuối, và bảng trọng số "Bạn sẽ được chấm theo".
4. **Lỗi luôn có đường thoát.** Mỗi trạng thái lỗi (chấm thất bại, hết lượt, link hết hạn…) có thông điệp tiếng Việt dễ hiểu và nút hành động kế tiếp (Gửi chấm lại, Ghi âm lại, Yêu cầu link mới).
5. **Trung thực về giới hạn.** Chỗ chưa có backend (thông báo, đổi mật khẩu khi đã đăng nhập, thanh toán, tiếng Anh) vẫn giữ vị trí theo thiết kế nhưng nói rõ "chưa hỗ trợ" thay vì giả vờ chạy.
6. **Có disclaimer AI.** "Kết quả do AI tạo ra, chỉ dùng để hỗ trợ luyện tập, không phải đánh giá tuyển dụng chính thức."

### 1.4 Hệ thống tham khảo

`[CẦN XÁC NHẬN]` — Tác giả cho biết thiết kế dựa trên các hệ thống luyện phỏng vấn tương tự. Báo cáo khảo sát nằm ở `docs/business/2. Báo cáo khảo sat hệ thống.docx`; hãy điền bảng dưới đây bằng tên hệ thống thật đã khảo sát. Phần "Điều học được" là gợi ý suy ra từ giao diện, sửa lại nếu không đúng ý bạn.

| Hệ thống tham khảo | Điểm học được | Thể hiện ở đâu trong giao diện |
|---|---|---|
| _(điền tên)_ | Phòng ghi âm tối giản: nút mic lớn, đồng hồ, sóng âm | §6.4 Phòng luyện tập |
| _(điền tên)_ | Điểm theo tiêu chí + trích dẫn câu nói của người dùng | §6.5 Kết quả chấm điểm |
| _(điền tên)_ | Dashboard: chuỗi ngày, mục tiêu tuần, gợi ý câu tiếp theo | §6.2 Tổng quan |
| _(điền tên)_ | Trang giá 3 gói, thanh toán 3 bước | §6.1, §6.9 |

---

## 2. Kiến trúc thông tin

### 2.1 Sơ đồ trang (sitemap)

```
Khách (chưa đăng nhập)
├── /                      Landing page
├── /login                 Đăng nhập
├── /register              Đăng ký
├── /forgot-password       Quên mật khẩu
└── /reset-password        Đặt mật khẩu mới (từ link email, cả khi đã đăng nhập)

Ứng viên (RequireAuth + AppLayout)
├── /dashboard             Tổng quan
├── /questions             Ngân hàng câu hỏi
├── /practice              Phòng luyện tập – sảnh chọn câu (chưa có phiên)
│   └── /practice/:id      Phòng luyện tập – ghi âm
│       └── /results/:id   Kết quả chấm điểm (+ chế độ Sửa transcript)
├── /history               Lịch sử & Tiến độ
├── /profile               Hồ sơ cá nhân
├── /settings              Cài đặt tài khoản
└── /upgrade               Nâng cấp Pro
    └── /upgrade/success   Thanh toán thành công

Quản trị (RequireAdmin + AdminLayout)
├── /admin → /admin/questions   Quản lý câu hỏi
└── /admin/analytics            Thống kê hoạt động

*                          404
```

### 2.2 Điều hướng

| Khu vực | Thanh điều hướng chính | Menu tài khoản (avatar) |
|---|---|---|
| Ứng viên | Tổng quan · Ngân hàng câu hỏi · Phòng luyện tập · Lịch sử & Tiến độ; chuông thông báo | Hồ sơ cá nhân · Cài đặt tài khoản · Nâng cấp Pro · (Khu quản trị — chỉ ADMIN) · Đăng xuất |
| Quản trị | Quản lý câu hỏi · Thống kê; huy hiệu **QUẢN TRỊ** cạnh logo | Về trang ứng viên · Đăng xuất |

Quy tắc:
- Mục **Phòng luyện tập** sáng cả khi đang ở `/results/*` vì kết quả là bước cuối của luồng luyện tập.
- Breadcrumb ở mọi màn con (`Phòng luyện tập › Kết quả chấm điểm › Sửa transcript`).
- Khách đã đăng nhập vào `/login`, `/register` bị chuyển về dashboard (`GuestOnly`); người không phải ADMIN vào `/admin/*` bị chặn (`RequireAdmin`).
- Chuyển trang luôn cuộn về đầu trang.

### 2.3 Ánh xạ Use case ↔ Màn hình

| UC | Tên | Màn hình |
|---|---|---|
| UC1 | Đăng ký | Đăng ký |
| UC2 | Đăng nhập / Quên mật khẩu | Đăng nhập, Quên mật khẩu, Đặt mật khẩu mới |
| UC3 | Chọn câu hỏi | Ngân hàng câu hỏi, Sảnh phòng luyện tập, thẻ gợi ý ở Tổng quan |
| UC4 | Ghi âm trả lời | Phòng luyện tập (3 trạng thái) |
| UC5 | Chấm điểm & xem kết quả | Kết quả chấm điểm, Sửa transcript & chấm lại |
| UC6 | Nghe nhận xét bằng giọng nói | Nút "Nghe AI nhận xét" trong thẻ Nhận xét của AI |
| UC7 | Xem lịch sử & tiến độ | Lịch sử & Tiến độ, Tổng quan (KPI), Hồ sơ (tóm tắt) |
| UC8 | Quản lý câu hỏi | Admin › Quản lý câu hỏi (+ modal thêm/sửa/xoá/ẩn) |
| UC9 | Thống kê | Admin › Thống kê hoạt động, xuất CSV |

---

## 3. Luồng người dùng chính

### 3.1 Luồng luyện tập (luồng cốt lõi)

```
Tổng quan / Ngân hàng câu hỏi
      │  bấm "Luyện tập" / "Luyện ngay" / "Chọn ngẫu nhiên"
      ▼
Tạo phiên (POST practice-sessions) ──► /practice/:id
      │
      ▼  [Sẵn sàng] ── bấm mic, cho phép micro
[Đang ghi âm] ── Dừng (hoặc tự dừng ở 03:00)
      ▼
[Nghe lại & nộp] ── Ghi âm lại ◄─┐
      │ Nộp bài (≥ 10 giây)       │ nếu < 10 giây: khoá nút nộp
      ▼
Tải lên → Gửi chấm (nút hiện "Đang tải bản thu…" → "Đang gửi chấm điểm…")
      ▼
/results/:id  ── processing (~15 giây, đếm giây đã chờ)
      ├── scored   → Kết quả đầy đủ ── Luyện lại câu này │ Chọn câu khác │ Sửa transcript & chấm lại
      └── failed   → Thông báo theo mã lỗi ── Gửi chấm lại │ Ghi âm lại
```

Nhánh phụ:
- Phiên đã `PROCESSING/SCORED` mà mở lại `/practice/:id` → tự chuyển sang `/results/:id`.
- Phiên `UPLOADED/FAILED` → hiện nút "Chấm điểm bản đã nộp" để khỏi ghi âm lại.
- `ANSWER_TOO_SHORT` (< 15 từ): **không** có nút gửi chấm lại, chỉ có Ghi âm lại (vì chấm lại vẫn lỗi).

### 3.2 Luồng xác thực

```
Landing ─► Đăng ký ─► (thành công) ─► Đăng nhập kèm banner xanh "Đăng ký thành công"
Đăng nhập ─► sai thông tin: banner đỏ │ khoá 15 phút: banner vàng │ đúng: Tổng quan
Quên mật khẩu ─► nhập email ─► màn "Đã gửi email" ─► link email ─► Đặt mật khẩu mới
                                         ├─ hợp lệ  ─► "Đổi mật khẩu thành công" ─► Đăng nhập
                                         └─ hết hạn ─► "Liên kết hết hạn" ─► Quên mật khẩu
```

### 3.3 Luồng quản trị

```
Admin › Quản lý câu hỏi ─► Thêm / Sửa (modal) ─► Lưu ─► banner "Đã lưu"
                       ├─► Ẩn / Hiện ─► xác nhận ─► đổi trạng thái
                       └─► Xoá ─► xác nhận ─► (nếu đã có lượt luyện: gợi ý chuyển sang Ẩn)
Admin › Thống kê ─► chọn khoảng ngày ─► số liệu ─► Xuất CSV
```

---

## 4. Hệ thống thiết kế (Design System)

Token nằm trong `frontend/src/index.css`; theo ghi chú trong code, giá trị đo từ Figma "InterviewAI-MockupV1".

### 4.1 Màu sắc

| Nhóm | Token | Giá trị | Dùng cho |
|---|---|---|---|
| Thương hiệu | `--primary` | `#3525cd` | Nút chính, link, mục nav đang chọn |
| | `--primary-hover` | `#2a1cb0` | Hover nút chính |
| | `--primary-auth` | `#4f46e5` | Nút/hero ở nhóm màn xác thực |
| | `--primary-soft` / `-softer` / `-muted` | `#eef2ff` / `#f5f7ff` / `#c3c0ff` | Nền chip, nền nút `soft`, viền nhẹ |
| Chữ | `--text-strong` | `#0b1c30` | Tiêu đề |
| | `--text` / `--text-body` | `#1e293b` / `#334155` | Nội dung |
| | `--text-muted` / `--text-subtle` | `#64748b` / `#94a3b8` | Chú thích, placeholder |
| Nền | `--page-bg` | `#f8f9ff` | Nền trang (hơi ngả xanh để thẻ trắng nổi lên) |
| | `--surface` | `#ffffff` | Thẻ |
| | `--surface-gray` / `--surface-tint` | `#f1f5f9` / `#eff4ff` | Vùng nền phụ |
| Viền | `--border` / `--border-soft` | `#e2e8f0` / `#edf0f6` | Viền thẻ, ngăn dòng |
| Tích cực | `--green` / `-strong` / `-bar` | `#047857` / `#059669` / `#10b981` | Điểm tốt, "Sẵn sàng", thanh tiến độ |
| | `--green-bg` / `-border` | `#ecfdf5` / `#a7f3d0` | Nền khối Điểm mạnh |
| Cảnh báo | `--amber` / `-bar` / `-bg` / `-border` | `#b45309` / `#f59e0b` / `#fffbeb` / `#fde68a` | Cần cải thiện, gói miễn phí, cảnh báo |
| Lỗi | `--red`, `--rose` / `-bg` / `-border` | `#dc2626`, `#e11d48` / `#fff1f2` / `#fecdd3` | Lỗi, đang ghi âm, nút Dừng/Xoá |

**Quy ước ngữ nghĩa màu điểm:** xanh lá = tốt (≥ 80), vàng cam = cần cải thiện (60–79), đỏ = chưa đạt (< 60). Không dùng màu làm tín hiệu duy nhất — luôn đi kèm nhãn chữ ("Xuất sắc", "Rất tốt", "Cần cải thiện") hoặc icon.

### 4.2 Chữ

| Vai trò | Font | Cỡ / dòng | Đậm |
|---|---|---|---|
| Tiêu đề trang (`page-title`) | Plus Jakarta Sans | 30/38 (mobile 24/32), letter-spacing −0.02em | 700 |
| Tiêu đề khối (`section-title`) | Plus Jakarta Sans | 18/26 | 700 |
| Nội dung | Inter | 14/1.5 (nền), 15 cho `page-sub` | 400–600 |
| Số liệu lớn (KPI, điểm) | Plus Jakarta Sans | lớn, kèm đơn vị nhỏ (`/ 100`, `WPM`) | 700 |

Quy ước nhãn: chữ HOA nhỏ cho "eyebrow" và tag (`BẮT ĐẦU NGAY`, `THANG 1–5 / TIÊU CHÍ`).

### 4.3 Khoảng cách, bo góc, đổ bóng, lưới

- Bo góc: 8 px (`sm`), 12 px (mặc định), 16 px (`lg`); chip/pill bo tròn hoàn toàn.
- Đổ bóng: thẻ gần như phẳng (`0 1px 2px` 4%); chỉ popup/menu mới dùng `--shadow-pop`.
- Container rộng tối đa 1184 px (+ lề 96 px), căn giữa.
- Bố cục điển hình: **lưới 2 cột** (cột chính ~2/3 + cột phụ ~1/3) ở Phòng luyện tập, Kết quả, Hồ sơ, Thanh toán; **lưới thẻ 3 cột** ở Ngân hàng câu hỏi, Đề xuất; **hàng KPI 5 ô** ở Tổng quan.

### 4.4 Component dùng chung

| Component | File | Mô tả & quy tắc |
|---|---|---|
| Nút `btn-primary` / `outline` / `soft` / `danger` / `ghost`, cỡ `lg`/`sm`/`block` | `index.css` | Primary = hành động chính (1/màn); outline = phụ; soft = hành động AI (Nghe nhận xét, Chấm bản đã nộp); danger = Dừng ghi âm, Xoá |
| `pill` (`indigo`/`gray`/`green`/`amber`/`red`, `pill-dot`) | `index.css` | Nhãn trạng thái/loại câu hỏi/độ khó; `pill-dot` cho trạng thái "đang" |
| Thẻ `card` | `index.css` | Nền trắng, viền `--border`, bo 12–16 |
| `input` / `select` / `field` + `label`, `hint`, `field-error` | `index.css` | Nhãn trên ô; lỗi hiện ngay dưới ô, viền đỏ `input-error` |
| `alert` (`warn` / `success` / `info`) | `index.css` | `role="alert"` cho lỗi, `role="status"` cho thông tin |
| `meter` | `index.css` | Thanh tiến độ/trọng số |
| `spinner` | `index.css` | Trạng thái đang chấm |
| `Breadcrumb` | `components/Breadcrumb.jsx` | Đường dẫn ở đầu mọi màn con |
| `Modal`, `ConfirmDialog` | `components/` | Biểu mẫu thêm/sửa; xác nhận thao tác phá huỷ |
| `Pagination` | `components/Pagination.jsx` | Có dòng tóm tắt "Hiển thị 1–6 trên N" |
| `QuestionPills` | `components/QuestionPills.jsx` | Cụm chip `Ngành · Vị trí`, loại, độ khó |
| `RecordingPlayer` | `components/RecordingPlayer.jsx` | Nghe lại bản ghi kèm sóng âm |
| `DashboardWidgets` | `components/` | `SuggestionGrid` (thẻ gợi ý), `RecentSessions` |
| `AuthForm` | `components/AuthForm.jsx` | `AuthCard`, `TextField` (icon, hiện/ẩn mật khẩu), `Checkbox`, `FormAlert`, `SuccessPanel`, nút Google (vô hiệu) |
| `Avatar`, `Logo`, `Icon` | `components/` | Avatar chữ cái đầu; bộ icon nét 1.8–2.4 px |

### 4.5 Trạng thái (áp dụng cho mọi danh sách/khối dữ liệu)

| Trạng thái | Cách hiển thị | Ví dụ |
|---|---|---|
| Đang tải | Dòng chữ mờ "Đang tải…" trong chính khối; lưới giữ nguyên và làm mờ khi đổi bộ lọc (`gridLoading`) | Danh sách câu hỏi |
| Rỗng | Thẻ có emoji lớn + tiêu đề + gợi ý + nút hành động | "Bạn chưa có phiên luyện tập nào" → *Chọn câu hỏi* |
| Không có kết quả lọc | Như rỗng nhưng có nút *Xoá bộ lọc* | "Không tìm thấy câu hỏi phù hợp" |
| Lỗi tải | `alert` đỏ có lý do và liên kết quay lại/Thử lại | "Không tải được kết quả… Thử lại" |
| Đang xử lý | Nút đổi chữ + vô hiệu ("Đang tạo phiên…") | Bắt đầu luyện tập |
| Thành công | Banner xanh hoặc màn `SuccessPanel` | Đăng ký, đổi mật khẩu |

---

## 5. Hướng dẫn nội dung (Content/Tone)

- Tiếng Việt, xưng "bạn", giọng khích lệ nhưng cụ thể ("Giữ nhịp thêm 1 phiên hôm nay nhé!").
- Lời chào theo giờ: sáng (< 11h), trưa (< 13h), chiều (< 18h), tối.
- Thông báo lỗi nói **chuyện gì đã xảy ra + làm gì tiếp**; không lộ mã kỹ thuật (mã lỗi lạ dùng câu chung "Phiên chấm điểm không thành công…").
- Nhãn loại câu hỏi ngắn trên thẻ/chip (Hành vi, Tình huống, Kỹ thuật, Giới thiệu), đầy đủ kèm tiếng Anh trong biểu mẫu admin.
- Ngành/vị trí lấy nguyên văn từ danh mục `taxonomy-v1.0` (6 ngành; mỗi ngành có vị trí "Chung").
- Ngày giờ theo `dd/mm/yyyy`, thời lượng `mm:ss`, tiền `149.000đ`.

---

## 6. Đặc tả từng màn hình

Quy ước mỗi mục: **Mục đích → Bố cục → Thành phần & hành vi → Trạng thái → Ghi chú thiết kế**. Ảnh tham chiếu trong `pics/`.

### 6.1 Landing page (`/`)

*Ảnh: `Landing page.png`*

- **Mục đích:** thuyết phục khách đăng ký; giải thích cách chấm để tạo niềm tin.
- **Bố cục (cuộn dọc):** Header (Ngân hàng câu hỏi · Luyện tập phỏng vấn · Bảng giá, Đăng nhập/Đăng ký) → **Hero** ("Chinh phục mọi buổi phỏng vấn cùng InterviewAI", badge "100% TIẾNG VIỆT") → **3 bước** (`#steps`: Lựa chọn → Mô phỏng → Đánh giá) → **Bảng so sánh** InterviewAI với luyện tập truyền thống (chấm điểm có căn cứ, phân tích WPM/từ đệm, sẵn sàng 24/7, không ngượng) → **Minh hoạ kết quả** (mẫu thẻ điểm Độ liên quan / Cấu trúc STAR / Độ cụ thể kèm trích dẫn) + 4 điểm nổi bật → **Bảng giá** (`#pricing`: Miễn phí · Pro "PHỔ BIẾN NHẤT" · Doanh nghiệp & Trường học "Liên hệ") → **FAQ** (`#faq`, 4 câu: miễn phí không, chấm thế nào, tiêu chí nào, bảo mật) → **CTA cuối** → Footer.
- **Ghi chú:** FAQ trả lời thẳng các lo ngại lớn (độ tin cậy chấm điểm, riêng tư dữ liệu: bản ghi xoá sau 6 tháng). Gói Doanh nghiệp chỉ có nút liên hệ vì chưa nằm trong phạm vi.

### 6.2 Tổng quan (`/dashboard`)

*Ảnh: `Tổng quan.png` — UC7*

- **Mục đích:** trả lời "hôm nay tôi nên luyện gì?" và "tôi đang tiến bộ không?".
- **Bố cục:**

```
┌ Chào buổi tối, <Tên> 👋 ─ lời nhắc chuỗi ngày ─────── [+ Bắt đầu phiên luyện mới] ┐
├─────────────────────────────────────────────┬────────────────────────────────────┤
│ HERO chàm: LUYỆN LẠI ĐỂ CẢI THIỆN ĐIỂM      │ Mục tiêu tuần này     8 / 10 phiên │
│ <câu có điểm thấp nhất>                      │ ▓▓▓▓▓▓▓▓░░  ● ● ○ ● ● ○ ○          │
│ [Luyện lại câu này →]  hoặc chọn câu khác    │ T2 T3 T4 T5 T6 T7 CN               │
├──────────┬──────────┬──────────┬────────────┬──────────────┤  (5 KPI)
│Điểm TB   │Tốc độ nói│Từ đệm/100│Điểm yếu    │Gói miễn phí  │
├──────────┴──────────┴──────────┴────────────┴──────────────┤
│ Đề xuất cho bạn (3 thẻ)                  │ Phiên gần đây (3 dòng + điểm)           │
└──────────────────────────────────────────┴─────────────────────────────────────────┘
```

- **Hành vi:**
  - Hero là câu có `totalScore` thấp nhất trong các phiên gần đây (ý tưởng: luyện lại điểm yếu). Chưa có phiên → hero chuyển thành "BẮT ĐẦU NGAY / Chọn câu hỏi".
  - KPI: điểm TB (↑/↓ so với trước, xanh/cam), WPM (so với dải lý tưởng 100–170), từ đệm/100 từ, tiêu chí yếu nhất kèm lời khuyên 1 dòng, lượt còn lại của gói miễn phí (3/tháng) + liên kết *Nâng cấp Pro*.
  - Đề xuất: lọc theo mục tiêu đã lưu ở Hồ sơ, nếu chưa có thì theo lần luyện gần nhất; loại các câu đã làm.
  - Mục tiêu tuần: 10 phiên/tuần, 7 chấm ngày T2–CN.
- **Trạng thái:** chưa có dữ liệu → hiện `--`; tải → "Đang tải…".
- **Ghi chú thiết kế:** nền chàm của hero là điểm nhấn duy nhất của trang để định hướng hành động; ô gói miễn phí nền vàng nhạt để gợi nâng cấp nhưng không gây áp lực.

### 6.3 Ngân hàng câu hỏi (`/questions`)

*Ảnh: `Ngân hàng câu hỏi.png`, `… - Không có kết quả.png` — UC3*

- **Bố cục:** Breadcrumb → Tiêu đề + nút **🎲 Chọn ngẫu nhiên** → **Thẻ bộ lọc** → dòng đếm kết quả + Sắp xếp → **lưới thẻ 3 cột (6 thẻ/trang)** → phân trang.
- **Bộ lọc:** ô tìm từ khoá (+ nút Tìm kiếm); chip **Ngành nghề** (Tất cả + 6 ngành); select **Vị trí** (khoá cho đến khi chọn ngành, tooltip "Chọn ngành nghề trước"; đổi ngành thì reset vị trí), **Độ khó**, **Loại câu hỏi**; liên kết *Xoá bộ lọc* (vô hiệu khi chưa lọc).
- **Thẻ câu hỏi:** pill loại (xám) + pill độ khó (xanh/chàm/đỏ cho Dễ/TB/Khó) → nội dung câu → `Ngành · Vị trí` → gợi ý trả lời → chân thẻ: ⏱ "Tối đa 3 phút" + **[Luyện tập]**.
- **Hành vi:** bộ lọc và trang nằm trong URL (`?industry=&position=&level=&questionType=&keyword=&page=`) để chia sẻ/Back-Forward đúng. Chọn vị trí cụ thể sẽ gồm cả câu "Chung" của ngành (nói rõ ở dòng phụ đề). *Chọn ngẫu nhiên* tôn trọng bộ lọc hiện tại (UC3 luồng 5a).
- **Trạng thái:** rỗng → "Không tìm thấy câu hỏi phù hợp" + *Xoá bộ lọc* / *Chọn ngẫu nhiên trong ngành*; ô Sắp xếp hiện chỉ có "Mới nhất" (API chưa có sắp xếp).

### 6.4 Phòng luyện tập

*Ảnh: `Phòng luyện tập - 1. Sẵn sàng / 2. Đang ghi âm / 3. Nghe lại & nộp.png` — UC4*

**a) Sảnh (`/practice`)** — khi mở từ menu chưa có phiên: tiêu đề + 2 nút (**🎲 Chọn ngẫu nhiên**, **Chọn trong ngân hàng**), thẻ *Gợi ý để bắt đầu* và thẻ *Phiên gần đây*. `[CẦN XÁC NHẬN]` — comment trong code ghi "Figma chưa có màn riêng", tức màn này do lập trình tự thêm bằng các thành phần của Tổng quan.

**b) Phòng ghi âm (`/practice/:id`)**

```
Breadcrumb: Ngân hàng câu hỏi › Luyện tập
┌──────────────────────────────────────────────┬─────────────────────────────┐
│ [Ngành·Vị trí] [Loại] [Độ khó]                │ Gợi ý trả lời               │
│ <Nội dung câu hỏi – cỡ lớn>                   │  • gợi ý của admin          │
├──────────────────────────────────────────────┤  • Khung cấu trúc (S-T-A-R…)│
│ ● Sẵn sàng ghi âm        🎙 Microphone: <tên> │ Bạn sẽ được chấm theo       │
│            ( 🎤 )  Bắt đầu ghi âm             │  Độ liên quan      20% ▓▓   │
│   Nói từ 10 giây đến tối đa 3 phút…           │  Cấu trúc          30% ▓▓▓  │
│          Huỷ, quay lại danh sách              │  …  + mẹo theo loại câu     │
└──────────────────────────────────────────────┴─────────────────────────────┘
```

Ba trạng thái của thẻ ghi âm:

| Trạng thái | Hiển thị | Hành động |
|---|---|---|
| **Sẵn sàng** | Pill xanh "Sẵn sàng ghi âm" (hoặc "Đang xin quyền micro…"), nút mic lớn, mô tả giới hạn | Bấm mic; *Huỷ, quay lại danh sách*; (nếu đã có bản nộp) *Chấm điểm bản đã nộp* |
| **Đang ghi âm** | Pill đỏ có chấm "Đang ghi âm", đồng hồ `00:42 / 03:00`, **sóng âm trực tiếp** (cột mới ở bên phải, cột im lặng nhạt), thanh tiến độ với mốc *00:00 · Tối thiểu 00:10 · Nhắc lúc 02:30 · 03:00* | **Dừng ghi âm** (đỏ), Huỷ. Khi còn ≤ 30 giây: số đồng hồ đổi màu + dòng "Còn N giây, hệ thống sẽ tự dừng"; tự dừng ở 03:00 |
| **Nghe lại & nộp** | Pill xanh "Đã ghi 01:12", trình phát có sóng âm, ghi chú "Nghe lại để chắc chắn giọng rõ…" | *Ghi âm lại* (outline), *Huỷ*, **Nộp bài chấm điểm** (chính). Bản < 10 giây: khoá nút nộp + giải thích |

- **Cột phụ** thay đổi theo `questionType`: khung gợi ý (Hành vi: STAR; Tình huống: Phân tích → Quyết định → Lý do; Kỹ thuật: Khái niệm → Cơ chế → Ví dụ; Giới thiệu: Hiện tại → Kinh nghiệm → Định hướng), bảng trọng số, và mẹo nhắm vào tiêu chí nặng nhất.
- **Lỗi có sẵn:** trình duyệt không hỗ trợ ghi âm ("Hãy dùng Chrome, Edge hoặc Firefox"), bị từ chối micro, lần chấm trước thất bại (banner vàng, nêu lý do), tệp ngoài 10 s–3 phút (400), phiên đang chấm.
- **Ghi chú thiết kế:** hiển thị tên micro đang dùng để người dùng tự phát hiện nhầm thiết bị trước khi nói; hiển thị trọng số **trước** khi trả lời để người dùng biết cần nhấn mạnh điều gì.

### 6.5 Kết quả chấm điểm (`/results/:id`)

*Ảnh: `Kết quả chấm điểm.png`, `… - Sửa transcript.png` — UC5, UC6*

Trạng thái trang: `loading` → `processing` → `scored` | `failed` | `not-submitted` | `error`.

- **Đang chấm:** thẻ giữa trang có spinner, mô tả pipeline "Nhận dạng giọng nói → tính tốc độ nói, từ đệm → chấm từng tiêu chí", bộ đếm "Đã chờ N giây"; sau 30 giây hiện cảnh báo vàng "Bạn có thể rời trang, kết quả vẫn được lưu trong Lịch sử".
- **Thất bại:** thẻ nêu nguyên nhân theo mã (`STT_ERROR`, `LLM_ERROR`, `PROCESSING_TIMEOUT`, `SERVER_RESTART`…) + *Gửi chấm lại* (ẩn nếu `ANSWER_TOO_SHORT`) + *Ghi âm lại*.
- **Đã chấm (bố cục):**

```
┌ HERO: (Vòng điểm 71.3/100) [chip câu hỏi] <câu hỏi>           [Luyện lại câu này]│
│        Nội dung 69.4/100 · Trình bày 4.5/5 · Thời lượng 01:12·168 từ [Chọn câu khác]│
├ Nhận xét của AI                                  [🔈 Nghe AI nhận xét] ──────────┤
│  đoạn nhận xét · cảnh báo (lạc đề / thao túng / thiếu dữ liệu trình bày)          │
│  ┌ Điểm mạnh (xanh) ┐ ┌ Cần cải thiện (vàng) ┐                                    │
├────────────────────────────────────────┬──────────────────────────────────────────┤
│ Điểm nội dung theo tiêu chí            │ Trình bày  10%        4.5/5              │
│  mỗi tiêu chí: tên + trọng số, 5 thanh │  140 từ/phút  [thang Chậm…Nhanh, vùng 100–170]
│  điểm, lý do, ▌trích dẫn, "Đóng góp"   │  6 từ đệm · 3.6/100 từ  [ừm ×3][ờ ×1]…    │
│ (Kỹ thuật: Đối chiếu đáp án tham chiếu)│ Cách tính tổng điểm (bảng cộng → 71.3)    │
│ Chỗ cần sửa (nếu có lỗi kiến thức)     │ Thông tin phiên (thời gian/loại/rubric)   │
│ Transcript (tô từ đệm + đoạn trích dẫn)│ ⓘ Disclaimer AI                           │
│  [Sửa transcript & chấm lại]           │                                           │
│ Câu trả lời mẫu tham khảo              │                                           │
└────────────────────────────────────────┴──────────────────────────────────────────┘
```

- **Hành vi đáng chú ý:**
  - **Vòng điểm** SVG, điểm chính cỡ lớn.
  - **Điểm từng tiêu chí** dạng 5 đoạn (xanh khi ≥ 4, cam khi ≤ 3) + `Đóng góp x / trọng số điểm` để người dùng thấy tiêu chí nào kéo điểm xuống nhiều nhất.
  - **Trích dẫn** là câu nói nguyên văn; nếu trích dẫn không khớp transcript, điểm bị hạ và có chú thích.
  - **Cấu trúc** (hành vi) hiện thêm các chip bước ✓ Tình huống ✓ Nhiệm vụ ✓ Hành động ◐ Kết quả.
  - **Transcript** tô màu: cam = từ đệm, chàm gạch chân = đoạn được trích khi chấm.
  - **Sửa transcript & chấm lại:** thay thẻ transcript bằng ô soạn thảo (breadcrumb thêm cấp "Sửa transcript"), nút *Huỷ* và *Lưu & chấm lại*; tối thiểu 15 từ; không cần ghi âm lại (vì STT có thể nghe sai).
  - **Nghe AI nhận xét (UC6):** âm thanh TTS chỉ tải khi bấm; lỗi 502 → thông báo vàng "bạn vẫn đọc được nhận xét bên dưới".
  - **In/xuất PDF:** có CSS `@media print` ẩn header/footer.
- **Ghi chú thiết kế:** cột phải gom "số đo máy tính được" (Trình bày, cách tính, thông tin phiên), cột trái gom "đánh giá của AI" — tách rõ phần tự động và phần AI suy luận.

### 6.6 Lịch sử & Tiến độ (`/history`)

*Ảnh: `Lịch sử luyện tập.png`, `… - Chưa có bài.png` — UC7*

- **Rỗng:** emoji 🎙️ + "Bạn chưa có phiên luyện tập nào" + *Chọn câu hỏi*.
- **Bố cục:** hai biểu đồ trên đầu, bảng bên dưới.
  - **Xu hướng cải thiện:** đường SVG điểm trung bình theo tuần, kèm huy hiệu "Bền vững / Cần chú ý" theo mức tăng.
  - **Điểm trung bình theo tiêu chí:** thanh ngang theo tiêu chí (thang 1–5), kèm khối **"Lời khuyên chiến lược từ InterviewAI"** nhắm vào tiêu chí yếu nhất.
  - **Bộ lọc:** Thời gian (7/30/90 ngày/Tất cả), Ngành nghề, Mức điểm (Xuất sắc 90+, Rất tốt 80–89, Cần cải thiện < 80), nút đặt lại, ô tìm kiếm.
  - **Bảng phiên:** cột *Câu hỏi & chuyên ngành* · *Thời gian thực hiện* ("14:25 – Hôm nay / N ngày trước") · *Tổng điểm* (icon + `71.3 / 100` + nhãn mức) · *Bản ghi âm & waveform* (mini player) · *Thao tác* (Xem chi tiết →). Phân trang "Trang x trên y (Tổng N bài luyện)".
- **Ghi chú:** sóng âm trong bảng chỉ trang trí (lịch sử không có dữ liệu biên độ); bản ghi hết hạn 6 tháng → nút nghe bị vô hiệu kèm tooltip.

### 6.7 Hồ sơ cá nhân (`/profile`) và Cài đặt tài khoản (`/settings`)

*Ảnh: `Hồ sơ cá nhân.png`, `Cài đặt tài khoản.png`*

**Hồ sơ** (2 cột): trái là biểu mẫu (avatar chữ cái đầu, tên, "Ứng viên · Tham gia từ …", **Thông tin cá nhân**: Họ và tên, Email chỉ đọc có icon khoá; **Mục tiêu luyện tập**: Ngành → Vị trí) với *Huỷ / Lưu thay đổi* chỉ bật khi có thay đổi; phải là **Tóm tắt luyện tập** (số phiên, điểm TB, tiêu chí cần cải thiện, hộp gói miễn phí, liên kết lịch sử). Mục tiêu luyện tập được lưu cục bộ theo tài khoản và dùng để gợi ý ở Tổng quan. Đổi họ tên hiện **chưa** có API: giao diện lưu mục tiêu và báo rõ điều này.

**Cài đặt** (cột đơn, các thẻ): *Ngôn ngữ giao diện* (Tiếng Việt mặc định / English "Interface only" — dạng radio-card), *Đổi mật khẩu* (3 trường; kiểm tra phía client; máy chủ chưa hỗ trợ nên hiện thông báo vàng trỏ sang *Quên mật khẩu*), *Thông báo qua email* (2 công tắc: nhắc luyện hằng tuần, tin tức tối đa 1 email/tháng), *Dữ liệu của bạn* (bản ghi xoá sau 6 tháng, chỉ bạn xem được lịch sử).

### 6.8 Nhóm màn xác thực

*Ảnh: `Đăng nhập*`, `Đăng ký*`, `Quên mật khẩu*`, `Đặt mật khẩu mới*`, `Đổi mật khẩu thành công.png` — UC1, UC2*

- **Bố cục chia đôi (Split Screen, `AuthLayout`):** trái là panel chàm có logo, slogan ("Chinh phục buổi phỏng vấn tiếp theo cùng AI"), minh hoạ, bản quyền; phải là thẻ biểu mẫu căn giữa, trên cùng có nút ngôn ngữ **VI ▾** và 🌙 chế độ tối (cả hai là chỗ giữ theo thiết kế, chưa hoạt động — tooltip "Sắp hỗ trợ").
- **Đăng nhập:** Email, Mật khẩu (hiện/ẩn, liên kết *Quên mật khẩu?* ở dòng nhãn), nút chính, nút Google (vô hiệu, tooltip "Chưa hỗ trợ đăng nhập Google"), liên kết sang Đăng ký. Banner: xanh "Đăng ký thành công", đỏ "Email hoặc mật khẩu không chính xác", vàng "Tài khoản đang tạm khoá 15 phút" (sau nhiều lần sai; HTTP 423).
- **Đăng ký:** Họ và tên, Email (lỗi trùng email có liên kết sang đăng nhập), Mật khẩu + Xác nhận (2 cột), checkbox đồng ý điều khoản; panel trái đổi slogan ("Bắt đầu hành trình…").
- **Quên mật khẩu → "Đã gửi email"** (`SuccessPanel`); **Đặt mật khẩu mới** có hai trạng thái: biểu mẫu hợp lệ / "Liên kết hết hạn" + đường đi xin link mới; **Đổi mật khẩu thành công** → về Đăng nhập.
- **Kiểm tra dữ liệu:** kiểm tra phía client trước (`auth/validation.js`), lỗi hiện dưới từng ô; lỗi 400 từ server được ánh xạ về đúng ô.
- **Ghi chú:** thông điệp sai đăng nhập không nói "sai email" hay "sai mật khẩu" riêng để tránh lộ sự tồn tại của tài khoản.

### 6.9 Nâng cấp Pro & Thanh toán thành công

*Ảnh: `Thanh toán - Gói Pro (Theo tháng / Theo năm).png`, `Thanh toán thành công.png`*

- **Thanh toán (2 cột):** trái là 3 bước tuần tự dạng thẻ — **1. Chu kỳ** (Theo tháng 149.000đ / Theo năm 119.000đ/tháng, huy hiệu −20%), **2. Phương thức** (Ví MoMo · VNPay · Thẻ quốc tế, kèm badge thương hiệu), **3. Thông tin hoá đơn** (họ tên, email, checkbox xuất hoá đơn VAT); phải là **Tóm tắt đơn hàng** cố định (sản phẩm, gạch giá/giảm giá, mã giảm giá, tổng, nút thanh toán).
- **Giới hạn hiện tại:** API chưa có cổng thanh toán; nút thanh toán chỉ thông báo chưa hỗ trợ. `[CẦN XÁC NHẬN]` — trạng thái "Thanh toán thành công" hiện chỉ để minh hoạ luồng.
- **Thành công:** màn chúc mừng "Chào mừng bạn đến với Pro!" + *Về Tổng quan* / *Chọn câu hỏi*.

### 6.10 Quản trị

**a) Quản lý câu hỏi (`/admin/questions`)** — *Ảnh: `Admin - Quản lý câu hỏi*.png` — UC8*

- **Bố cục:** Breadcrumb → tiêu đề "Quản lý câu hỏi" + nút **Thêm câu hỏi** → bộ lọc (Từ khoá, Trạng thái: Tất cả / Đang hiển thị / Đã ẩn) → bảng *Câu hỏi · Ngành · Vị trí · Loại · Độ khó · Trạng thái (Hiển thị xanh / Đã ẩn vàng) · Thao tác (Sửa, Ẩn/Hiện, Xoá)*; trên màn hẹp bảng chuyển thành thẻ (`data-label`).
- **Modal Thêm/Sửa:** Nội dung *, Ngành *, Vị trí * (phụ thuộc ngành), Loại *, Độ khó *, Gợi ý trả lời (hiển thị cho ứng viên), và **Đáp án tham chiếu** chỉ hiện khi loại = Kỹ thuật. Chọn loại câu hỏi sẽ hiện dòng tóm tắt trọng số rubric tương ứng.
- **Xác nhận:** Xoá (`Xoá câu hỏi?`), Ẩn — để thao tác phá huỷ không xảy ra do bấm nhầm.
- **Lỗi:** 409 "Câu hỏi này đã tồn tại… (trùng nội dung, ngành và vị trí)"; 404 "không còn tồn tại, danh sách sẽ tải lại"; 400 đánh dấu từng trường. Thành công → banner "Đã thêm / Đã lưu thay đổi / Đã xoá câu hỏi".

**b) Thống kê hoạt động (`/admin/analytics`)** — *UC9*

- Bộ chọn **Từ ngày / Đến ngày** (kiểm tra `từ ≤ đến`), nút **Xuất CSV**; lưới 9 ô số liệu: Tổng người dùng, Người dùng hoạt động, Tổng phiên, Phiên đã chấm, Điểm TB, Chi phí AI (ước tính), Lượt gọi STT / LLM / TTS.

**c) Phần có trong thiết kế (ảnh) nhưng chưa có trong mã nguồn** — ghi lại để tài liệu đầy đủ; `[CẦN XÁC NHẬN]` đây là mục tiêu mở rộng hay đã bỏ:

| Màn (ảnh) | Nội dung thiết kế | Trạng thái mã |
|---|---|---|
| *Admin - Tổng quan* + *Chi tiết người dùng* | Thẻ KPI (tổng người dùng, lượt luyện, điểm TB), biểu đồ cột lượt luyện theo ngày (Hôm nay/Tuần/…), thanh điểm TB theo tiêu chí, bảng hoạt động người dùng; **ngăn kéo Chi tiết người dùng** (số bài, điểm TB, ngày tham gia, 4 phiên gần đây, nút **Khoá tài khoản**); chú thích riêng tư "Quản trị viên chỉ xem số liệu luyện tập, không xem mật khẩu/token/nội dung bản ghi" | Chỉ có bản rút gọn là trang Thống kê ở trên |
| *Admin - Nhật ký thao tác* | Bảng chỉ-đọc (Thời gian · Quản trị viên · Hành động [Thêm/Sửa/Ẩn/Đổi trạng thái/Xoá] · Đối tượng · Chi tiết); lọc theo từ khoá, hành động, quản trị viên, thời gian | Chưa có route |
| *Admin - Cấu hình chấm điểm* | Trang **chỉ xem** `rubric-v1.0`: bảng trọng số theo loại câu hỏi, bảng WPM → điểm, bảng tỷ lệ từ đệm → điểm, danh sách từ đệm `filler-vi-v1` (kèm danh sách *không tính*: thì, là, mà), quy tắc đặc biệt, phiên bản mô hình đang dùng | Chưa có route |
| Thanh nav admin (ảnh) | Tổng quan · Quản lý câu hỏi · Nhật ký thao tác · Cấu hình chấm điểm | Mã chỉ có Quản lý câu hỏi · Thống kê |

Ý đồ thiết kế đáng giữ: trang Cấu hình chấm điểm là **chỉ xem** có banner vàng giải thích "muốn đổi trọng số phải cập nhật cấu hình và tăng phiên bản rubric; kết quả đã chấm giữ nguyên theo phiên bản cũ" — bảo đảm tính truy vết điểm.

### 6.11 404

Trang `NotFoundPage` tối giản: thông báo không tìm thấy và liên kết về trang chủ.

---

## 7. Đáp ứng (Responsive)

Container co theo màn hình; các điểm ngắt dùng trong CSS: **1180 / 1100 / 1080 / 1000 / 960 / 900 / 860 / 820 / 720 / 640 / 600 / 520 / 480 px**. Hành vi chính:

- Lưới 2 cột (chính + phụ) xếp thành 1 cột dưới ~1000 px (cột phụ xuống dưới).
- Lưới thẻ 3 → 2 → 1 cột; hàng KPI 5 ô rút gọn dần.
- Tiêu đề trang 30 → 24 px dưới 640 px.
- Bảng admin chuyển sang dạng thẻ có nhãn (`data-label`).
- Thiết kế ưu tiên **desktop có micro**; ghi âm trên di động phụ thuộc trình duyệt `[CẦN XÁC NHẬN]` mức hỗ trợ di động mục tiêu.

## 8. Khả năng truy cập (Accessibility)

Những gì đã có trong mã:
- Landmark và nhãn: `<nav aria-label="Điều hướng chính">`, `<nav aria-label="Khu quản trị">`, `role="search"`, `main`, `header`, `footer`.
- Menu tài khoản: `aria-haspopup="menu"`, `aria-expanded`, đóng bằng `Esc` và bấm ra ngoài.
- Nhóm lựa chọn dùng `role="radiogroup"`/`radio` + `aria-checked`; công tắc dùng `role="switch"`; chip lọc dùng `aria-pressed`.
- Thông báo: lỗi `role="alert"`, trạng thái `role="status"`, khối đang chấm `aria-live="polite"`.
- Ô nhập: nhãn gắn `htmlFor`, lỗi gắn `aria-describedby`; nút hiện/ẩn mật khẩu có `aria-label`.
- Vòng điểm có `role="img"` + `aria-label` "Điểm tổng 71.3 trên 100"; sóng âm trang trí `aria-hidden`.
- Lớp `visually-hidden` cho nhãn chỉ dành cho trình đọc màn hình; `:focus-visible` có viền chàm 2 px.
- Màu không phải tín hiệu duy nhất (luôn có chữ/icon).

Chưa kiểm chứng / nên rà soát: tỉ lệ tương phản của chữ `--text-subtle` (`#94a3b8`) trên nền trắng, bẫy tiêu điểm trong modal, điều hướng bàn phím cho trình phát.

## 9. Các quyết định thiết kế đáng ghi lại (suy ra từ giao diện)

| # | Quyết định | Lý do suy ra |
|---|---|---|
| D1 | Tổng điểm do hệ thống tính từ điểm 1–5 × trọng số, không do AI tự cho | Công bằng, lặp lại được; hiển thị công thức để người dùng tin |
| D2 | Tiêu chí Trình bày tách riêng (số đo tự động, không AI) | Không phụ thuộc LLM, tránh "ảo giác" ở phần đo được |
| D3 | Mỗi điểm ≥ 3 phải kèm trích dẫn nguyên văn | Chống chấm tuỳ tiện; người dùng thấy ngay chỗ nào được/bị trừ |
| D4 | Cho sửa transcript rồi chấm lại, không bắt ghi âm lại | STT có thể sai từ; giảm ma sát, tiết kiệm chi phí |
| D5 | Hiện trọng số và khung gợi ý **trước** khi ghi âm | Giảm lo lắng, tăng chất lượng câu trả lời |
| D6 | Giới hạn 10 giây – 3 phút, nhắc ở 30 giây cuối, tự dừng | Đủ dữ liệu để chấm; tránh bản quá dài tốn chi phí |
| D7 | Nghe lại trước khi nộp | Tránh nộp bản lỗi micro/tạp âm và mất lượt (gói miễn phí có hạn mức) |
| D8 | Mục tiêu ngành/vị trí lưu ở Hồ sơ để gợi ý | Cá nhân hoá mà không cần thêm bước ở mỗi phiên |
| D9 | Khu quản trị có vỏ riêng (huy hiệu QUẢN TRỊ, footer riêng) | Tránh nhầm lẫn ngữ cảnh khi quản trị viên cũng là người dùng |
| D10 | Giữ chỗ cho tính năng chưa có backend, ghi rõ "chưa hỗ trợ" | Giao diện khớp Figma nhưng không lừa người dùng |

## 10. Câu hỏi mở cần tác giả xác nhận

1. Điền danh sách **hệ thống tham khảo** thật ở §1.4.
2. Ba màn Admin (Tổng quan + Chi tiết người dùng, Nhật ký thao tác, Cấu hình chấm điểm) có nằm trong phạm vi cần làm không, hay chỉ là thiết kế mở rộng?
3. Mục tiêu hỗ trợ **di động** ở mức nào (xem, hay cả ghi âm)?
4. Chế độ tối và tiếng Anh: giữ làm "chỗ giữ" hay đưa vào lộ trình?
5. Sảnh `/practice` do lập trình thêm: có cần bổ sung vào bộ thiết kế Figma không?

---

*Tài liệu sinh ngược từ giao diện tại nhánh `feature/DLPVXVTHA-162-giao-dien-admin`. Khi giao diện đổi, cập nhật các bảng token (§4) và đặc tả màn hình (§6) cùng lúc với mã.*
