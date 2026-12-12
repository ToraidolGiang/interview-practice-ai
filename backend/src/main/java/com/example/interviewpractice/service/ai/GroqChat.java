package com.example.interviewpractice.service.ai;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.springframework.web.client.RestClient;

import com.example.interviewpractice.config.GroqProperties;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/**
 * Gọi chat completions của Groq ở chế độ JSON (response_format=json_object) và đưa schema vào prompt, vì chế độ
 * ràng buộc schema chỉ có ở một số model; việc kiểm schema do {@code LlmResultValidator} đảm nhiệm như với Gemini.
 */
final class GroqChat {

    /** Nội dung thô của model và số token đã dùng (null nếu Groq không trả). */
    record Reply(String content, BigDecimal tokens) {
    }

    private GroqChat() {
    }

    static Reply complete(RestClient client, JsonMapper mapper, GroqProperties groq, String model,
            String systemPrompt, String userPrompt, Map<String, Object> geminiSchema, double temperature) {
        String schemaText = mapper.writeValueAsString(toJsonSchema(geminiSchema));
        String system = systemPrompt + "\n\nChỉ trả về MỘT đối tượng JSON hợp lệ, đúng JSON Schema sau, không kèm "
                + "văn bản nào khác:\n" + schemaText;
        Map<String, Object> body = Map.of(
                "model", model,
                "temperature", temperature,
                "response_format", Map.of("type", "json_object"),
                "messages", List.of(
                        Map.of("role", "system", "content", system),
                        Map.of("role", "user", "content", userPrompt)));
        String raw = client.post()
                .uri("/chat/completions")
                .header("Authorization", "Bearer " + groq.apiKey())
                .body(body)
                .retrieve()
                .body(String.class);
        JsonNode root = mapper.readTree(raw);
        JsonNode tokens = root.path("usage").path("total_tokens");
        JsonNode content = root.path("choices").path(0).path("message").path("content");
        return new Reply(content.isString() ? content.asString() : null,
                tokens.isNumber() ? BigDecimal.valueOf(tokens.asLong()) : null);
    }

    /** Đổi schema kiểu Gemini (type viết hoa, nullable) sang JSON Schema chuẩn (type viết thường). */
    @SuppressWarnings("unchecked")
    static Object toJsonSchema(Object node) {
        if (node instanceof Map<?, ?> map) {
            Map<String, Object> out = new LinkedHashMap<>();
            boolean nullable = Boolean.TRUE.equals(map.get("nullable"));
            for (Map.Entry<String, Object> e : ((Map<String, Object>) map).entrySet()) {
                if (e.getKey().equals("nullable")) {
                    continue;
                }
                if (e.getKey().equals("type") && e.getValue() instanceof String t) {
                    String lower = t.toLowerCase(Locale.ROOT);
                    out.put("type", nullable ? List.of(lower, "null") : lower);
                } else {
                    out.put(e.getKey(), toJsonSchema(e.getValue()));
                }
            }
            return out;
        }
        if (node instanceof List<?> list) {
            return list.stream().map(GroqChat::toJsonSchema).toList();
        }
        return node;
    }
}
