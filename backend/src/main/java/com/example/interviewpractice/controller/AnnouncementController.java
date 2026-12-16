package com.example.interviewpractice.controller;

import java.util.List;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.OperationsDtos;
import com.example.interviewpractice.service.AnnouncementService;

/** Thông báo ứng viên đăng nhập thấy (đang bật và trong khoảng thời gian), tối đa 3, cảnh báo trước. */
@RestController
@RequestMapping("/announcements")
public class AnnouncementController {

    private final AnnouncementService announcements;

    public AnnouncementController(AnnouncementService announcements) {
        this.announcements = announcements;
    }

    @GetMapping("/active")
    public List<OperationsDtos.ActiveAnnouncement> active() {
        return announcements.active();
    }
}
