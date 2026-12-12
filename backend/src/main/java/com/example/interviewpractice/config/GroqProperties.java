package com.example.interviewpractice.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** Cấu hình Groq (ai.groq.*): API tương thích OpenAI, dùng khi ai.provider=groq cho STT, chấm điểm và kiểm lỗi. */
@ConfigurationProperties(prefix = "ai.groq")
public record GroqProperties(String apiKey, String baseUrl, String sttModel, String llmModel, String checkModel) {
}
