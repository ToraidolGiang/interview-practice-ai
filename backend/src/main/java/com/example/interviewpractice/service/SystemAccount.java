package com.example.interviewpractice.service;

import java.util.UUID;

/** Tài khoản "Hệ thống" do migration V2 seed làm created_by cho câu hỏi; không phải người dùng thật nên bị loại khỏi số liệu admin. */
public final class SystemAccount {

    public static final UUID ID = UUID.fromString("00000000-0000-0000-0000-000000000001");

    private SystemAccount() {
    }

    public static boolean isSystem(UUID userId) {
        return ID.equals(userId);
    }
}
