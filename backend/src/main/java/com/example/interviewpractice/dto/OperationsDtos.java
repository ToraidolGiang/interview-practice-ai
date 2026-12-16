package com.example.interviewpractice.dto;

import java.time.Instant;
import java.util.UUID;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** DTO của trang Vận hành: thông báo cho ứng viên, giới hạn chấm điểm, lịch sử đăng nhập quản trị. */
public final class OperationsDtos {

    private OperationsDtos() {
    }

    /** Thông báo (bản đầy đủ cho admin). */
    public record Announcement(UUID id, String message, String level, boolean active, Instant startsAt,
            Instant endsAt, String createdByName, Instant createdAt, Instant updatedAt, boolean showingNow) {
    }

    /** Thông báo ứng viên thấy. */
    public record ActiveAnnouncement(UUID id, String message, String level) {
    }

    public record AnnouncementRequest(
            @NotBlank(message = "Nội dung thông báo không được để trống")
            @Size(max = 500, message = "Thông báo tối đa 500 ký tự") String message,
            @NotNull(message = "Thiếu mức độ")
            @Pattern(regexp = "INFO|WARNING", message = "Mức độ là INFO hoặc WARNING") String level,
            boolean active, Instant startsAt, Instant endsAt) {
    }

    /** Giới hạn chấm điểm đang áp dụng và giá trị mặc định trong cấu hình; updatedAt null nếu chưa sửa lần nào. */
    public record Limits(int maxEvaluationsPerDay, int maxProcessingPerUser, int defaultMaxEvaluationsPerDay,
            int defaultMaxProcessingPerUser, Instant updatedAt, String updatedByName) {
    }

    public record LimitsRequest(Integer maxEvaluationsPerDay, Integer maxProcessingPerUser) {
    }

    public record LoginEvent(UUID id, Instant at, UUID userId, String fullName, String email, String outcome,
            String ip, String userAgent) {
    }
}
