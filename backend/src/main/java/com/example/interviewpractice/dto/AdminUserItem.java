package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/** Một dòng trong danh sách người dùng của admin, khớp schema AdminUserItem trong openapi.yaml. */
public record AdminUserItem(UUID id, String fullName, String email, String role, String status, Instant createdAt,
        long totalSessions, BigDecimal averageScore, Instant lastPracticeAt) {
}
