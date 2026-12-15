package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

/**
 * Số liệu chi tiết cho trang Tổng quan admin, khớp schema AnalyticsBreakdown: lượt luyện theo ngày (đủ mọi ngày
 * trong khoảng, ngày không có phiên là 0), điểm trung bình từng tiêu chí (thang 1-5) và phiên chấm lỗi theo mã.
 */
public record AnalyticsBreakdown(List<DailyCount> daily, List<CriterionAverage> criteria, List<ErrorCount> errors) {

    public record DailyCount(LocalDate date, long sessions) {
    }

    /** code: RELEVANCE, STRUCTURE, DEPTH, CORRECTNESS hoặc DELIVERY; average null nếu chưa có kết quả nào. */
    public record CriterionAverage(String code, BigDecimal average, long count) {
    }

    public record ErrorCount(String code, long count) {
    }
}
