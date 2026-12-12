package com.example.interviewpractice.dto;

import com.example.interviewpractice.entity.User;

import jakarta.validation.constraints.NotNull;

/** Body PATCH /admin/users/{userId}/status; giá trị ngoài ACTIVE/LOCKED bị từ chối 400 khi đọc JSON. */
public record UserStatusRequest(@NotNull(message = "status là bắt buộc") User.Status status) {
}
