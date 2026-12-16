package com.example.interviewpractice.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

/**
 * Trang Giám sát (schema MonitoringReport): chất lượng chấm và hiệu năng AI trong khoảng [from, to], hàng đợi chấm
 * ở thời điểm gọi. Tỷ lệ do giao diện tính từ các số đếm.
 */
public record MonitoringReport(Quality quality, List<ProviderStats> providers, List<DailyCost> dailyCost, Queue queue) {

    /**
     * results: số kết quả chấm; injectionSuspected, offTopic, quoteInvalid, knowledgeErrors: số kết quả có dấu hiệu
     * tương ứng; rescoredSessions: phiên được chấm từ 2 lượt trở lên; failedSessions, totalSessions: phiên trong khoảng.
     */
    public record Quality(long results, long injectionSuspected, long offTopic, long quoteInvalid,
            long knowledgeErrors, long rescoredSessions, long failedSessions, long totalSessions) {
    }

    /** avgLatencyMs, p95LatencyMs null khi chưa có lượt gọi. */
    public record ProviderStats(String provider, long calls, Long avgLatencyMs, Long p95LatencyMs, BigDecimal cost) {
    }

    public record DailyCost(LocalDate date, long calls, BigDecimal cost) {
    }

    /**
     * processing: phiên đang chấm; oldestProcessingSeconds: phiên chấm lâu nhất đã chạy bao lâu (null nếu không có);
     * stuckAfterSeconds: quá ngưỡng này phiên bị đánh PROCESSING_TIMEOUT; workersActive/queued/queueCapacity: executor
     * chấm của tiến trình này; failedLast24h: phiên lỗi 24 giờ qua; retryable: phiên lỗi có thể chấm lại.
     */
    public record Queue(long processing, Long oldestProcessingSeconds, long stuckAfterSeconds, int workersActive,
            int queued, int queueCapacity, long failedLast24h, long retryable) {
    }
}
