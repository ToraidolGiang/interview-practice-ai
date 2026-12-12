package com.example.interviewpractice.service.ai;

import java.util.Map;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import com.example.interviewpractice.config.GroqProperties;
import com.example.interviewpractice.entity.ApiUsage.Provider;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/**
 * Phiên âm bằng Groq (Whisper, API tương thích OpenAI /audio/transcriptions). Thử lại đúng 1 lần, mỗi lần gọi ghi
 * api_usages. Gợi ý prompt chứa từ đệm tiếng Việt (để Whisper ít bỏ chúng) và thuật ngữ IT chung.
 * Không log khóa API hay nội dung transcript.
 */
@Component
@ConditionalOnProperty(name = "ai.provider", havingValue = "groq")
public class GroqSttClient implements SttClient {

    /** Từ đệm: giúp Whisper giữ lại chúng trong transcript (DeliveryCalculator đếm từ đệm). */
    static final String FILLER_HINT = "Ừm, ờ, à, thì, là, kiểu như, nói chung là.";

    /**
     * Thuật ngữ IT chung: Whisper hay chép sai tên công nghệ và ký hiệu độ phức tạp (HashMap thành "HSMAP",
     * O(n) thành "O n"), làm điểm CORRECTNESS bị kéo xuống. Không đưa từ dễ nhầm với từ thường dùng
     * (vd "REST" làm "get" bị chép thành "REST"). Chỉ giảm một phần lỗi; cách sửa chính là sửa transcript.
     */
    static final String TERM_HINT = "Thuật ngữ: Java, Spring Boot, React, JavaScript, TypeScript, Python, HashMap, "
            + "API, SQL, PostgreSQL, MongoDB, Redis, Docker, Kubernetes, Git, Pull Request, CI/CD, O(1), O(n), "
            + "O(log n), thuật toán, cấu trúc dữ liệu, STAR.";

    /** Groq cho prompt tối đa 224 token; chuỗi này giữ dưới ~200 token (ước thận trọng 2-3 token/từ tiếng Việt). */
    static final String HINT_PROMPT = FILLER_HINT + " " + TERM_HINT;
    static final String LANGUAGE = "vi";

    private static final Map<String, String> EXTENSIONS = Map.of(
            "audio/webm", "webm",
            "audio/ogg", "ogg",
            "audio/mpeg", "mp3",
            "audio/wav", "wav",
            "audio/mp4", "m4a");

    private final RestClient restClient;
    private final JsonMapper jsonMapper;
    private final GroqProperties groq;
    private final ApiUsageRecorder usageRecorder;

    public GroqSttClient(@Qualifier("groqSttRestClient") RestClient restClient, JsonMapper jsonMapper,
            GroqProperties groq, ApiUsageRecorder usageRecorder) {
        this.restClient = restClient;
        this.jsonMapper = jsonMapper;
        this.groq = groq;
        this.usageRecorder = usageRecorder;
    }

    @Override
    public String transcribe(UUID sessionId, byte[] audio, String mimeType) {
        try {
            return OneRetry.call(() -> attempt(sessionId, audio, mimeType));
        } catch (SttException e) {
            throw e;
        } catch (RuntimeException e) {
            throw new SttException("Phiên âm thất bại", e);
        }
    }

    private String attempt(UUID sessionId, byte[] audio, String mimeType) {
        // Groq suy loại file từ đuôi tên; MIME đã được whitelist ở tầng upload
        String filename = "audio." + EXTENSIONS.getOrDefault(mimeType == null ? "" : mimeType, "webm");
        MultiValueMap<String, Object> form = new LinkedMultiValueMap<>();
        form.add("file", new ByteArrayResource(audio) {
            @Override
            public String getFilename() {
                return filename;
            }
        });
        form.add("model", groq.sttModel());
        form.add("language", LANGUAGE);
        form.add("response_format", "json");
        form.add("temperature", "0");
        form.add("prompt", HINT_PROMPT);

        long start = System.nanoTime();
        try {
            String raw = restClient.post()
                    .uri("/audio/transcriptions")
                    .header("Authorization", "Bearer " + groq.apiKey())
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(form)
                    .retrieve()
                    .body(String.class);
            JsonNode text = jsonMapper.readTree(raw).path("text");
            if (!text.isString()) {
                throw new SttException("Phản hồi Groq không có văn bản phiên âm");
            }
            return text.asString().strip();
        } catch (RestClientException e) {
            throw new SttException("Gọi Groq STT lỗi", e);
        } catch (JacksonException e) {
            throw new SttException("Phản hồi Groq STT không phải JSON hợp lệ", e);
        } finally {
            // Whisper không trả số token nên usage_unit để trống
            usageRecorder.record(sessionId, Provider.STT, (System.nanoTime() - start) / 1_000_000, null);
        }
    }
}
