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

    private final AuditLogRepository auditLogs;
    private final UserRepository users;

    public AuditService(AuditLogRepository auditLogs, UserRepository users) {
        this.auditLogs = auditLogs;
        this.users = users;
    }

    public void record(UUID adminId, String action, String entityType, UUID entityId) {
        AuditLog log = new AuditLog();
        log.setAdmin(users.getReferenceById(adminId));
        log.setAction(action);
        log.setEntityType(entityType);
        log.setEntityId(entityId);
        auditLogs.save(log);
    }
}
