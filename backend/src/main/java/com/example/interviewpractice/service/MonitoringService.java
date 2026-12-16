package com.example.interviewpractice.service;

import java.math.BigDecimal;
import java.sql.Timestamp;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.task.TaskExecutor;
import org.springframework.core.task.TaskRejectedException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.MonitoringReport;
import com.example.interviewpractice.dto.RetryFailedResult;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.PracticeSessionRepository;
import com.example.interviewpractice.security.AuthUser;

/**
 * Trang Giám sát: chất lượng chấm, hiệu năng và chi phí AI theo khoảng ngày (ngày lịch theo app.scoring.day-zone),
 * tình trạng hàng đợi chấm hiện tại, và chấm lại hàng loạt phiên lỗi. Chỉ số đếm, không trả transcript hay nhận xét.
 */
@Service
public class MonitoringService {

    /** Mã lỗi chấm lại có ý nghĩa; ANSWER_TOO_SHORT cần người dùng ghi âm lại nên không thử lại. */
    public static final List<String> RETRYABLE_CODES = List.of("STT_ERROR", "LLM_ERROR", "INVALID_RESULT",
            "PROCESSING_TIMEOUT", "SERVER_RESTART", "INTERNAL_ERROR");
    static final String AUDIT_ENTITY = "SCORING";
    private static final int MAX_RANGE_DAYS = 366;
    private static final Logger log = LoggerFactory.getLogger(MonitoringService.class);

    private final NamedParameterJdbcTemplate jdbc;
    private final PracticeSessionRepository sessions;
    private final ScoringPipeline pipeline;
    private final TaskExecutor executor;
    private final AuditService auditService;
    private final Clock clock;
    private final ZoneId zone;
    private final long stuckAfterSeconds;
    private final int queueCapacity;

    public MonitoringService(NamedParameterJdbcTemplate jdbc, PracticeSessionRepository sessions,
            ScoringPipeline pipeline, @Qualifier("scoringExecutor") TaskExecutor executor,
            AuditService auditService, Clock clock, @Value("${app.scoring.day-zone}") String dayZone,
            @Value("${app.scoring.processing-timeout-seconds}") long stuckAfterSeconds,
            @Value("${app.scoring.executor.queue}") int queueCapacity) {
        this.jdbc = jdbc;
        this.sessions = sessions;
        this.pipeline = pipeline;
        this.executor = executor;
        this.auditService = auditService;
        this.clock = clock;
        this.zone = ZoneId.of(dayZone);
        this.stuckAfterSeconds = stuckAfterSeconds;
        this.queueCapacity = queueCapacity;
    }

    @Transactional(readOnly = true)
    public MonitoringReport report(LocalDate from, LocalDate to) {
        if (from == null || to == null) {
            throw invalid(from == null ? "from" : "to", "Cần chọn khoảng ngày");
        }
        if (from.isAfter(to)) {
            throw invalid("from", "from không được sau to");
        }
        if (Duration.between(from.atStartOfDay(), to.atStartOfDay()).toDays() + 1 > MAX_RANGE_DAYS) {
            throw invalid("to", "Khoảng ngày tối đa " + MAX_RANGE_DAYS + " ngày");
        }
        MapSqlParameterSource p = new MapSqlParameterSource()
                .addValue("from", Timestamp.from(from.atStartOfDay(zone).toInstant()))
                .addValue("to", Timestamp.from(to.plusDays(1).atStartOfDay(zone).toInstant()))
                .addValue("system", SystemAccount.ID).addValue("zone", zone.getId());
        return new MonitoringReport(quality(p), providers(p), dailyCost(p, from, to), queue());
    }

