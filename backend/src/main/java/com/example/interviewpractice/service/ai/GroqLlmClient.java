package com.example.interviewpractice.service.ai;

import java.math.BigDecimal;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import com.example.interviewpractice.config.AiProperties;
import com.example.interviewpractice.config.GroqProperties;
import com.example.interviewpractice.entity.ApiUsage.Provider;
import com.example.interviewpractice.service.scoring.RubricConfig;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.json.JsonMapper;

/**
 * Chấm điểm bằng Groq chat completions (ai.provider=groq). Mỗi lệnh gọi một request (việc thử lại thuộc
 * {@link LlmScorer}) và ghi một dòng api_usages. Không log khóa API, prompt hay nội dung phản hồi.
 */
@Component
@ConditionalOnProperty(name = "ai.provider", havingValue = "groq")
public class GroqLlmClient implements LlmClient {

    private final RestClient restClient;
    private final JsonMapper jsonMapper;
    private final AiProperties ai;
    private final GroqProperties groq;
    private final ApiUsageRecorder usageRecorder;

    public GroqLlmClient(@Qualifier("groqLlmRestClient") RestClient restClient, JsonMapper jsonMapper,
            AiProperties ai, GroqProperties groq, ApiUsageRecorder usageRecorder) {
        this.restClient = restClient;
        this.jsonMapper = jsonMapper;
        this.ai = ai;
        this.groq = groq;
        this.usageRecorder = usageRecorder;
    }

    @Override
    public LlmRawResult score(LlmRequest request) {
        long start = System.nanoTime();
        BigDecimal usageUnit = null;
        try {
            GroqChat.Reply reply = GroqChat.complete(restClient, jsonMapper, groq, groq.llmModel(),
                    request.systemPrompt(), request.userPrompt(),
                    GeminiLlmClient.responseSchema(RubricConfig.llmCodes(request.questionType()),
                            request.referencePoints().size()),
                    ai.llm().temperature());
            usageUnit = reply.tokens();
            if (reply.content() == null) {
                throw new LlmException(LlmException.LLM_ERROR, "Phản hồi Groq không có nội dung chấm điểm");
            }
            return new LlmRawResult(reply.content());
        } catch (RestClientException e) {
            throw new LlmException(LlmException.LLM_ERROR, "Gọi Groq LLM lỗi", e);
        } catch (JacksonException e) {
            throw new LlmException(LlmException.LLM_ERROR, "Phản hồi Groq LLM không phải JSON hợp lệ", e);
        } finally {
            usageRecorder.record(request.sessionId(), Provider.LLM, (System.nanoTime() - start) / 1_000_000,
                    usageUnit);
        }
    }
}
