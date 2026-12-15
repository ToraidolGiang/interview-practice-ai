package com.example.interviewpractice.dto;

import java.time.Instant;
import java.util.UUID;

/**
 * Một dòng Nhật ký thao tác, khớp schema AuditLogItem. entityLabel là nội dung câu hỏi hoặc email lúc thao tác
 * (còn đọc được khi đối tượng đã bị xoá); detail mô tả thay đổi, có thể null.
 */
public record AuditLogItem(UUID id, Instant createdAt, UUID adminId, String adminName, String action,
        String entityType, UUID entityId, String entityLabel, String detail) {
}
