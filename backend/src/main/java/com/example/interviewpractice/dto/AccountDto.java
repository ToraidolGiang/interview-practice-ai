package com.example.interviewpractice.dto;

import java.time.Instant;
import java.util.UUID;

import com.example.interviewpractice.entity.User;

/** Hồ sơ của chính người đang đăng nhập, khớp schema Account: User kèm lần đăng nhập gần nhất. */
public record AccountDto(UUID id, String fullName, String email, User.Role role, User.Status status,
        Instant createdAt, Instant lastLoginAt) {

    public static AccountDto from(User user) {
        return new AccountDto(user.getId(), user.getFullName(), user.getEmail(), user.getRole(), user.getStatus(),
                user.getCreatedAt(), user.getLastLoginAt());
    }
}
