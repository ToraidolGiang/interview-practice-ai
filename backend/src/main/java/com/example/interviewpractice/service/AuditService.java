package com.example.interviewpractice.service;

import java.util.UUID;

import org.springframework.stereotype.Service;

import com.example.interviewpractice.entity.AuditLog;
import com.example.interviewpractice.repository.AuditLogRepository;
import com.example.interviewpractice.repository.UserRepository;

/**
 * Ghi nhật ký thao tác quản trị. Không tự mở transaction: chạy trong transaction của nơi gọi
 * nên thao tác thất bại (rollback) không để lại dòng nhật ký (AC-30).
 */
@Service
public class AuditService {

    static final int LABEL_MAX = 255;
    static final int DETAIL_MAX = 500;

    private final AuditLogRepository auditLogs;
    private final UserRepository users;

    public AuditService(AuditLogRepository auditLogs, UserRepository users) {
        this.auditLogs = auditLogs;
        this.users = users;
    }

    public void record(UUID adminId, String action, String entityType, UUID entityId) {
        record(adminId, action, entityType, entityId, null);
    }

    /** detail (tối đa 500 ký tự) mô tả thêm thay đổi, vd role trước/sau; null nếu không cần. */
    public void record(UUID adminId, String action, String entityType, UUID entityId, String detail) {
        record(adminId, action, entityType, entityId, null, detail);
    }

    /**
     * label là nhãn đối tượng lúc thao tác (nội dung câu hỏi, email người dùng) để Nhật ký vẫn hiện được khi đối
     * tượng đã bị xoá; label và detail bị cắt cho vừa cột (255 và 500 ký tự).
     */
    public void record(UUID adminId, String action, String entityType, UUID entityId, String label, String detail) {
        AuditLog log = new AuditLog();
        log.setAdmin(users.getReferenceById(adminId));
        log.setAction(action);
        log.setEntityType(entityType);
        log.setEntityId(entityId);
        log.setEntityLabel(truncate(label, LABEL_MAX));
        log.setDetail(truncate(detail, DETAIL_MAX));
        auditLogs.save(log);
    }

    static String truncate(String value, int max) {
        if (value == null || value.length() <= max) {
            return value;
        }
        // Không cắt giữa cặp surrogate (emoji) để không sinh ký tự hỏng
        int end = Character.isHighSurrogate(value.charAt(max - 2)) ? max - 2 : max - 1;
        return value.substring(0, end) + "…";
    }
}
