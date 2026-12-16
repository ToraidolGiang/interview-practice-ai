package com.example.interviewpractice.service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.sql.Timestamp;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import com.example.interviewpractice.dto.AdminUserItem;
import com.example.interviewpractice.dto.ErrorResponse;
import com.example.interviewpractice.dto.PageResponse;
import com.example.interviewpractice.dto.UserDto;
import com.example.interviewpractice.entity.Role;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.exception.ApiException;
import com.example.interviewpractice.repository.UserRepository;
import com.example.interviewpractice.security.AuthUser;
import com.example.interviewpractice.util.CsvCells;

/** Quản trị người dùng (UC9): danh sách và khoá/mở khoá; mỗi lần đổi thật ghi AuditLog trong cùng transaction. */
@Service
public class AdminUserService {

    static final String ENTITY_TYPE = "USER";

    private final UserRepository users;
    private final AuditService auditService;
    private final NamedParameterJdbcTemplate jdbc;
    private final PasswordResetService passwordReset;
    private final TransactionTemplate tx;
    private final ZoneId zone;

    public AdminUserService(UserRepository users, AuditService auditService, NamedParameterJdbcTemplate jdbc,
            PasswordResetService passwordReset, TransactionTemplate tx, @Value("${app.scoring.day-zone}") String dayZone) {
        this.users = users;
        this.auditService = auditService;
        this.jdbc = jdbc;
        this.passwordReset = passwordReset;
        this.tx = tx;
        this.zone = ZoneId.of(dayZone);
    }

    /**
     * Bộ lọc danh sách; trường null thì không lọc. practiced: true chỉ người đã có phiên, false chỉ người chưa có.
     * createdFrom/createdTo: ngày đăng ký (ngày lịch theo app.scoring.day-zone, tính cả hai đầu).
     */
    public record Filter(String q, User.Status status, User.Role role, Boolean practiced, LocalDate createdFrom,
            LocalDate createdTo) {

        public static Filter of(String q, User.Status status) {
            return new Filter(q, status, null, null, null, null);
        }
    }

    /** Cột sắp xếp được phép (khoá là tham số sort, giá trị là biểu thức SQL); null hoặc lạ thì 400. */
    private static final Map<String, String> SORTS = Map.of(
            "name", "u.full_name", "email", "u.email", "createdAt", "u.created_at", "sessions", "total",
            "score", "avg_score", "lastPractice", "last_at");

    /**
     * Không trả tài khoản "Hệ thống"; q khớp họ tên hoặc email. Mặc định người luyện gần nhất trước, người chưa luyện
     * cuối; sort/dir sắp theo cột khác (giá trị trống luôn ở cuối).
     */
    @Transactional(readOnly = true)
    public PageResponse<AdminUserItem> list(Filter filter, String sort, String dir, int page, int size) {
        MapSqlParameterSource params = new MapSqlParameterSource("system", SystemAccount.ID);
        String where = where(filter, params);
        String order = orderBy(sort, dir);
        long total = jdbc.queryForObject("SELECT COUNT(*) FROM users u" + where, params, Long.class);
        params.addValue("limit", size).addValue("offset", (long) page * size);
        var rows = jdbc.query(SELECT_ITEMS + where + " GROUP BY u.id ORDER BY " + order + " LIMIT :limit OFFSET :offset",
                params, (rs, i) -> item(rs));
        return new PageResponse<>(rows, page, size, total, (int) ((total + size - 1) / size));
    }

    /** Giữ chữ ký cũ cho nơi chỉ lọc theo từ khoá và trạng thái. */
    @Transactional(readOnly = true)
    public PageResponse<AdminUserItem> list(String q, User.Status status, int page, int size) {
        return list(Filter.of(q, status), null, null, page, size);
    }

    /** Tối đa số dòng xuất CSV một lần. */
    static final int MAX_EXPORT = 20_000;