    private MonitoringReport.Quality quality(MapSqlParameterSource p) {
        String inRange = " s.started_at >= :from AND s.started_at < :to AND s.user_id <> :system";
        Map<String, Object> r = jdbc.queryForMap("SELECT COUNT(*) AS results, "
                + "COUNT(*) FILTER (WHERE r.injection_suspected) AS injection, "
                + "COUNT(*) FILTER (WHERE r.off_topic) AS off_topic, "
                + "COUNT(*) FILTER (WHERE EXISTS (SELECT 1 FROM score_criteria c WHERE c.result_id = r.id "
                + "AND c.quote_invalid)) AS quote_invalid, "
                + "COUNT(*) FILTER (WHERE EXISTS (SELECT 1 FROM score_errors e WHERE e.result_id = r.id)) AS knowledge "
                + "FROM score_results r JOIN practice_sessions s ON s.id = r.session_id WHERE" + inRange, p);
        Map<String, Object> s = jdbc.queryForMap("SELECT COUNT(*) AS total, "
                + "COUNT(*) FILTER (WHERE s.status = 'FAILED') AS failed FROM practice_sessions s WHERE" + inRange, p);
        long rescored = jdbc.queryForObject("SELECT COUNT(*) FROM (SELECT a.session_id FROM evaluation_attempts a "
                + "JOIN practice_sessions s ON s.id = a.session_id WHERE" + inRange
                + " GROUP BY a.session_id HAVING COUNT(*) > 1) t", p, Long.class);
        return new MonitoringReport.Quality(num(r, "results"), num(r, "injection"), num(r, "off_topic"),
                num(r, "quote_invalid"), num(r, "knowledge"), rescored, num(s, "failed"), num(s, "total"));
    }

    private List<MonitoringReport.ProviderStats> providers(MapSqlParameterSource p) {
        Map<String, MonitoringReport.ProviderStats> byProvider = new LinkedHashMap<>();
        for (String provider : List.of("STT", "LLM", "TTS")) {
            byProvider.put(provider, new MonitoringReport.ProviderStats(provider, 0, null, null, BigDecimal.ZERO));
        }
        jdbc.query("SELECT provider, COUNT(*) AS calls, AVG(latency_ms) AS avg_ms, "
                + "percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms, "
                + "COALESCE(SUM(estimated_cost), 0) AS cost FROM api_usages "
                + "WHERE called_at >= :from AND called_at < :to GROUP BY provider", p, rs -> {
                    String provider = rs.getString("provider");
                    byProvider.put(provider, new MonitoringReport.ProviderStats(provider, rs.getLong("calls"),
                            Math.round(rs.getDouble("avg_ms")), Math.round(rs.getDouble("p95_ms")),
                            rs.getBigDecimal("cost")));
                });
        return List.copyOf(byProvider.values());
    }

    private List<MonitoringReport.DailyCost> dailyCost(MapSqlParameterSource p, LocalDate from, LocalDate to) {
        Map<LocalDate, MonitoringReport.DailyCost> byDay = new LinkedHashMap<>();
        jdbc.query("SELECT (called_at AT TIME ZONE :zone)::date AS day, COUNT(*) AS calls, "
                + "COALESCE(SUM(estimated_cost), 0) AS cost FROM api_usages "
                + "WHERE called_at >= :from AND called_at < :to GROUP BY day", p, rs -> {
                    LocalDate day = rs.getObject("day", LocalDate.class);
                    byDay.put(day, new MonitoringReport.DailyCost(day, rs.getLong("calls"), rs.getBigDecimal("cost")));
                });
        List<MonitoringReport.DailyCost> result = new ArrayList<>();
        for (LocalDate d = from; !d.isAfter(to); d = d.plusDays(1)) {
            result.add(byDay.getOrDefault(d, new MonitoringReport.DailyCost(d, 0, BigDecimal.ZERO)));
        }
        return result;
    }

