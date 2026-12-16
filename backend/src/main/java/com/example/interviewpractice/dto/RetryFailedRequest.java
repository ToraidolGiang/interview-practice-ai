package com.example.interviewpractice.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;

/** Body POST /admin/monitoring/retry-failed: số phiên lỗi tối đa đưa vào chấm lại (mới nhất trước). */
public record RetryFailedRequest(
        @Min(value = 1, message = "limit phải từ 1 đến 20")
        @Max(value = 20, message = "limit phải từ 1 đến 20") int limit) {
}
