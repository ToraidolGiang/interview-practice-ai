package com.example.interviewpractice.service;

import java.sql.Timestamp;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.OperationsDtos;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.security.AuthUser;

/**
 * Giới hạn chấm điểm sửa được trên trang Vận hành. Đọc mỗi lần dùng từ bảng app_settings (một truy vấn nhỏ theo khoá
 * chính) nên đổi có hiệu lực ngay, không cần khởi động lại; không có dòng thì dùng app.scoring.* trong cấu hình.
 */
@Service
public class SettingsService {

    public static final String MAX_EVALUATIONS_PER_DAY = "max-evaluations-per-day";
    public static final String MAX_PROCESSING_PER_USER = "max-processing-per-user";
    static final int EVALUATIONS_MIN = 1;
    static final int EVALUATIONS_MAX = 500;
    static final int PROCESSING_MIN = 1;
    static final int PROCESSING_MAX = 20;
    static final String AUDIT_ENTITY = "SETTING";

    private final NamedParameterJdbcTemplate jdbc;
    private final AuditService auditService;
    private final int defaultEvaluations;
    private final int defaultProcessing;

    public SettingsService(NamedParameterJdbcTemplate jdbc, AuditService auditService,
            @Value("${app.scoring.max-evaluations-per-day}") int defaultEvaluations,
            @Value("${app.scoring.max-processing-per-user}") int defaultProcessing) {
        this.jdbc = jdbc;
        this.auditService = auditService;
        this.defaultEvaluations = defaultEvaluations;
        this.defaultProcessing = defaultProcessing;
    }

    public int maxEvaluationsPerDay() {
        return intValue(MAX_EVALUATIONS_PER_DAY, defaultEvaluations);
    }

    public int maxProcessingPerUser() {
        return intValue(MAX_PROCESSING_PER_USER, defaultProcessing);
    }

    @Transactional(readOnly = true)
    public OperationsDtos.Limits limits() {
        List<Map<String, Object>> last = jdbc.queryForList("SELECT s.updated_at, u.full_name FROM app_settings s "
                + "LEFT JOIN users u ON u.id = s.updated_by WHERE s.key IN (:keys) ORDER BY s.updated_at DESC LIMIT 1",
                new MapSqlParameterSource("keys", List.of(MAX_EVALUATIONS_PER_DAY, MAX_PROCESSING_PER_USER)));
        Timestamp at = last.isEmpty() ? null : (Timestamp) last.get(0).get("updated_at");
        return new OperationsDtos.Limits(maxEvaluationsPerDay(), maxProcessingPerUser(), defaultEvaluations,
                defaultProcessing, at == null ? null : at.toInstant(),
                last.isEmpty() ? null : (String) last.get(0).get("full_name"));
    }

    /** Lưu các giá trị được gửi (null giữ nguyên); mỗi giá trị đổi thật ghi một dòng nhật ký UPDATE. */
    @Transactional
    public OperationsDtos.Limits update(OperationsDtos.LimitsRequest request, AuthUser admin) {
        List<ErrorResponse.FieldError> errors = new ArrayList<>();
        check(errors, "maxEvaluationsPerDay", request.maxEvaluationsPerDay(), EVALUATIONS_MIN, EVALUATIONS_MAX);
        check(errors, "maxProcessingPerUser", request.maxProcessingPerUser(), PROCESSING_MIN, PROCESSING_MAX);
        if (!errors.isEmpty()) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ", errors);
        }
        Map<String, Integer> changes = new HashMap<>();
        if (request.maxEvaluationsPerDay() != null) {
            changes.put(MAX_EVALUATIONS_PER_DAY, request.maxEvaluationsPerDay());
        }
        if (request.maxProcessingPerUser() != null) {
            changes.put(MAX_PROCESSING_PER_USER, request.maxProcessingPerUser());
        }
        changes.forEach((key, value) -> {
            int before = MAX_EVALUATIONS_PER_DAY.equals(key) ? maxEvaluationsPerDay() : maxProcessingPerUser();
            if (before == value) {
                return;
            }
            jdbc.update("INSERT INTO app_settings (key, value, updated_by, updated_at) VALUES (:key, :value, :admin, now()) "
                    + "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, updated_by = EXCLUDED.updated_by, "
                    + "updated_at = EXCLUDED.updated_at",
                    new MapSqlParameterSource("key", key).addValue("value", String.valueOf(value))
                            .addValue("admin", admin.id()));
            auditService.record(admin.id(), "UPDATE", AUDIT_ENTITY, null, label(key), before + " → " + value);
        });
        return limits();
    }

    private static String label(String key) {
        return MAX_EVALUATIONS_PER_DAY.equals(key) ? "Lượt chấm tối đa mỗi người mỗi ngày"
                : "Phiên chấm đồng thời tối đa mỗi người";
    }

    private static void check(List<ErrorResponse.FieldError> errors, String field, Integer value, int min, int max) {
        if (value != null && (value < min || value > max)) {
            errors.add(new ErrorResponse.FieldError(field, "Giá trị phải từ " + min + " đến " + max));
        }
    }

    private int intValue(String key, int fallback) {
        List<String> rows = jdbc.queryForList("SELECT value FROM app_settings WHERE key = :key",
                new MapSqlParameterSource("key", key), String.class);
        if (rows.isEmpty()) {
            return fallback;
        }
        try {
            return Integer.parseInt(rows.get(0));
        } catch (NumberFormatException e) {
            return fallback;
        }
    }
}
