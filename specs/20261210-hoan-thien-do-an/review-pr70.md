# Review PR70 (feature/groq-local-audio-storage vs main) — Lăng kính: bảo mật + đúng đắn
Kết luận: REQUEST_CHANGES (1 MAJOR, không BLOCKER)

## Phát hiện
- F1 [MAJOR] (tin cậy 80) backend/.../config/S3Config.java:22-30 + application.yml `aws.access-key-id: ${AWS_ACCESS_KEY_ID}` — Bean `s3Client` không có điều kiện, vẫn tạo khi `app.audio.storage=local`. Hai khoá AWS không có giá trị mặc định → thiếu env thì app không khởi động (placeholder không resolve); đặt rỗng thì `AwsBasicCredentials.create` ném lỗi blank. Kịch bản: dev không có AWS đặt AUDIO_STORAGE=local theo .env.example nhưng app vẫn sập, trái mục đích "không cần AWS". Sửa: `@ConditionalOnProperty(app.audio.storage=s3, matchIfMissing=true)` trên bean s3Client (hoặc cả S3Config phần client) và/hoặc cho khoá AWS mặc định rỗng. (Chưa chạy app để xác nhận, suy từ code.)
- F2 [MINOR] (85) application.yml `gemini.api-key: ${GEMINI_API_KEY:}` — mặc định rỗng với provider=gemini sẽ chỉ lỗi 401/403 lúc gọi, không fail-fast lúc khởi động. Đề xuất: kiểm khoá không rỗng khi provider tương ứng (hoặc ghi chú rõ).
- F3 [MINOR] (80) GroqChat.java / GroqSttClient.java — `RestClientException` được bọc nhưng chuỗi lỗi/cause có thể chứa body phản hồi 4xx của Groq (không chứa khoá). Không lộ khoá; chỉ cần đảm bảo tầng trên không log body. Không chặn.
- F4 [MINOR] (80) ScoreResultWriter `"groq".equals(provider)` — hard-code chuỗi provider ở service, trùng điều kiện `@ConditionalOnProperty`; dễ lệch nếu thêm provider. Nên đưa vào AiProperties.

## Đối chiếu trọng tâm
| Mục | Trạng thái |
|---|---|
| Path traversal LocalAudioStorage | OK: `root.resolve(key).normalize()` + `startsWith(root)` (LocalAudioStorage resolve); put/get/delete đều qua resolve; test `khoaThoatKhoiThuMucGocBiTuChoi` kiểm get và delete. Key do server sinh (userId/sessionId UUID). Symlink không xét (dev-only) |
| Mặc định vẫn S3 | OK: `storage: ${AUDIO_STORAGE:s3}`, S3AudioStorage `matchIfMissing=true`, Local chỉ khi =local |
| Log lộ khoá | OK: khoá chỉ vào header Authorization; không log. Log warn đường dẫn local, không nhạy cảm |
| Chọn provider theo ai.provider | OK: Gemini* và GeminiHttpConfig `matchIfMissing=true` (mặc định gemini giữ hành vi cũ); Groq* và GroqHttpConfig `havingValue=groq`. KnowledgeCheckProperties chuyển đăng ký sang S3Config nên luôn có bean cho cả hai provider (đã kiểm không đăng ký trùng) |
| Timeout/lỗi HTTP Groq | OK: connect+read timeout từ cấu hình ai.stt/ai.llm/check; RestClientException/JacksonException đổi sang SttException/LlmException; STT thử lại 1 lần (OneRetry); usage ghi trong finally. Không có retry cho LLM (giống Gemini theo như thiết kế, chưa đối chiếu) |
| Test mới | Local storage: kiểm đúng put/get/delete/traversal. Groq: test file có 188+81 dòng, chỉ xem tên file, chưa đọc kỹ nội dung |

## Điểm tốt
Traversal được chặn đúng chỗ; điều kiện provider đối xứng; modelVersion ghi theo provider.

## Chưa xác minh
- Nội dung GroqLlmAndCheckTest, GroqSttClientTest, GroqKnowledgeErrorDetector (không đủ ngân sách đọc); chưa chạy build/test.
- Tên model Groq mặc định (.env.example tự ghi chưa xác minh với API thật).
- F1 chưa chạy app thực tế.
- `FPT_AI_API_KEY` vẫn bắt buộc không mặc định (có sẵn từ trước) — cũng cản chạy dev không đủ khoá.
