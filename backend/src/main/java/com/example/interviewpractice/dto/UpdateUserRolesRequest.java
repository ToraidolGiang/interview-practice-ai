package com.example.interviewpractice.dto;

import java.util.List;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;

/** Body PUT /admin/users/{userId}/roles: tập role mới thay thế toàn bộ, ít nhất một role. */
public record UpdateUserRolesRequest(
        @NotEmpty(message = "roleCodes phải có ít nhất một role") List<@NotBlank(message = "Mã role không được rỗng") String> roleCodes) {
}
