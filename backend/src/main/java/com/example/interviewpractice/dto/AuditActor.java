package com.example.interviewpractice.dto;

import java.util.UUID;

/** Quản trị viên đã có thao tác trong nhật ký (để đổ vào bộ lọc "Quản trị viên"). */
public record AuditActor(UUID id, String fullName) {
}
