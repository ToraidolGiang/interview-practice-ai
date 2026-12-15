package com.example.interviewpractice.controller;

import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Map;
import java.util.UUID;

import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.example.interviewpractice.dto.AdminUserItem;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.UserBulkStatusRequest;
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
            @RequestParam(required = false) User.Role role,
            @RequestParam(required = false) Boolean practiced,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate createdFrom,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate createdTo,
            @RequestParam(required = false) String sort,
            @RequestParam(required = false) String dir,
            @RequestParam(defaultValue = "0")
            @Min(value = 0, message = "page phải từ 0 đến 1000000")
            @Max(value = 1_000_000, message = "page phải từ 0 đến 1000000") int page,
            @RequestParam(defaultValue = "20")
            @Min(value = 1, message = "size phải từ 1 đến 100")
            @Max(value = 100, message = "size phải từ 1 đến 100") int size) {
        return adminUserService.list(new AdminUserService.Filter(q, status, role, practiced, createdFrom, createdTo),
                sort, dir, page, size);
    }

    /** CSV danh sách người dùng theo cùng bộ lọc và thứ tự với GET /admin/users. */
    @GetMapping("/export")
    public ResponseEntity<byte[]> export(
            @RequestParam(required = false)
            @Size(max = MAX_Q_LENGTH, message = "q tối đa 200 ký tự") String q,
            @RequestParam(required = false) User.Status status,
            @RequestParam(required = false) User.Role role,
            @RequestParam(required = false) Boolean practiced,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate createdFrom,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate createdTo,
            @RequestParam(required = false) String sort,
            @RequestParam(required = false) String dir) {
        byte[] body = adminUserService.exportCsv(new AdminUserService.Filter(q, status, role, practiced, createdFrom,
                createdTo), sort, dir).getBytes(StandardCharsets.UTF_8);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.attachment().filename("nguoi-dung.csv").build().toString())
                .contentType(new MediaType("text", "csv", StandardCharsets.UTF_8)).body(body);
    }

    @PostMapping("/bulk-status")
    public AdminUserService.BulkStatusResult bulkStatus(@Valid @RequestBody UserBulkStatusRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminUserService.bulkStatus(request.ids(), request.status(), admin);
    }

    /** Gửi email đặt lại mật khẩu; result SENT hoặc RECENTLY_SENT (vừa gửi trong khoảng chờ nên không gửi thêm). */
    @PostMapping("/{userId}/password-reset")
    public Map<String, String> sendPasswordReset(@PathVariable UUID userId, @AuthenticationPrincipal AuthUser admin) {
        return Map.of("result", adminUserService.sendPasswordReset(userId, admin).name());
    }

    @PatchMapping("/{userId}/status")
    public UserDto changeStatus(@PathVariable UUID userId, @Valid @RequestBody UserStatusRequest request,
            @AuthenticationPrincipal AuthUser admin) {
        return adminUserService.changeStatus(userId, request.status(), admin);
    }
}
