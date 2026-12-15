package com.example.interviewpractice.service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.AdminRecentSession;
import com.example.interviewpractice.dto.AnalyticsBreakdown;
import com.example.interviewpractice.dto.AnalyticsOverview;
import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.UserActivity;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.PracticeSessionRepository;

/**
 * Thống kê hoạt động và chi phí AI cho admin (UC9, #163). Khoảng [from, to] là ngày lịch (tính cả hai đầu) theo múi
 * giờ app.scoring.day-zone; bỏ trống thì không giới hạn phía đó. Chỉ trả số liệu tổng hợp và tên/email, không đụng tới
 * mật khẩu hay dữ liệu nhạy cảm khác (B2).
 */
@Service
public class AnalyticsService {

    private static final Instant MIN = Instant.parse("1970-01-01T00:00:00Z");
    private static final Instant MAX = Instant.parse("9999-01-01T00:00:00Z");
    private static final int RECENT_SESSIONS = 10;
    static final int MAX_BREAKDOWN_DAYS = 366;
    private static final List<String> CRITERIA_ORDER = List.of("RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS",
            "DELIVERY");

    private final NamedParameterJdbcTemplate jdbc;
    private final PracticeSessionRepository sessions;
    private final ZoneId zone;

    public AnalyticsService(NamedParameterJdbcTemplate jdbc, PracticeSessionRepository sessions,
            @Value("${app.scoring.day-zone}") String dayZone) {
        this.jdbc = jdbc;
        this.sessions = sessions;
        this.zone = ZoneId.of(dayZone);
    }

    /**
     * industry (tuỳ chọn) chỉ tính các phiên luyện câu hỏi thuộc ngành đó và lượt gọi AI của các phiên ấy; tổng người
     * dùng và tài khoản mới không đổi theo ngành vì tài khoản không có ngành.
     */
    @Transactional(readOnly = true)
    public AnalyticsOverview overview(LocalDate from, LocalDate to, String industry) {
        MapSqlParameterSource range = range(from, to).addValue("system", SystemAccount.ID);
        String inIndustry = industryScope(range, industry, "question_id");
        long totalUsers = jdbc.queryForObject("SELECT COUNT(*) FROM users WHERE id <> :system", range, Long.class);
        Map<String, Object> s = jdbc.queryForMap("SELECT COUNT(*) AS total, COUNT(DISTINCT user_id) AS active, "
                + "COUNT(*) FILTER (WHERE status = 'SCORED') AS scored, "
                + "AVG(total_score) FILTER (WHERE status = 'SCORED') AS avg_score, "
                + "COUNT(*) FILTER (WHERE status = 'FAILED') AS failed "
                + "FROM practice_sessions WHERE started_at >= :from AND started_at < :to AND user_id <> :system"
                + inIndustry, range);

        long stt = 0;
        long llm = 0;
        long tts = 0;
        BigDecimal cost = BigDecimal.ZERO;
        for (Map<String, Object> row : jdbc.queryForList("SELECT provider, COUNT(*) AS calls, "
                + "COALESCE(SUM(estimated_cost), 0) AS cost FROM api_usages "
                + "WHERE called_at >= :from AND called_at < :to"
                + (industry == null ? "" : " AND session_id IN (SELECT id FROM practice_sessions WHERE 1 = 1" + inIndustry + ")")
                + " GROUP BY provider", range)) {
            long calls = ((Number) row.get("calls")).longValue();
            switch ((String) row.get("provider")) {
                case "STT" -> stt = calls;
                case "LLM" -> llm = calls;
                case "TTS" -> tts = calls;
                default -> { }
            }
            cost = cost.add((BigDecimal) row.get("cost"));
        }
        long newUsers = jdbc.queryForObject("SELECT COUNT(*) FROM users WHERE id <> :system "
                + "AND created_at >= :from AND created_at < :to", range, Long.class);
        return new AnalyticsOverview(totalUsers, ((Number) s.get("active")).longValue(),
                ((Number) s.get("total")).longValue(), ((Number) s.get("scored")).longValue(),
                round((BigDecimal) s.get("avg_score")), new AnalyticsOverview.AiApiCalls(stt, llm, tts), cost,
                newUsers, ((Number) s.get("failed")).longValue());
    }