    private MonitoringReport.Queue queue() {
        Instant now = clock.instant();
        MapSqlParameterSource p = new MapSqlParameterSource("system", SystemAccount.ID)
                .addValue("dayAgo", Timestamp.from(now.minus(Duration.ofDays(1))))
                .addValue("codes", RETRYABLE_CODES);
        Map<String, Object> q = jdbc.queryForMap("SELECT "
                + "COUNT(*) FILTER (WHERE status = 'PROCESSING') AS processing, "
                + "MIN(processing_started_at) FILTER (WHERE status = 'PROCESSING') AS oldest, "
                + "COUNT(*) FILTER (WHERE status = 'FAILED' AND completed_at >= :dayAgo) AS failed_24h, "
                + "COUNT(*) FILTER (WHERE status = 'FAILED' AND error_code IN (:codes) AND audio_key IS NOT NULL) "
                + "AS retryable FROM practice_sessions WHERE user_id <> :system", p);
        Timestamp oldest = (Timestamp) q.get("oldest");
        return new MonitoringReport.Queue(num(q, "processing"),
                oldest == null ? null : Math.max(0, Duration.between(oldest.toInstant(), now).toSeconds()),
                // Executor thật là ThreadPoolTaskExecutor; bản thay thế (vd trong test) không có số liệu luồng
                stuckAfterSeconds, executor instanceof ThreadPoolTaskExecutor pool ? pool.getActiveCount() : 0,
                executor instanceof ThreadPoolTaskExecutor pool ? pool.getQueueSize() : 0, queueCapacity,
                num(q, "failed_24h"), num(q, "retryable"));
    }

    /**
     * Đưa tối đa limit phiên lỗi có thể chấm lại (mới nhất trước) vào hàng đợi chấm, chạy lại toàn bộ pipeline như khi
     * người dùng bấm Chấm lại. Không tính vào hạn mức lượt chấm/ngày của người dùng (admin quyết định). Hàng đợi đầy
     * thì trả phiên về FAILED với mã lỗi cũ và dừng. Ghi một dòng nhật ký RETRY_SCORING cho cả lượt.
     */
    public RetryFailedResult retryFailed(int limit, AuthUser admin) {
        List<Map<String, Object>> candidates = jdbc.queryForList("SELECT id, error_code FROM practice_sessions "
                + "WHERE status = 'FAILED' AND error_code IN (:codes) AND audio_key IS NOT NULL AND user_id <> :system "
                + "ORDER BY started_at DESC LIMIT :limit",
                new MapSqlParameterSource("codes", RETRYABLE_CODES).addValue("system", SystemAccount.ID)
                        .addValue("limit", limit));
        int queued = 0;
        boolean full = false;
        Map<String, Integer> byCode = new LinkedHashMap<>();
        for (Map<String, Object> c : candidates) {
            UUID id = (UUID) c.get("id");
            String code = (String) c.get("error_code");
            // UPDATE có điều kiện: phiên vừa được người dùng tự chấm lại thì bỏ qua
            if (sessions.markProcessing(id, clock.instant()) == 0) {
                continue;
            }
            try {
                executor.execute(() -> pipeline.run(id));
            } catch (TaskRejectedException e) {
                sessions.markFailed(id, code, clock.instant());
                log.warn("Hàng đợi chấm đầy khi chấm lại hàng loạt, dừng ở {} phiên", queued);
                full = true;
                break;
            }
            queued++;
            byCode.merge(code, 1, Integer::sum);
        }
        if (queued > 0) {
            StringBuilder detail = new StringBuilder();
            byCode.forEach((code, n) -> detail.append(detail.isEmpty() ? "" : ", ").append(code).append(": ").append(n));
            auditService.record(admin.id(), "RETRY_SCORING", AUDIT_ENTITY, null, queued + " phiên chấm lỗi",
                    detail.toString());
        }
        long remaining = jdbc.queryForObject("SELECT COUNT(*) FROM practice_sessions WHERE status = 'FAILED' "
                + "AND error_code IN (:codes) AND audio_key IS NOT NULL AND user_id <> :system",
                new MapSqlParameterSource("codes", RETRYABLE_CODES).addValue("system", SystemAccount.ID), Long.class);
        return new RetryFailedResult(queued, full, remaining);
    }

    private static long num(Map<String, Object> row, String key) {
        Object v = row.get(key);
        return v == null ? 0 : ((Number) v).longValue();
    }

    private static ApiException invalid(String field, String message) {
        return new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                List.of(new ErrorResponse.FieldError(field, message)));
    }
}
