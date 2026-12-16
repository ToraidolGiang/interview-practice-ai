package com.example.interviewpractice.service;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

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
 * Thông báo cho ứng viên: admin tạo, sửa, xoá; ứng viên đăng nhập thấy các thông báo đang bật và trong khoảng thời
 * gian (mốc trống là không giới hạn phía đó). Mỗi thao tác ghi nhật ký (entityType ANNOUNCEMENT).
 */
@Service
public class AnnouncementService {

    static final String AUDIT_ENTITY = "ANNOUNCEMENT";
    private static final int MAX_LIST = 100;
    private static final String SHOWING = "(a.active AND (a.starts_at IS NULL OR a.starts_at <= :now) "
            + "AND (a.ends_at IS NULL OR a.ends_at > :now))";

    private final NamedParameterJdbcTemplate jdbc;
    private final AuditService auditService;
    private final Clock clock;

    public AnnouncementService(NamedParameterJdbcTemplate jdbc, AuditService auditService, Clock clock) {
        this.jdbc = jdbc;
        this.auditService = auditService;
        this.clock = clock;
    }

    @Transactional(readOnly = true)
    public List<OperationsDtos.Announcement> list() {
        return jdbc.query("SELECT a.*, u.full_name, " + SHOWING + " AS showing FROM announcements a "
                + "JOIN users u ON u.id = a.created_by ORDER BY a.created_at DESC LIMIT " + MAX_LIST,
                new MapSqlParameterSource("now", Timestamp.from(clock.instant())),
                (rs, i) -> new OperationsDtos.Announcement(rs.getObject("id", UUID.class), rs.getString("message"),
                        rs.getString("level"), rs.getBoolean("active"), instant(rs.getTimestamp("starts_at")),
                        instant(rs.getTimestamp("ends_at")), rs.getString("full_name"),
                        instant(rs.getTimestamp("created_at")), instant(rs.getTimestamp("updated_at")),
                        rs.getBoolean("showing")));
    }

    @Transactional(readOnly = true)
    public List<OperationsDtos.ActiveAnnouncement> active() {
        return jdbc.query("SELECT a.id, a.message, a.level FROM announcements a WHERE " + SHOWING
                + " ORDER BY CASE a.level WHEN 'WARNING' THEN 0 ELSE 1 END, a.created_at DESC LIMIT 3",
                new MapSqlParameterSource("now", Timestamp.from(clock.instant())),
                (rs, i) -> new OperationsDtos.ActiveAnnouncement(rs.getObject("id", UUID.class),
                        rs.getString("message"), rs.getString("level")));
    }

    @Transactional
    public OperationsDtos.Announcement create(OperationsDtos.AnnouncementRequest r, AuthUser admin) {
        validate(r);
        UUID id = UUID.randomUUID();
        jdbc.update("INSERT INTO announcements (id, message, level, active, starts_at, ends_at, created_by) "
                + "VALUES (:id, :message, :level, :active, :startsAt, :endsAt, :admin)",
                params(r).addValue("id", id).addValue("admin", admin.id()));
        auditService.record(admin.id(), "CREATE", AUDIT_ENTITY, id, r.message().trim(), describe(r));
        return find(id);
    }

    @Transactional
    public OperationsDtos.Announcement update(UUID id, OperationsDtos.AnnouncementRequest r, AuthUser admin) {
        validate(r);
        int n = jdbc.update("UPDATE announcements SET message = :message, level = :level, active = :active, "
                + "starts_at = :startsAt, ends_at = :endsAt, updated_at = now() WHERE id = :id",
                params(r).addValue("id", id));
        if (n == 0) {
            throw notFound();
        }
        auditService.record(admin.id(), "UPDATE", AUDIT_ENTITY, id, r.message().trim(), describe(r));
        return find(id);
    }

    @Transactional
    public void delete(UUID id, AuthUser admin) {
        List<String> message = jdbc.queryForList("SELECT message FROM announcements WHERE id = :id",
                new MapSqlParameterSource("id", id), String.class);
        if (message.isEmpty()) {
            throw notFound();
        }
        jdbc.update("DELETE FROM announcements WHERE id = :id", new MapSqlParameterSource("id", id));
        auditService.record(admin.id(), "DELETE", AUDIT_ENTITY, id, message.get(0), "Xoá thông báo");
    }

    private OperationsDtos.Announcement find(UUID id) {
        return list().stream().filter(a -> a.id().equals(id)).findFirst().orElseThrow(AnnouncementService::notFound);
    }

    private static void validate(OperationsDtos.AnnouncementRequest r) {
        if (r.startsAt() != null && r.endsAt() != null && !r.startsAt().isBefore(r.endsAt())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("endsAt", "Thời điểm kết thúc phải sau thời điểm bắt đầu")));
        }
    }

    private static MapSqlParameterSource params(OperationsDtos.AnnouncementRequest r) {
        return new MapSqlParameterSource("message", r.message().trim()).addValue("level", r.level())
                .addValue("active", r.active())
                .addValue("startsAt", r.startsAt() == null ? null : Timestamp.from(r.startsAt()))
                .addValue("endsAt", r.endsAt() == null ? null : Timestamp.from(r.endsAt()));
    }

    private static String describe(OperationsDtos.AnnouncementRequest r) {
        return ("WARNING".equals(r.level()) ? "Cảnh báo" : "Thông tin") + (r.active() ? " · đang bật" : " · tắt");
    }

    private static Instant instant(Timestamp ts) {
        return ts == null ? null : ts.toInstant();
    }

    private static ApiException notFound() {
        return new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy thông báo");
    }
}
