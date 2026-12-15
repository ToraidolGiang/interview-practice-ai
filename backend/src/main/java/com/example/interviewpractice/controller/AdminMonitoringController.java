package com.example.interviewpractice.controller;

import java.time.LocalDate;

import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.MonitoringReport;
import com.example.interviewpractice.dto.RetryFailedRequest;
import com.example.interviewpractice.dto.RetryFailedResult;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.MonitoringService;

import jakarta.validation.Valid;

/** Giám sát chấm điểm và hệ thống; SecurityConfig yêu cầu monitoring.read (xem) và scoring.retry (chấm lại hàng loạt). */
@RestController
@RequestMapping("/admin/monitoring")
public class AdminMonitoringController {

    private final MonitoringService monitoring;

    public AdminMonitoringController(MonitoringService monitoring) {
        this.monitoring = monitoring;
    }

    @GetMapping
    public MonitoringReport report(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return monitoring.report(from, to);
    }

    @PostMapping("/retry-failed")
    public RetryFailedResult retryFailed(@Valid @RequestBody RetryFailedRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return monitoring.retryFailed(request.limit(), admin);
    }
}
