package com.example.interviewpractice.dto;

import java.time.Instant;
import java.util.UUID;

import com.example.interviewpractice.entity.Question;

/**
 * Câu hỏi trả cho ADMIN, khớp schema AdminQuestion trong openapi.yaml: Question kèm referenceAnswer, số phiên đã
 * dùng câu hỏi (practiceCount, quyết định Ẩn hay Xoá) và lần sửa gần nhất (updatedAt, null nếu chưa sửa).
 */
public record AdminQuestionDto(UUID id, String content, String industry, String position, Question.Level level,
        Question.Type questionType, String answerHint, String referenceAnswer, Question.Status status,
        UUID createdBy, Instant createdAt, Instant updatedAt, long practiceCount) {

    public static AdminQuestionDto from(Question q, long practiceCount) {
        return new AdminQuestionDto(q.getId(), q.getContent(), q.getIndustry(), q.getPosition(), q.getLevel(),
                q.getQuestionType(), q.getAnswerHint(), q.getReferenceAnswer(), q.getStatus(),
                q.getCreatedBy().getId(), q.getCreatedAt(), q.getUpdatedAt(), practiceCount);
    }
}