    /**
     * Lượt luyện theo ngày, điểm TB từng tiêu chí và phiên lỗi theo mã trong khoảng [from, to] (bắt buộc cả hai,
     * tối đa {@value #MAX_BREAKDOWN_DAYS} ngày để chuỗi theo ngày không quá dài).
     */
    @Transactional(readOnly = true)
    public AnalyticsBreakdown breakdown(LocalDate from, LocalDate to, String industry) {
        if (from == null || to == null) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError(from == null ? "from" : "to", "Cần chọn khoảng ngày")));
        }
        MapSqlParameterSource range = range(from, to).addValue("system", SystemAccount.ID).addValue("zone", zone.getId());
        String inIndustry = industryScope(range, industry, "question_id");
        String sInIndustry = industryScope(range, industry, "s.question_id");
        if (ChronoUnit.DAYS.between(from, to) + 1 > MAX_BREAKDOWN_DAYS) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("to", "Khoảng ngày tối đa " + MAX_BREAKDOWN_DAYS + " ngày")));
        }

        Map<LocalDate, Long> perDay = new HashMap<>();
        jdbc.query("SELECT (started_at AT TIME ZONE :zone)::date AS day, COUNT(*) AS n FROM practice_sessions "
                + "WHERE started_at >= :from AND started_at < :to AND user_id <> :system" + inIndustry
                + " GROUP BY day", range,
                rs -> {
                    perDay.put(rs.getObject("day", LocalDate.class), rs.getLong("n"));
                });
        List<AnalyticsBreakdown.DailyCount> daily = new ArrayList<>();
        for (LocalDate d = from; !d.isAfter(to); d = d.plusDays(1)) {
            daily.add(new AnalyticsBreakdown.DailyCount(d, perDay.getOrDefault(d, 0L)));
        }

        Map<String, AnalyticsBreakdown.CriterionAverage> byCode = new HashMap<>();
        String scored = " FROM score_results r JOIN practice_sessions s ON s.id = r.session_id "
                + "WHERE s.status = 'SCORED' AND s.started_at >= :from AND s.started_at < :to AND s.user_id <> :system"
                + sInIndustry;
        jdbc.query("SELECT c.code, AVG(c.score) AS avg, COUNT(*) AS n FROM score_criteria c "
                + "JOIN score_results r ON r.id = c.result_id JOIN practice_sessions s ON s.id = r.session_id "
                + "WHERE s.status = 'SCORED' AND s.started_at >= :from AND s.started_at < :to AND s.user_id <> :system"
                + sInIndustry + " GROUP BY c.code", range, rs -> {
                    String code = rs.getString("code");
                    byCode.put(code, new AnalyticsBreakdown.CriterionAverage(code, round1(rs.getBigDecimal("avg")),
                            rs.getLong("n")));
                });
        jdbc.query("SELECT AVG(r.delivery_score) AS avg, COUNT(r.delivery_score) AS n" + scored, range, rs -> {
            long n = rs.getLong("n");
            byCode.put("DELIVERY", new AnalyticsBreakdown.CriterionAverage("DELIVERY",
                    n == 0 ? null : round1(rs.getBigDecimal("avg")), n));
        });
        List<AnalyticsBreakdown.CriterionAverage> criteria = CRITERIA_ORDER.stream()
                .map(code -> byCode.getOrDefault(code, new AnalyticsBreakdown.CriterionAverage(code, null, 0)))
                .toList();

        List<AnalyticsBreakdown.ErrorCount> errors = jdbc.query("SELECT COALESCE(error_code, 'UNKNOWN') AS code, "
                + "COUNT(*) AS n FROM practice_sessions WHERE status = 'FAILED' AND started_at >= :from "
                + "AND started_at < :to AND user_id <> :system" + inIndustry + " GROUP BY code ORDER BY n DESC, code", range,
                (rs, i) -> new AnalyticsBreakdown.ErrorCount(rs.getString("code"), rs.getLong("n")));
        return new AnalyticsBreakdown(daily, criteria, errors);
    }

    @Transactional(readOnly = true)
    public UserActivity userActivity(UUID userId) {
        List<Map<String, Object>> users = jdbc.queryForList("SELECT full_name, email, role, status, created_at FROM users WHERE id = :id",
                Map.of("id", userId));
        if (users.isEmpty() || SystemAccount.isSystem(userId)) {
            throw new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy người dùng");
        }
        Map<String, Object> s = jdbc.queryForMap("SELECT COUNT(*) AS total, "
                + "AVG(total_score) FILTER (WHERE status = 'SCORED') AS avg_score, MAX(started_at) AS last_at "
                + "FROM practice_sessions WHERE user_id = :id", Map.of("id", userId));
        List<AdminRecentSession> recent = jdbc.query("SELECT s.id, q.content, q.industry, q.question_type, s.status, "
                + "s.total_score, s.started_at FROM practice_sessions s JOIN questions q ON q.id = s.question_id "
                + "WHERE s.user_id = :id ORDER BY s.started_at DESC LIMIT :limit",
                new MapSqlParameterSource("id", userId).addValue("limit", RECENT_SESSIONS),
                (rs, i) -> new AdminRecentSession(rs.getObject("id", UUID.class), rs.getString("content"),
                        rs.getString("industry"), rs.getString("question_type"), rs.getString("status"),
                        rs.getBigDecimal("total_score"), rs.getTimestamp("started_at").toInstant()));
        List<String> roleCodes = jdbc.queryForList("SELECT r.code FROM user_roles ur JOIN roles r ON r.id = ur.role_id "
                + "WHERE ur.user_id = :id ORDER BY r.code", Map.of("id", userId), String.class);
        Map<String, Object> u = users.get(0);
        return new UserActivity(userId, (String) u.get("full_name"), (String) u.get("email"), (String) u.get("role"),
                (String) u.get("status"), toInstant(u.get("created_at")), ((Number) s.get("total")).longValue(),
                round((BigDecimal) s.get("avg_score")), toInstant(s.get("last_at")), recent, roleCodes);
    }

    /**
     * CSV báo cáo theo người dùng trong khoảng ngày; có BOM để Excel đọc đúng tiếng Việt, ô được chống formula injection.
     * Có industry thì chỉ đếm phiên của ngành đó và chỉ liệt kê người đã luyện ngành đó trong khoảng.
     */
    @Transactional(readOnly = true)
    public String exportCsv(LocalDate from, LocalDate to, String industry) {
        MapSqlParameterSource params = range(from, to).addValue("system", SystemAccount.ID);
        String sInIndustry = industryScope(params, industry, "s.question_id");
        StringBuilder csv = new StringBuilder("﻿");
        csv.append("Họ tên,Email,Số phiên,Số phiên đã chấm,Điểm trung bình,Lần luyện tập gần nhất\r\n");
        jdbc.query("SELECT u.full_name, u.email, COUNT(s.id) AS total, "
                + "COUNT(s.id) FILTER (WHERE s.status = 'SCORED') AS scored, "
                + "AVG(s.total_score) FILTER (WHERE s.status = 'SCORED') AS avg_score, MAX(s.started_at) AS last_at "
                + "FROM users u LEFT JOIN practice_sessions s ON s.user_id = u.id "
                + "AND s.started_at >= :from AND s.started_at < :to" + sInIndustry + " WHERE u.id <> :system GROUP BY u.id"
                + (industry == null ? "" : " HAVING COUNT(s.id) > 0") + " ORDER BY u.email",
                params,
                rs -> {
                    BigDecimal avg = round(rs.getBigDecimal("avg_score"));
                    Timestamp last = rs.getTimestamp("last_at");
                    csv.append(cell(rs.getString("full_name"))).append(',').append(cell(rs.getString("email")))
                            .append(',').append(rs.getLong("total")).append(',').append(rs.getLong("scored"))
                            .append(',').append(avg == null ? "" : avg.toPlainString()).append(',')
                            .append(last == null ? "" : last.toInstant()).append("\r\n");
                });
        return csv.toString();
    }

    /**
     * Điều kiện " AND <column> IN (câu hỏi thuộc ngành)" và tham số :industry; rỗng khi không lọc ngành. Ngành không có
     * trong danh mục trả 400 thay vì số liệu 0 dễ gây hiểu lầm.
     */
    private static String industryScope(MapSqlParameterSource params, String industry, String column) {
        if (industry == null) {
            return "";
        }
        if (!Taxonomy.isIndustry(industry)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("industry", "Ngành không có trong danh mục")));
        }
        params.addValue("industry", industry);
        return " AND " + column + " IN (SELECT id FROM questions WHERE industry = :industry)";
    }

    private MapSqlParameterSource range(LocalDate from, LocalDate to) {
        if (from != null && to != null && from.isAfter(to)) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("from", "from không được sau to")));
        }
        Instant start = from == null ? MIN : from.atStartOfDay(zone).toInstant();
        Instant end = to == null ? MAX : to.plusDays(1).atStartOfDay(zone).toInstant();
        return new MapSqlParameterSource().addValue("from", Timestamp.from(start)).addValue("to", Timestamp.from(end));
    }

    private static BigDecimal round1(BigDecimal value) {
        return value == null ? null : value.setScale(1, RoundingMode.HALF_UP);
    }

    private static BigDecimal round(BigDecimal value) {
        return value == null ? null : value.setScale(2, RoundingMode.HALF_UP);
    }

    private static Instant toInstant(Object timestamp) {
        return timestamp == null ? null : ((Timestamp) timestamp).toInstant();
    }

    /** Escape theo RFC 4180; ô bắt đầu bằng = + - @ bị Excel coi là công thức nên thêm dấu nháy đơn phía trước. */
    static String cell(String value) {
        String text = value == null ? "" : value;
        if (!text.isEmpty() && "=+-@\t\r".indexOf(text.charAt(0)) >= 0) {
            text = "'" + text;
        }
        return "\"" + text.replace("\"", "\"\"") + "\"";
    }
}
