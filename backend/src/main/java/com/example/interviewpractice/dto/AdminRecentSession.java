package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/** Phiên luyện tập trong chi tiết người dùng cho admin, khớp schema AdminRecentSession; cố ý không có feedback và audioUrl (AC-25). */
public record AdminRecentSession(UUID id, String questionContent, String industry, String questionType, String status,
        BigDecimal totalScore, Instant startedAt) {
}
