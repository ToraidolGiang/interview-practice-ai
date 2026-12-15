package com.example.interviewpractice.dto;

import com.example.interviewpractice.validation.MaxUtf8Bytes;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** Đổi mật khẩu khi đang đăng nhập; quy tắc mật khẩu mới giống RegisterRequest/ResetPasswordRequest. */
public record ChangePasswordRequest(
        @NotBlank(message = "Vui lòng nhập mật khẩu hiện tại")
        @Size(max = 200, message = "Mật khẩu hiện tại không đúng") String currentPassword,

        @NotBlank(message = "Mật khẩu không được để trống")
        @Size(min = 8, message = "Mật khẩu tối thiểu 8 ký tự")
        @MaxUtf8Bytes(value = 72, message = "Mật khẩu quá dài (tối đa 72 byte, chữ có dấu chiếm 2-3 byte mỗi ký tự)")
        String newPassword,

        @NotBlank(message = "Vui lòng nhập lại mật khẩu") String confirmPassword) {
}
