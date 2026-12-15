package com.example.interviewpractice.dto;

import java.util.List;
import java.util.UUID;

import com.example.interviewpractice.entity.User;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/** Body POST /admin/users/bulk-status: trạng thái đích và 1-200 người dùng. */
public record UserBulkStatusRequest(
        @NotNull(message = "Thiếu trạng thái") User.Status status,
        @NotEmpty(message = "Chọn ít nhất một người dùng")
        @Size(max = 200, message = "Mỗi lần tối đa 200 người dùng") List<@NotNull UUID> ids) {
}
