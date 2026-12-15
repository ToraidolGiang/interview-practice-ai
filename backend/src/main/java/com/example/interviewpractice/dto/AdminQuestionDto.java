package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

import com.example.interviewpractice.entity.Question;

/**
 * Câu hỏi trả cho ADMIN, khớp schema AdminQuestion trong openapi.yaml: Question kèm referenceAnswer, lần sửa gần nhất
 * (updatedAt, null nếu chưa sửa) và số liệu luyện tập: số phiên (practiceCount, quyết định Ẩn hay Xoá), điểm TB các
 * phiên đã chấm (averageScore, null nếu chưa có) và số phiên chấm lỗi (failedCount).
 */
public record AdminQuestionDto(UUID id, String content, String industry, String position, Question.Level level,
        Question.Type questionType, String answerHint, String referenceAnswer, Question.Status status,
        UUID createdBy, Instant createdAt, Instant updatedAt, long practiceCount, BigDecimal averageScore,
        long failedCount) {

    /** Số liệu luyện tập của một câu hỏi; EMPTY cho câu chưa có phiên nào. */
    public record Usage(long practiceCount, BigDecimal averageScore, long failedCount) {
        public static final Usage EMPTY = new Usage(0, null, 0);
    }

    public static AdminQuestionDto from(Question q, Usage usage) {
        return new AdminQuestionDto(q.getId(), q.getContent(), q.getIndustry(), q.getPosition(), q.getLevel(),
                q.getQuestionType(), q.getAnswerHint(), q.getReferenceAnswer(), q.getStatus(),
                q.getCreatedBy().getId(), q.getCreatedAt(), q.getUpdatedAt(), usage.practiceCount(),
                usage.averageScore(), usage.failedCount());
    }
}
