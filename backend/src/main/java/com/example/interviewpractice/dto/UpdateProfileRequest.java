package com.example.interviewpractice.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** Sửa hồ sơ của chính mình; email là định danh đăng nhập nên không sửa ở đây. */
public record UpdateProfileRequest(
        @NotBlank(message = "Họ và tên không được để trống")
        @Size(max = 100, message = "Họ tên tối đa 100 ký tự") String fullName) {
}
