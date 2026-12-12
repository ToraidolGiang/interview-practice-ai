package com.example.interviewpractice.controller;

import java.util.UUID;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.AdminUserItem;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.UserDto;
import com.example.interviewpractice.dto.UserStatusRequest;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.service.AdminUserService;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;

/** Quản trị người dùng; SecurityConfig yêu cầu users.read (danh sách) và users.lock (khoá/mở khoá). */
@RestController
@RequestMapping("/admin/users")
public class AdminUserController {

    private static final int MAX_Q_LENGTH = 200;

    private final AdminUserService adminUserService;

    public AdminUserController(AdminUserService adminUserService) {
        this.adminUserService = adminUserService;
    }

    @GetMapping
    public PageResponse<AdminUserItem> list(
            @RequestParam(required = false)
            @Size(max = MAX_Q_LENGTH, message = "q tối đa 200 ký tự") String q,
            @RequestParam(required = false) User.Status status,
            @RequestParam(defaultValue = "0")
            @Min(value = 0, message = "page phải từ 0 đến 1000000")
            @Max(value = 1_000_000, message = "page phải từ 0 đến 1000000") int page,
            @RequestParam(defaultValue = "20")
            @Min(value = 1, message = "size phải từ 1 đến 100")
            @Max(value = 100, message = "size phải từ 1 đến 100") int size) {
        return adminUserService.list(q, status, page, size);
    }

    @PatchMapping("/{userId}/status")
    public UserDto changeStatus(@PathVariable UUID userId, @Valid @RequestBody UserStatusRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminUserService.changeStatus(userId, request.status(), admin);
    }
}
