package com.example.interviewpractice.controller;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.ScoringConfigDto;
import com.example.interviewpractice.service.ScoringConfigService;

/** Cấu hình chấm điểm đang chạy, chỉ xem; SecurityConfig yêu cầu permission scoring.read. */
@RestController
@RequestMapping("/admin/scoring-config")
public class AdminScoringConfigController {

    private final ScoringConfigService scoringConfig;

    public AdminScoringConfigController(ScoringConfigService scoringConfig) {
        this.scoringConfig = scoringConfig;
    }

    @GetMapping
    public ScoringConfigDto get() {
        return scoringConfig.config();
    }
}