    /** CSV danh sách người dùng theo bộ lọc và thứ tự đang chọn; có BOM cho Excel, ô chống formula injection. */
    @Transactional(readOnly = true)
    public String exportCsv(Filter filter, String sort, String dir) {
        MapSqlParameterSource params = new MapSqlParameterSource("system", SystemAccount.ID);
        String where = where(filter, params);
        String order = orderBy(sort, dir);
        long total = jdbc.queryForObject("SELECT COUNT(*) FROM users u" + where, params, Long.class);
        if (total > MAX_EXPORT) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("filter", "Quá " + MAX_EXPORT + " người, hãy lọc bớt")));
        }
        StringBuilder csv = new StringBuilder("\uFEFF");
        csv.append("Họ tên,Email,Vai trò,Trạng thái,Ngày đăng ký,Số phiên,Điểm trung bình,Luyện gần nhất\r\n");
        jdbc.query(SELECT_ITEMS + where + " GROUP BY u.id ORDER BY " + order, params, rs -> {
            AdminUserItem u = item(rs);
            csv.append(String.join(",", CsvCells.cell(u.fullName()), CsvCells.cell(u.email()),
                    CsvCells.cell("ADMIN".equals(u.role()) ? "Quản trị viên" : "Thí sinh"),
                    CsvCells.cell("LOCKED".equals(u.status()) ? "Đã khoá" : "Hoạt động"),
                    u.createdAt().atZone(zone).toLocalDate().toString(), String.valueOf(u.totalSessions()),
                    u.averageScore() == null ? "" : u.averageScore().toPlainString(),
                    u.lastPracticeAt() == null ? "" : u.lastPracticeAt().atZone(zone).toLocalDateTime().toString()))
                    .append("\r\n");
        });
        return csv.toString();
    }

    private static final String SELECT_ITEMS = "SELECT u.id, u.full_name, u.email, u.role, u.status, u.created_at, "
            + "COUNT(s.id) AS total, AVG(s.total_score) FILTER (WHERE s.status = 'SCORED') AS avg_score, "
            + "MAX(s.started_at) AS last_at FROM users u LEFT JOIN practice_sessions s ON s.user_id = u.id";

    private String where(Filter f, MapSqlParameterSource params) {
        StringBuilder where = new StringBuilder(" WHERE u.id <> :system");
        if (f.status() != null) {
            where.append(" AND u.status = :status");
            params.addValue("status", f.status().name());
        }
        if (f.role() != null) {
            where.append(" AND u.role = :role");
            params.addValue("role", f.role().name());
        }
        if (f.practiced() != null) {
            where.append(f.practiced() ? " AND" : " AND NOT")
                    .append(" EXISTS (SELECT 1 FROM practice_sessions p WHERE p.user_id = u.id)");
        }
        if (f.createdFrom() != null && f.createdTo() != null && f.createdFrom().isAfter(f.createdTo())) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("createdFrom", "Ngày bắt đầu không được sau ngày kết thúc")));
        }
        if (f.createdFrom() != null) {
            where.append(" AND u.created_at >= :createdFrom");
            params.addValue("createdFrom", Timestamp.from(f.createdFrom().atStartOfDay(zone).toInstant()));
        }
        if (f.createdTo() != null) {
            where.append(" AND u.created_at < :createdTo");
            params.addValue("createdTo", Timestamp.from(f.createdTo().plusDays(1).atStartOfDay(zone).toInstant()));
        }
        String keyword = f.q() == null ? "" : f.q().trim();
        if (!keyword.isEmpty()) {
            where.append(" AND (u.full_name ILIKE :like ESCAPE '\\' OR u.email ILIKE :like ESCAPE '\\')");
            params.addValue("like", "%" + escapeLike(keyword) + "%");
        }
        return where.toString();
    }

    private static String orderBy(String sort, String dir) {
        if (sort == null || sort.isBlank()) {
            return "last_at DESC NULLS LAST, u.id";
        }
        String column = SORTS.get(sort);
        if (column == null) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "VALIDATION_ERROR", "Dữ liệu không hợp lệ",
                    List.of(new ErrorResponse.FieldError("sort", "Cột sắp xếp không hợp lệ")));
        }
        boolean desc = "desc".equalsIgnoreCase(dir);
        return column + (desc ? " DESC" : " ASC") + " NULLS LAST, u.id";
    }

    private static AdminUserItem item(java.sql.ResultSet rs) throws java.sql.SQLException {
        BigDecimal avg = rs.getBigDecimal("avg_score");
        Timestamp last = rs.getTimestamp("last_at");
        return new AdminUserItem(rs.getObject("id", UUID.class), rs.getString("full_name"),
                rs.getString("email"), rs.getString("role"), rs.getString("status"),
                rs.getTimestamp("created_at").toInstant(), rs.getLong("total"),
                avg == null ? null : avg.setScale(2, RoundingMode.HALF_UP),
                last == null ? null : last.toInstant());
    }

    /** Kết quả khoá/mở khoá hàng loạt; skipped liệt kê email và lý do bị bỏ qua (admin, chính mình). */
    public record BulkStatusResult(int changed, int unchanged, int notFound, List<Skipped> skipped) {
        public record Skipped(String email, String reason) {
        }
    }

    /**
     * Khoá hoặc mở khoá nhiều tài khoản, mỗi tài khoản một transaction với cùng quy tắc như từng người (không khoá
     * admin hay chính mình). Lỗi 409 của một người được ghi vào skipped, không huỷ những người khác.
     */
    public BulkStatusResult bulkStatus(List<UUID> ids, User.Status status, AuthUser admin) {
        int changed = 0;
        int unchanged = 0;
        int notFound = 0;
        List<BulkStatusResult.Skipped> skipped = new ArrayList<>();
        for (UUID id : new LinkedHashSet<>(ids)) {
            try {
                Boolean didChange = tx.execute(st -> {
                    User before = users.findById(id).orElse(null);
                    User.Status old = before == null ? null : before.getStatus();
                    changeStatus(id, status, admin);
                    return old != status;
                });
                if (Boolean.TRUE.equals(didChange)) {
                    changed++;
                } else {
                    unchanged++;
                }
            } catch (ApiException e) {
                if (e.getStatus() == HttpStatus.NOT_FOUND) {
                    notFound++;
                } else {
                    String email = users.findById(id).map(User::getEmail).orElse(id.toString());
                    skipped.add(new BulkStatusResult.Skipped(email, e.getMessage()));
                }
            }
        }
        return new BulkStatusResult(changed, unchanged, notFound, skipped);
    }

    /** Gửi email đặt lại mật khẩu cho người dùng; ghi nhật ký SEND_RESET khi email thật sự được gửi. */
    @Transactional
    public PasswordResetService.AdminSendOutcome sendPasswordReset(UUID userId, AuthUser admin) {
        PasswordResetService.AdminSendOutcome outcome = passwordReset.sendForAdmin(userId);
        if (outcome == PasswordResetService.AdminSendOutcome.SENT) {
            String email = users.findById(userId).map(User::getEmail).orElse(null);
            auditService.record(admin.id(), "SEND_RESET", ENTITY_TYPE, userId, email,
                    "Gửi email đặt lại mật khẩu");
        }
        return outcome;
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
