package com.example.interviewpractice.service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.Timestamp;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.interviewpractice.dto.AdminUserItem;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.UserDto;
import com.example.interviewpractice.entity.Role;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;

/** Quản trị người dùng (UC9): danh sách và khoá/mở khoá; mỗi lần đổi thật ghi AuditLog trong cùng transaction. */
@Service
public class AdminUserService {

    static final String ENTITY_TYPE = "USER";

    private final UserRepository users;
    private final AuditService auditService;
    private final NamedParameterJdbcTemplate jdbc;

    public AdminUserService(UserRepository users, AuditService auditService, NamedParameterJdbcTemplate jdbc) {
        this.users = users;
        this.auditService = auditService;
        this.jdbc = jdbc;
    }

    /** Không trả tài khoản "Hệ thống"; người luyện gần nhất trước, người chưa luyện cuối; q khớp họ tên hoặc email. */
    @Transactional(readOnly = true)
    public PageResponse<AdminUserItem> list(String q, User.Status status, int page, int size) {
        MapSqlParameterSource params = new MapSqlParameterSource("system", SystemAccount.ID);
        StringBuilder where = new StringBuilder(" WHERE u.id <> :system");
        if (status != null) {
            where.append(" AND u.status = :status");
            params.addValue("status", status.name());
        }
        String keyword = q == null ? "" : q.trim();
        if (!keyword.isEmpty()) {
            where.append(" AND (u.full_name ILIKE :like ESCAPE '\\' OR u.email ILIKE :like ESCAPE '\\')");
            params.addValue("like", "%" + escapeLike(keyword) + "%");
        }
        long total = jdbc.queryForObject("SELECT COUNT(*) FROM users u" + where, params, Long.class);
        params.addValue("limit", size).addValue("offset", (long) page * size);
        var rows = jdbc.query("SELECT u.id, u.full_name, u.email, u.role, u.status, u.created_at, "
                + "COUNT(s.id) AS total, AVG(s.total_score) FILTER (WHERE s.status = 'SCORED') AS avg_score, "
                + "MAX(s.started_at) AS last_at FROM users u LEFT JOIN practice_sessions s ON s.user_id = u.id"
                + where + " GROUP BY u.id ORDER BY last_at DESC NULLS LAST, u.id LIMIT :limit OFFSET :offset",
                params, (rs, i) -> {
                    BigDecimal avg = rs.getBigDecimal("avg_score");
                    Timestamp last = rs.getTimestamp("last_at");
                    return new AdminUserItem(rs.getObject("id", UUID.class), rs.getString("full_name"),
                            rs.getString("email"), rs.getString("role"), rs.getString("status"),
                            rs.getTimestamp("created_at").toInstant(), rs.getLong("total"),
                            avg == null ? null : avg.setScale(2, RoundingMode.HALF_UP),
                            last == null ? null : last.toInstant());
                });
        return new PageResponse<>(rows, page, size, total, (int) ((total + size - 1) / size));
    }

    /**
     * Thứ tự kiểm: không tồn tại hoặc là "Hệ thống" (404), khoá chính mình (409 CANNOT_LOCK_SELF), khoá người có
     * role ADMIN (409 CANNOT_LOCK_ADMIN). Hai lỗi 409 chỉ áp dụng khi yêu cầu LOCKED; mở khoá không bị chặn.
     * Đặt đúng trạng thái đang có: 200, không ghi log; mở khoá luôn xoá khoá tạm do sai mật khẩu.
     */
    @Transactional
    public UserDto changeStatus(UUID userId, User.Status status, AuthUser admin) {
        User user = SystemAccount.isSystem(userId) ? null : AdminRowLocks.lockActorAndTarget(users, admin.id(), userId);
        if (user == null) {
            throw new ApiException(HttpStatus.NOT_FOUND, "NOT_FOUND", "Không tìm thấy người dùng");
        }
        if (status == User.Status.LOCKED) {
            if (admin.id().equals(userId)) {
                throw new ApiException(HttpStatus.CONFLICT, "CANNOT_LOCK_SELF", "Không thể khóa chính tài khoản của bạn");
            }
            if (user.getRoles().stream().anyMatch(r -> Role.ADMIN.equals(r.getCode()))) {
                throw new ApiException(HttpStatus.CONFLICT, "CANNOT_LOCK_ADMIN", "Không thể khóa quản trị viên khác");
            }
        }
        boolean changed = user.getStatus() != status;
        if (status == User.Status.ACTIVE) {
            user.setLockedUntil(null);
            user.setFailedLoginCount(0);
        }
        user.setStatus(status);
        users.saveAndFlush(user);
        if (changed) {
            boolean locking = status == User.Status.LOCKED;
            auditService.record(admin.id(), locking ? "LOCK" : "UNLOCK", ENTITY_TYPE, userId, user.getEmail(),
                    locking ? "Hoạt động → Đã khoá" : "Đã khoá → Hoạt động");
        }
        return UserDto.from(user);
    }

    private static String escapeLike(String value) {
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_");
    }
}
