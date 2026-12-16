# Ma trận FR/UC: tài liệu cam kết ↔ kế hoạch (2026-12-10)

Nguồn đã trích: `SRS_Luyen_Phong_Van_AI_v1.0.docx`, `Project_Proposal_Luyen_Phong_Van_AI.docx`, `User_Story.docx`, `Dac_Ta_Use_Case.docx` trong `docs/business/`.
Giới hạn: SRS đọc phần FR (79 mục, câu bị cắt ở khoảng 75 ký tự), phạm vi mục 5 và một phần NFR; Proposal đọc các dòng theo từ khoá; đặc tả use case chỉ đọc tên UC; **chưa đọc** `BRS_SRS_Draft_v0.1` và báo cáo khảo sát.
Cột "đã có" lấy bằng chứng từ `design.md`, `tasks.md`, `requirements.md`, **chưa mở lại code**. T5 phải kiểm các dòng "chưa xác minh" (code và kết quả T7) trước khi sửa tài liệu.

## Tài liệu hứa mà lộ trình đang cắt hoặc làm khác (cần Giang duyệt)

| # | Tài liệu hứa | Lộ trình | Phải sửa |
|---|---|---|---|
| C1 | TTS phía server FPT.AI: FR-TTS-02, 03, 06; CON-04, DEP-04, CMP-07, NFR-PERF-07 | Cắt; thay bằng giọng đọc của trình duyệt (D2) | SRS mục 10.5, CON-04, DEP-04, CMP-07, NFR-PERF-07; Proposal bảng công nghệ (AI Text to Speech) |
| C2 | Proposal: phân tích "độ tự tin/rõ ràng" khi trả lời | Cắt (#124) | Proposal các chỗ nêu "độ tự tin" (mục tiêu, phạm vi, xử lý backend) |
| C3 | CMP-04: S3 xoá audio sau 6 tháng | D4 (duyệt cổng 2): không ghi thời hạn | SRS CMP-04: bỏ thời hạn 6 tháng |
| C4 | Proposal: STT "Gemini 3.7 Flash" | Model chốt ở T6 | Proposal bảng công nghệ; SRS nếu nêu tên model |
| C5 | NFR-PERF-01..05 (95% request trong 1–2 giây) | Không WP nào đo | SRS Bảng 13-1: ghi chưa đo, hoặc thêm phép đo (Giang chọn) |
| C6 | FR-ANL-02 (lọc theo thời gian), FR-ANL-05 (thống kê mức dùng API) | Chưa xác minh đã có; `requirements.md` cắt "chỉ số thống kê mới" nên nếu chưa có thì thành bị cắt | SRS mục thống kê |
| C7 | Nếu áp bước cắt 5: FR-TTS-01..06, UC6 và user story "nghe phản hồi bằng giọng nói" | Chỉ khi Giang duyệt | SRS, User_Story, đặc tả UC6, Proposal |
| C8 | Nếu áp bước cắt 7: FR-ANL-04 chỉ còn danh sách | Chỉ khi Giang duyệt | SRS FR-ANL-04 |

Tiếng Anh và hội thoại thời gian thực: SRS đã ghi ngoài phạm vi hoặc tương lai, khớp kế hoạch. Tìm theo từ khoá trong SRS và Proposal không thấy cam kết thanh toán hay nâng cấp gói.
Thiếu ở chiều ngược lại: khoá/mở khoá tài khoản (T18, T20) chưa có FR trong SRS (D8) → T5 thêm.

## Ma trận FR

| FR | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|
| AUTH-05 đăng nhập | Đã có | `POST /auth/login`, `AuthService` |
| AUTH-09 khoá 15 phút | Đã có | `AuthService.java:84-111` (429) |
| AUTH-08 thông báo chung | Đã có một phần | sai mật khẩu trả 401 (AC-28); câu chữ chưa kiểm |
| AUTH-11..13 đặt lại mật khẩu | Có code; mail thật làm ở đợt 2 (T23, T28) | `MailService`, `PasswordResetServiceTest`; QĐ4-D thì ghi hạn chế vào SRS |
| AUTH-01..04, 06, 07, 10 | Chưa xác minh | đăng ký và đăng nhập được kiểm một phần ở AC-4 (T6, T27) |
| QUES-01..07 | Chưa xác minh | rà màn hình ở T7 (đợt 1) |
| QUES-08 tạo phiên | Đã có | API `/practice-sessions` (AC-31 dùng lại) |
| REC-01, 02 quyền micro | Làm/kiểm ở đợt 1 (T7, T13) | AC-5 |
| REC-03, 04, 09 ghi âm, tải lên | Có luồng; chi tiết kiểm ở đợt 1 (T6, T7) | `PracticePage.jsx`, AC-4 |
| REC-06 tối thiểu 10 giây | Đã có | cấu hình `app.*` (10–180 giây, 10MB) |
| REC-05, 07, 08, 10 | Chưa xác minh | T7 |
| AI-01 | Đã có một phần | giới hạn audio trong cấu hình |
| AI-02, 03 STT, lưu transcript | Đã có | bộ đo và luồng chấm; kiểm giọng thật ở T6 |
| AI-04 | Chưa xác minh | |
| AI-05, 06 WPM, từ đệm | Kiểm ở đợt 1 (T7, #125) | AC-4 |
| AI-07..10, 13 chấm theo rubric | Đã có | `M/service/scoring/**` |
| AI-11 trạng thái phiên | Đã có | `PROCESSING`, `SCORED`, `FAILED` |
| AI-12, 16 chấm lại, sửa transcript | Đã có; kiểm ở đợt 1 (T6) | integration rescore đã có (design, AC-10) |
| AI-14 trả 202 trong 1 giây | Chưa xác minh | |
| AI-15 dưới 15 từ | Chưa xác minh | |
| AI-17 hạ điểm theo trích dẫn | Đã có | AC-22 "hạ bậc quote" |
| AI-18 phiên treo khi khởi động | Đã có | `FAILED SERVER_RESTART` |
| TTS-01, 04, 05 nút nghe, phát/dừng, giữ văn bản | Làm ở đợt 1 (T9) | AC-9; "tạm dừng, tiếp tục" của TTS-04 phải đưa vào T9 hoặc sửa SRS (AC-9 chỉ nêu dừng) |
| TTS-02 giới hạn 1.000 ký tự, 03 gửi tới TTS Adapter, 06 cache | Đề xuất cắt | C1 |
| HIST-01..07 | Chưa xác minh | `HistoryPage` có (T13); rà ở T7 |
| HIST-08 chặn xem của người khác | Kiểm ở đợt 1 (T12) | AC-8 |
| ADMIN-01 chỉ admin | Đã có | `SecurityConfig.java:47` |
| ADMIN-02..05 danh sách, thêm, sửa câu hỏi | API có; giao diện ở đợt 0 (T2, PR #23) | `AdminQuestionController` |
| ADMIN-06 xoá mềm | Đã có | trạng thái `HIDDEN` |
| ADMIN-07 xoá vật lý câu chưa dùng | Chưa xác minh | |
| ADMIN-08 chuyển Active/Hidden | Ẩn đã có; bật lại làm ở 1b (T15, T21) | AC-31 |
| ADMIN-09 audit | Đã có; tách dùng chung ở 1b (T15) | `AdminQuestionService.java:142-149` |
| ANL-01 tổng quan | Đã có; sửa số liệu ở 1b (T17) | `AnalyticsService.java:54` |
| ANL-02, 03, 05 | Chưa xác minh | C6 |
| ANL-04 hoạt động từng người | Đã có API; mở rộng và giao diện ở 1b (T19, T22) | `AnalyticsService.java:82-100` |
| ANL-06 xuất CSV hoặc Excel | Đã có (CSV) | `AnalyticsService.java:101-110` |
| ANL-07 ẩn dữ liệu nhạy cảm | Làm ở 1b (T19) | AC-25 |

## Use case và user story

| Mục | Trạng thái |
|---|---|
| UC1, UC2 đăng ký, đăng nhập | Đã có đăng nhập; đăng ký chưa xác minh (xem AUTH) |
| UC3, UC4 chọn câu, ghi âm | Có luồng; kiểm ở đợt 1 (T6, T7) |
| UC5 chấm điểm | Đã có; kiểm giọng thật T6 |
| UC6 nghe phản hồi | Làm ở đợt 1 (T9), khác công nghệ trong SRS (C1) |
| UC7 lịch sử | Chưa xác minh; rà T7 |
| UC8 ngân hàng câu hỏi | Đợt 0 (T2) và 1b (T15, T21) |
| UC9 theo dõi hoạt động | Đợt 1b (T17, T19, T22) |
| User_Story (7 của người luyện tập, 2 của admin) | Trùng phạm vi UC1–UC9; "xóa câu hỏi" là xoá mềm (ADMIN-06) |

## NFR đáng chú ý

| NFR | Trạng thái |
|---|---|
| PERF-06 (202 trong 1 giây, SCORED trong 12 giây) | Đo ở đợt 3 (T34), không đạt thì ghi hạn chế |
| SEC-02 HTTPS, SEC-07 bí mật | Đợt 2 (T27), AC-11, AC-12 |
| SEC-03, 04, 05, 09 | Đã có hoặc kiểm ở T12, T15 |
| USA-01 responsive | AC ở 1366×768 và 390px |
| SEC-01, 06, 08, 10, 11; PERF-08; REL-01..06; USA-02..04 và NFR chưa trích | Chưa xác minh |
