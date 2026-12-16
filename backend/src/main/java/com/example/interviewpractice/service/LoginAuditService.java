package com.example.interviewpractice.service;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Duration;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.OperationsDtos;
import com.example.interviewpractice.dto.PageResponse;

/**
 * Lịch sử đăng nhập của tài khoản quản trị (thành công và thất bại, kèm IP và trình duyệt) để phát hiện đăng nhập lạ.
 * Chỉ ghi cho tài khoản có role ADMIN; giữ {@value #RETENTION_DAYS} ngày. Lỗi khi ghi không làm hỏng việc đăng nhập.
 */
@Service
public class LoginAuditService {

    static final int RETENTION_DAYS = 90;
    private static final Logger log = LoggerFactory.getLogger(LoginAuditService.class);

    private final NamedParameterJdbcTemplate jdbc;
    private final Clock clock;

    public LoginAuditService(NamedParameterJdbcTemplate jdbc, Clock clock) {
        this.jdbc = jdbc;
        this.clock = clock;
    }

    /** Ghi một lượt đăng nhập nếu email là của quản trị viên; transaction riêng để không bị rollback cùng lỗi đăng nhập. */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void recordIfAdmin(String email, String outcome, String ip, String userAgent) {
        try {
            List<UUID> ids = jdbc.queryForList("SELECT id FROM users WHERE lower(email) = :email AND role = 'ADMIN'",
                    new MapSqlParameterSource("email", email.trim().toLowerCase(Locale.ROOT)), UUID.class);
            if (ids.isEmpty()) {
                return;
            }
            jdbc.update("INSERT INTO login_events (user_id, at, outcome, ip, user_agent) VALUES (:user, :at, :outcome, "
                    + ":ip, :ua)", new MapSqlParameterSource("user", ids.get(0))
                            .addValue("at", Timestamp.from(clock.instant())).addValue("outcome", outcome)
                            .addValue("ip", cut(ip, 45)).addValue("ua", cut(userAgent, 255)));
            jdbc.update("DELETE FROM login_events WHERE at < :cutoff", new MapSqlParameterSource("cutoff",
                    Timestamp.from(clock.instant().minus(Duration.ofDays(RETENTION_DAYS)))));
        } catch (RuntimeException e) {
            log.warn("Không ghi được lịch sử đăng nhập quản trị", e);
        }
    }

    @Transactional(readOnly = true)
    public PageResponse<OperationsDtos.LoginEvent> list(UUID userId, int page, int size) {
        MapSqlParameterSource p = new MapSqlParameterSource();
        String where = "";
        if (userId != null) {
            where = " WHERE e.user_id = :user";
            p.addValue("user", userId);
        }
        long total = jdbc.queryForObject("SELECT COUNT(*) FROM login_events e" + where, p, Long.class);
        p.addValue("limit", size).addValue("offset", (long) page * size);
        List<OperationsDtos.LoginEvent> rows = jdbc.query("SELECT e.*, u.full_name, u.email FROM login_events e "
                + "JOIN users u ON u.id = e.user_id" + where + " ORDER BY e.at DESC, e.id LIMIT :limit OFFSET :offset", p,
                (rs, i) -> new OperationsDtos.LoginEvent(rs.getObject("id", UUID.class), rs.getTimestamp("at").toInstant(),
                        rs.getObject("user_id", UUID.class), rs.getString("full_name"), rs.getString("email"),
                        rs.getString("outcome"), rs.getString("ip"), rs.getString("user_agent")));
        return new PageResponse<>(rows, page, size, total, (int) ((total + size - 1) / size));
    }

    private static String cut(String value, int max) {
        return value == null || value.length() <= max ? value : value.substring(0, max);
    }
}
