package com.example.interviewpractice.security;

/**
 * Mã permission (tainguyen.hanhdong), khớp bảng permissions trong V6__rbac.sql. Là nơi duy nhất khai báo
 * chuỗi quyền; SecurityConfig dùng các hằng này để gắn quyền vào đường dẫn.
 */
public final class Permissions {

    public static final String QUESTIONS_READ = "questions.read";
    public static final String QUESTIONS_WRITE = "questions.write";
    public static final String QUESTIONS_RESTORE = "questions.restore";
    public static final String ANALYTICS_READ = "analytics.read";
    public static final String USERS_READ = "users.read";
    public static final String USERS_LOCK = "users.lock";
    public static final String USERS_RESET = "users.reset";
    public static final String OPERATIONS_MANAGE = "operations.manage";
    public static final String ROLES_MANAGE = "roles.manage";
    public static final String SESSIONS_OWN = "sessions.own";
    public static final String AUDIT_READ = "audit.read";
    public static final String SCORING_READ = "scoring.read";
    public static final String MONITORING_READ = "monitoring.read";
    public static final String SCORING_RETRY = "scoring.retry";

    private Permissions() {
    }
}
