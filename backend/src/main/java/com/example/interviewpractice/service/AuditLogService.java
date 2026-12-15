package com.example.interviewpractice.service;

import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.AuditActor;
import com.example.interviewpractice.dto.AuditLogItem;
import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.exception.ApiException;

/**
 * Đọc Nhật ký thao tác quản trị (chỉ xem, không sửa/xoá). Khoảng [from, to] là ngày lịch theo app.scoring.day-zone
 * như trang Tổng quan. Dòng cũ chưa có entity_label thì lấy nội dung câu hỏi / email hiện tại nếu đối tượng còn.
 */
@Service
public class AuditLogService {

    /** Hành động hợp lệ cho tham số action; giá trị lạ trả 400 thay vì danh sách rỗng khó hiểu. */
    public static final Set<String> ACTIONS = Set.of("CREATE", "UPDATE", "HIDE", "RESTORE", "DELETE", "LOCK",
            "UNLOCK", "ASSIGN_ROLE", "REVOKE_ROLE", "RETRY_SCORING", "SEND_RESET");

    private static final String LABEL = "COALESCE(a.entity_label, q.content, t.email)";
    private static final String FROM = " FROM audit_logs a JOIN users u ON u.id = a.admin_id"
            + " LEFT JOIN questions q ON a.entity_type = 'QUESTION' AND q.id = a.entity_id"
            + " LEFT JOIN users t ON a.entity_type IN ('USER', 'ROLE_ASSIGNMENT') AND t.id = a.entity_id";

    private final NamedParameterJdbcTemplate jdbc;
    private final ZoneId zone;

    public AuditLogService(NamedParameterJdbcTemplate jdbc, @Value("${app.scoring.day-zone}") String dayZone) {
        this.jdbc = jdbc;
        this.zone = ZoneId.of(dayZone);
    }

    /**
     * Mới nhất trước; q khớp nhãn đối tượng (nội dung câu hỏi, email), không phân biệt hoa thường; entityId lọc lịch sử
     * của một đối tượng (vd một câu hỏi).
     */
    @Transactional(readOnly = true)
    public PageResponse<AuditLogItem> list(String q, String action, UUID adminId, UUID entityId, LocalDate from,
            LocalDate to, int page, int size) {
        if (from != null && to != null && from.isAfter(to)) {
            throw invalid("from", "from không được sau to");
        }
        MapSqlParameterSource params = new MapSqlParameterSource();
        StringBuilder where = new StringBuilder(" WHERE 1 = 1");
        if (action != null) {
            if (!ACTIONS.contains(action)) {
                throw invalid("action", "Hành động không hợp lệ");
            }
            where.append(" AND a.action = :action");
            params.addValue("action", action);
        }
        if (entityId != null) {
            where.append(" AND a.entity_id = :entityId");
            params.addValue("entityId", entityId);
        }
        if (adminId != null) {
            where.append(" AND a.admin_id = :adminId");
            params.addValue("adminId", adminId);
        }
        if (from != null) {
            where.append(" AND a.created_at >= :from");
            params.addValue("from", Timestamp.from(from.atStartOfDay(zone).toInstant()));
        }
        if (to != null) {
            where.append(" AND a.created_at < :to");
            params.addValue("to", Timestamp.from(to.plusDays(1).atStartOfDay(zone).toInstant()));
        }
        String keyword = q == null ? "" : q.trim();
        if (!keyword.isEmpty()) {
            where.append(" AND ").append(LABEL).append(" ILIKE :like ESCAPE '\\'");
            params.addValue("like", "%" + keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%");
        }
        long total = jdbc.queryForObject("SELECT COUNT(*)" + FROM + where, params, Long.class);
        params.addValue("limit", size).addValue("offset", (long) page * size);
        List<AuditLogItem> rows = jdbc.query("SELECT a.id, a.created_at, a.admin_id, u.full_name, a.action, "
                + "a.entity_type, a.entity_id, " + LABEL + " AS label, a.detail" + FROM + where
                + " ORDER BY a.created_at DESC, a.id LIMIT :limit OFFSET :offset", params,
                (rs, i) -> new AuditLogItem(rs.getObject("id", UUID.class), toInstant(rs.getTimestamp("created_at")),
                        rs.getObject("admin_id", UUID.class), rs.getString("full_name"), rs.getString("action"),
                        rs.getString("entity_type"), rs.getObject("entity_id", UUID.class), rs.getString("label"),
                        rs.getString("detail")));
        return new PageResponse<>(rows, page, size, total, (int) ((total + size - 1) / size));
    }

    /** Các quản trị viên đã có ít nhất một dòng nhật ký, theo tên. */
    @Transactional(readOnly = true)
    public List<AuditActor> actors() {
        return jdbc.query("SELECT u.id, u.full_name FROM users u WHERE EXISTS "
                + "(SELECT 1 FROM audit_logs a WHERE a.admin_id = u.id) ORDER BY u.full_name, u.id",
                new MapSqlParameterSource(),
                (rs, i) -> new AuditActor(rs.getObject("id", UUID.class), rs.getString("full_name")));
    }

    private static Instant toInstant(Timestamp ts) {
        return ts == null ? null : ts.toInstant();
    }

    private static ApiException invalid(String field, String message) {
        return new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                List.of(new ErrorResponse.FieldError(field, message)));
    }
}
