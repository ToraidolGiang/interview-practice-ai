package com.example.interviewpractice.service.ai;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import com.example.interviewpractice.config.GroqProperties;
import com.example.interviewpractice.entity.ApiUsage.Provider;
import com.example.interviewpractice.service.scoring.KnowledgeError;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.json.JsonMapper;

/**
 * Kiểm lỗi kiến thức bằng Groq (ai.provider=groq), dùng chung prompt và cách phân tích kết quả với bản Gemini.
 * Mỗi lệnh gọi một request và ghi một dòng api_usages. Không log khóa API, prompt hay nội dung phản hồi.
 */
@Component
@ConditionalOnProperty(name = "ai.provider", havingValue = "groq")
public class GroqKnowledgeErrorDetector implements KnowledgeErrorDetector {

    private final RestClient restClient;
    private final JsonMapper jsonMapper;
    private final GroqProperties groq;
    private final ApiUsageRecorder usageRecorder;

    public GroqKnowledgeErrorDetector(@Qualifier("groqCheckRestClient") RestClient restClient,
            JsonMapper jsonMapper, GroqProperties groq, ApiUsageRecorder usageRecorder) {
        this.restClient = restClient;
        this.jsonMapper = jsonMapper;
        this.groq = groq;
        this.usageRecorder = usageRecorder;
    }

    @Override
    public List<KnowledgeError> detect(UUID sessionId, String question, List<String> referencePoints,
            String transcript) {
        long start = System.nanoTime();
        BigDecimal usageUnit = null;
        try {
            GroqChat.Reply reply = GroqChat.complete(restClient, jsonMapper, groq, groq.checkModel(),
                    GeminiKnowledgeErrorDetector.SYSTEM_PROMPT,
                    GeminiKnowledgeErrorDetector.userPrompt(question, referencePoints, transcript),
                    GeminiKnowledgeErrorDetector.responseSchema(), 0.1);
            usageUnit = reply.tokens();
            if (reply.content() == null) {
                throw new LlmException(LlmException.LLM_ERROR, "Phản hồi kiểm lỗi không có nội dung");
            }
            return GeminiKnowledgeErrorDetector.parse(jsonMapper, reply.content());
        } catch (RestClientException e) {
            throw new LlmException(LlmException.LLM_ERROR, "Gọi Groq kiểm lỗi thất bại", e);
        } catch (JacksonException e) {
            throw new LlmException(LlmException.INVALID_RESULT, "Phản hồi kiểm lỗi không phải JSON hợp lệ", e);
        } finally {
            usageRecorder.record(sessionId, Provider.LLM, (System.nanoTime() - start) / 1_000_000, usageUnit);
        }
    }
}
