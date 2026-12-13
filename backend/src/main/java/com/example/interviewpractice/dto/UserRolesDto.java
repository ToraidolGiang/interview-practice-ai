package com.example.interviewpractice.dto;

import java.util.List;
import java.util.UUID;

import com.example.interviewpractice.entity.User;

/** Role của một người dùng sau khi đổi; role là cột users.role đã đồng bộ (ADMIN nếu có role ADMIN, ngược lại CANDIDATE). */
public record UserRolesDto(UUID userId, User.Role role, List<String> roleCodes) {
}
