package com.example.interviewpractice.config;

import java.net.http.HttpClient;
import java.time.Duration;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/** RestClient gọi Groq; timeout lấy từ cùng cấu hình với Gemini (ai.stt, ai.llm, ai.check). */
@Configuration
@ConditionalOnProperty(name = "ai.provider", havingValue = "groq")
public class GroqHttpConfig {

    @Bean(name = "groqSttRestClient")
    public RestClient groqSttRestClient(GroqProperties groq, AiProperties ai) {
        return build(groq.baseUrl(), ai.stt().timeout());
    }

    @Bean(name = "groqLlmRestClient")
    public RestClient groqLlmRestClient(GroqProperties groq, AiProperties ai) {
        return build(groq.baseUrl(), ai.llm().timeout());
    }

    @Bean(name = "groqCheckRestClient")
    public RestClient groqCheckRestClient(GroqProperties groq, KnowledgeCheckProperties check) {
        return build(groq.baseUrl(), check.timeout());
    }

    private static RestClient build(String baseUrl, Duration timeout) {
        HttpClient httpClient = HttpClient.newBuilder().connectTimeout(timeout).build();
        JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(httpClient);
        factory.setReadTimeout(timeout);
        return RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }
}
