# Đợt 3, T34: đo độ trễ chấm 14 lượt trên bản deploy

Ngày: 2026-12-15. Bản deploy: https://13-215-109-160.sslip.io (EC2 `t3.small`, nhánh `feature/deploy-ec2` kèm commit PR #101: Gemini `gemini-3.8-flash`, `thinkingLevel=low`, timeout chấm 30 s, kiểm lỗi 15 s). Chạy từ chính EC2 qua URL công khai (có Caddy), tài khoản thử riêng, tuần tự (không đồng thời).

## Phương pháp
- 14 lượt, mỗi lượt: tạo phiên, `POST /answer` (upload audio), `POST /evaluate`, hỏi trạng thái mỗi 1 giây đến `SCORED`. **Độ trễ = từ lúc bắt đầu upload đến `SCORED`** (độ phân giải 1 s do chu kỳ hỏi).
- Nguồn audio: 6 bản ghi thật của Giang (5 từ S3: 2 ngày 22/11, 3 ngày 14/12; 1 file local), lặp vòng 14 lượt. Loại câu: TECHNICAL (a1, a2, a3, a5, a6) và BEHAVIORAL (a4). Câu hỏi chọn đại diện theo loại, **không khớp nội dung với bản ghi** (chỉ để đo độ trễ). Thời lượng truyền vào: a3, a4, a5 theo DB (39, 48, 23 s); a1, a2, a6 **ước tính** theo dung lượng (61, 38, 45 s).
- Số liệu: file kết quả của lần chạy (tài khoản và dữ liệu thử đã xoá sau khi đo) và bảng `api_usages`.

## Kết quả
| Chỉ số | Giá trị |
|---|---|
| Số lượt `SCORED` | **14/14**, 0 lỗi, 0 timeout, không có dòng "Bỏ qua kiểm lỗi" |
| Tổng thời gian (upload → `SCORED`) | trung vị **8,25 s**; nhỏ nhất 6,2 s; lớn nhất 11,4 s |
| Lượt ≤ 12 s | **14/14** |
| Lượt ≤ 10 s | 13/14 (lượt đầu 11,4 s) |
| Upload | 0,09–0,17 s (chỉ lưu và đẩy S3) |
| STT (14 lần gọi) | trung vị 1,0 s, trung bình 1,2 s, lớn nhất 2,0 s |
| LLM (26 lần gọi: 14 chấm + 12 kiểm lỗi cho câu TECHNICAL) | trung vị 4,6 s, trung bình 4,2 s, lớn nhất 8,2 s |

Từng lượt (s): 11,4; 9,2; 8,3; 8,2; 8,2; 9,2; 8,3; 8,3; 9,2; 7,2; 8,2; 7,2; 6,2; 8,2. Lượt 1 chậm nhất (khởi động nguội kết nối Gemini là giả thuyết, chưa kiểm).

## So với lần chạy ngày 14/12
Lần đó (chưa có PR #101) chấm mất 11–15 s và có lượt timeout 15 s. Sau tối ưu mọi lượt ≤ 11,4 s. Cải thiện khớp với khảo sát trước đó (thinking `low` bỏ 300–500 token suy nghĩ), nhưng đây là hai lần đo khác ngày và khác mẫu nên chưa kết luận nguyên nhân từng phần.

## Giới hạn (đọc trước khi trích số)
1. Chỉ **6 bản ghi khác nhau**, lặp lại để đủ 14 lượt: phản ánh độ trễ, không phản ánh độ đa dạng nội dung. Chưa có 14 bản ghi riêng.
2. Chạy tuần tự một người dùng; chưa đo chấm đồng thời (giới hạn 3 phiên đồng thời mỗi người).
3. Một khung giờ, một ngày; độ trễ của Gemini thay đổi theo tải. Lần khảo sát trước có một lần 26 s trong 8 lần đo, nên phân vị cao (p95, p99) chưa đo được với n = 14.
4. Câu hỏi không khớp nội dung bản ghi; transcript có thể lệch chủ đề so với đáp án tham chiếu, ảnh hưởng độ dài đầu ra LLM.
5. Từ trình duyệt thực thêm thời gian tải trang và mạng người dùng (tính từ EC2 nên không có).

## Kết luận
Trên cấu hình hiện tại, 14/14 lượt chấm xong ≤ 12 s (trung vị 8,25 s), thoả mục tiêu ≤ 12 s của T34 với các giới hạn trên. Để chắc chắn hơn cho buổi bảo vệ: ghi thêm tối thiểu 8 bản ghi mới (đa dạng loại câu và thời lượng 20–60 s) và chạy lại.
