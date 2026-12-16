package com.example.interviewpractice.controller;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.LoginRequest;
import com.example.interviewpractice.dto.LoginResponse;
import com.example.interviewpractice.dto.RegisterRequest;
import com.example.interviewpractice.dto.RegisterResponse;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.service.AuthService;
import com.example.interviewpractice.service.LoginAuditService;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;

/** Đăng ký và đăng nhập (UC1, UC2). Quên và đặt lại mật khẩu thuộc #157. */
@RestController
@RequestMapping("/auth")
public class AuthController {

    private final AuthService authService;
    private final LoginAuditService loginAudit;

    public AuthController(AuthService authService, LoginAuditService loginAudit) {
        this.authService = authService;
        this.loginAudit = loginAudit;
    }

    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    public RegisterResponse register(@Valid @RequestBody RegisterRequest request) {
        return authService.register(request);
    }

    @PostMapping("/login")
    public LoginResponse login(@Valid @RequestBody LoginRequest request, HttpServletRequest http) {
        String ip = http.getRemoteAddr();
        String userAgent = http.getHeader("User-Agent");
        try {
            LoginResponse response = authService.login(request);
            loginAudit.recordIfAdmin(request.email(), "SUCCESS", ip, userAgent);
            return response;
        } catch (ApiException e) {
            // Chỉ lưu cho email của quản trị viên; mã lỗi quyết định kết quả ghi
            String outcome = switch (e.getCode()) {
                case "ACCOUNT_LOCKED" -> "TEMP_LOCKED";
                case "ACCOUNT_DISABLED" -> "DISABLED";
                case "UNAUTHORIZED" -> "BAD_PASSWORD";
                default -> null;
            };
            if (outcome != null) {
                loginAudit.recordIfAdmin(request.email(), outcome, ip, userAgent);
            }
            throw e;
        }
    }
}
