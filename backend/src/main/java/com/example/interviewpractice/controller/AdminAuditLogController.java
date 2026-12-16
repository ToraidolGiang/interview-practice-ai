package com.example.interviewpractice.controller;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.AuditActor;
import com.example.interviewpractice.dto.AuditLogItem;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.service.AuditLogService;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;

/** Nhật ký thao tác quản trị, chỉ đọc; SecurityConfig yêu cầu permission audit.read. */
@RestController
@RequestMapping("/admin/audit-logs")
public class AdminAuditLogController {

    private final AuditLogService auditLogs;

    public AdminAuditLogController(AuditLogService auditLogs) {
        this.auditLogs = auditLogs;
    }

    @GetMapping
    public PageResponse<AuditLogItem> list(
            @RequestParam(required = false) @Size(max = 200, message = "q tối đa 200 ký tự") String q,
            @RequestParam(required = false) String action,
            @RequestParam(required = false) UUID adminId,
            @RequestParam(required = false) UUID entityId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to,
            @RequestParam(defaultValue = "0")
            @Min(value = 0, message = "page phải từ 0 đến 1000000")
            @Max(value = 1_000_000, message = "page phải từ 0 đến 1000000") int page,
            @RequestParam(defaultValue = "20")
            @Min(value = 1, message = "size phải từ 1 đến 100")
            @Max(value = 100, message = "size phải từ 1 đến 100") int size) {
        return auditLogs.list(q, action == null || action.isBlank() ? null : action.trim(), adminId, entityId, from,
                to, page, size);
    }

    @GetMapping("/admins")
    public List<AuditActor> admins() {
        return auditLogs.actors();
    }
}
