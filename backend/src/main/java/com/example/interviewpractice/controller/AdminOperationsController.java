package com.example.interviewpractice.controller;

import java.util.List;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.OperationsDtos;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.AnnouncementService;
import com.example.interviewpractice.service.LoginAuditService;
import com.example.interviewpractice.service.SettingsService;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;

/** Trang Vận hành: thông báo cho ứng viên, giới hạn chấm điểm, lịch sử đăng nhập quản trị; cần permission operations.manage. */
@RestController
@RequestMapping("/admin")
public class AdminOperationsController {

    private final AnnouncementService announcements;
    private final SettingsService settings;
    private final LoginAuditService loginAudit;

    public AdminOperationsController(AnnouncementService announcements, SettingsService settings,
            LoginAuditService loginAudit) {
        this.announcements = announcements;
        this.settings = settings;
        this.loginAudit = loginAudit;
    }

    @GetMapping("/announcements")
    public List<OperationsDtos.Announcement> listAnnouncements() {
        return announcements.list();
    }

    @PostMapping("/announcements")
    @ResponseStatus(HttpStatus.CREATED)
    public OperationsDtos.Announcement createAnnouncement(@Valid @RequestBody OperationsDtos.AnnouncementRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return announcements.create(request, admin);
    }

    @PutMapping("/announcements/{id}")
    public OperationsDtos.Announcement updateAnnouncement(@PathVariable UUID id,
            @Valid @RequestBody OperationsDtos.AnnouncementRequest request, @AuthenticationPrincipal AuthUser admin) {
        return announcements.update(id, request, admin);
    }

    @DeleteMapping("/announcements/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deleteAnnouncement(@PathVariable UUID id, @AuthenticationPrincipal AuthUser admin) {
        announcements.delete(id, admin);
    }

    @GetMapping("/limits")
    public OperationsDtos.Limits limits() {
        return settings.limits();
    }

    @PutMapping("/limits")
    public OperationsDtos.Limits updateLimits(@RequestBody OperationsDtos.LimitsRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return settings.update(request, admin);
    }

    @GetMapping("/login-events")
    public PageResponse<OperationsDtos.LoginEvent> loginEvents(
            @RequestParam(required = false) UUID userId,
            @RequestParam(defaultValue = "0")
            @Min(value = 0, message = "page phải từ 0 đến 1000000")
            @Max(value = 1_000_000, message = "page phải từ 0 đến 1000000") int page,
            @RequestParam(defaultValue = "20")
            @Min(value = 1, message = "size phải từ 1 đến 100")
            @Max(value = 100, message = "size phải từ 1 đến 100") int size) {
        return loginAudit.list(userId, page, size);
    }
}
