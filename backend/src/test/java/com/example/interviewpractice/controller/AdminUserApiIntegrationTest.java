package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;
import com.example.interviewpractice.service.SystemAccount;

/** T18 (AC-24, 26, 27, 29, 30): danh sách, khoá/mở khoá người dùng; ma trận quyền; audit; khoá có hiệu lực ngay. */
class AdminUserApiIntegrationTest extends AbstractSessionApiTest {

    private static final String JSON = MediaType.APPLICATION_JSON_VALUE;

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;
    private User customUser;
    private String customRoleCode;

    @BeforeEach
    void createAdmin() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
    }

    @AfterEach
    void removeData() {
        jdbc.update("delete from audit_logs where admin_id in (?, ?)", admin.getId(),
                customUser == null ? admin.getId() : customUser.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
        if (customUser != null) {
            jdbc.update("delete from users where id = ?", customUser.getId());
            jdbc.update("delete from roles where code = ?", customRoleCode);
        }
    }

    private int statusOf(MockHttpServletRequestBuilder req, String token) throws Exception {
        return mvc.perform(token == null ? req : req.header(HttpHeaders.AUTHORIZATION, token))
                .andReturn().getResponse().getStatus();
    }

    private MockHttpServletRequestBuilder lock(UUID id, String status) {
        return patch("/admin/users/" + id + "/status").contentType(JSON).content("{\"status\":\"" + status + "\"}");
    }

    private String tokenWithCustomRole(String permission) {
        customRoleCode = "TEST_" + UUID.randomUUID().toString().substring(0, 8);
        jdbc.update("insert into roles (code, name) values (?, ?)", customRoleCode, "Role kiểm thử");
        jdbc.update("insert into role_permissions (role_id, permission_id) select r.id, p.id from roles r, "
                + "permissions p where r.code = ? and p.code = ?", customRoleCode, permission);
        customUser = newUser();
        grantRole(customUser, customRoleCode);
        return "Bearer " + jwt.generate(customUser);
    }

    private long audits(String action, UUID entityId) {
        return jdbc.queryForObject("select count(*) from audit_logs where action = ? and entity_type = 'USER' "
                + "and entity_id = ?", Long.class, action, entityId);
    }

    private String dbStatus(UUID id) {
        return jdbc.queryForObject("select status from users where id = ?", String.class, id);
    }

    // Ma trận quyền: {không token, CANDIDATE, admin, role chỉ users.read, role chỉ users.lock} x 2 endpoint
    @Test
    void list_permissionMatrix_allowsOnlyUsersRead() throws Exception {
        assertThat(statusOf(get("/admin/users"), null)).isEqualTo(401);
        assertThat(statusOf(get("/admin/users"), ownerToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/users"), adminToken)).isEqualTo(200);
        assertThat(statusOf(get("/admin/users"), tokenWithCustomRole("users.read"))).isEqualTo(200);
    }

    @Test
    void list_customRoleOnlyUsersLock_isForbidden() throws Exception {
        assertThat(statusOf(get("/admin/users"), tokenWithCustomRole("users.lock"))).isEqualTo(403);
    }

    @Test
    void changeStatus_permissionMatrix_allowsOnlyUsersLock() throws Exception {
        assertThat(statusOf(lock(other.getId(), "LOCKED"), null)).isEqualTo(401);
        assertThat(statusOf(lock(other.getId(), "LOCKED"), ownerToken)).isEqualTo(403);
        assertThat(statusOf(lock(other.getId(), "LOCKED"), tokenWithCustomRole("users.read"))).isEqualTo(403);
        assertThat(dbStatus(other.getId())).isEqualTo("ACTIVE");
        assertThat(audits("LOCK", other.getId())).isZero();

        assertThat(statusOf(lock(other.getId(), "LOCKED"), adminToken)).isEqualTo(200);
        assertThat(audits("LOCK", other.getId())).isEqualTo(1);
    }

    @Test
    void changeStatus_customRoleOnlyUsersLock_canLock() throws Exception {
        String token = tokenWithCustomRole("users.lock");

        assertThat(statusOf(lock(other.getId(), "LOCKED"), token)).isEqualTo(200);
        assertThat(dbStatus(other.getId())).isEqualTo("LOCKED");
        assertThat(statusOf(get("/admin/users"), token)).isEqualTo(403);
    }

    @Test
    void unmappedAdminUsersPaths_stillDenied() throws Exception {
        assertThat(statusOf(patch("/admin/users").contentType(JSON).content("{}"), adminToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/users/" + other.getId() + "/status"), adminToken)).isEqualTo(403);
    }

    @Test
    void list_hidesSystemAccountAndFiltersByQAndStatus() throws Exception {
        jdbc.update("update users set full_name = ? where id = ?", "Zed_Tim%Kiem", other.getId());
        jdbc.update("update users set status = 'LOCKED' where id = ?", other.getId());

        mvc.perform(get("/admin/users").param("q", "zed_tim%").param("status", "LOCKED").param("size", "5")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.content[0].id").value(other.getId().toString()))
                .andExpect(jsonPath("$.content[0].totalSessions").value(0))
                .andExpect(jsonPath("$.content[0].averageScore").doesNotExist())
                .andExpect(jsonPath("$.content[0].lastPracticeAt").doesNotExist());
        // _ và % là ký tự thường, không phải ký tự đại diện: "zed.tim" không khớp "Zed_Tim"
        mvc.perform(get("/admin/users").param("q", "zed.tim").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(0));
        String body = mvc.perform(get("/admin/users").param("size", "100").param("q", "system")
                .header(HttpHeaders.AUTHORIZATION, adminToken)).andReturn().getResponse().getContentAsString();
        assertThat(body).doesNotContain(SystemAccount.ID.toString());
    }

    @Test
    void list_sortsRecentPracticeFirstAndPracticeLessLast() throws Exception {
        newSession(owner, com.example.interviewpractice.entity.PracticeSession.Status.CREATED);
        jdbc.update("update users set full_name = ? where id in (?, ?)", "Sap-Xep-Rieng", owner.getId(),
                other.getId());

        mvc.perform(get("/admin/users").param("q", "Sap-Xep-Rieng").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.content[0].id").value(owner.getId().toString()))
                .andExpect(jsonPath("$.content[0].totalSessions").value(1))
                .andExpect(jsonPath("$.content[1].id").value(other.getId().toString()));
    }

    @Test
    void list_invalidParams_return400() throws Exception {
        for (String[] p : new String[][] {{"status", "BLAH"}, {"size", "0"}, {"size", "101"}, {"page", "-1"}}) {
            mvc.perform(get("/admin/users").param(p[0], p[1]).header(HttpHeaders.AUTHORIZATION, adminToken))
                    .andExpect(status().isBadRequest());
        }
    }

    @Test
    void changeStatus_lockedUserOldTokenGets401_thenUnlockRestoresAndClearsTemporaryLock()
            throws Exception {
        jdbc.update("update users set failed_login_count = 4, locked_until = now() + interval '10 minutes' "
                + "where id = ?", other.getId());
        assertThat(statusOf(get("/history"), otherToken)).isEqualTo(200);

        mvc.perform(lock(other.getId(), "LOCKED").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk()).andExpect(jsonPath("$.status").value("LOCKED"));
        assertThat(statusOf(get("/history"), otherToken)).isEqualTo(401);

        mvc.perform(lock(other.getId(), "ACTIVE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk()).andExpect(jsonPath("$.status").value("ACTIVE"));
        assertThat(statusOf(get("/history"), otherToken)).isEqualTo(200);
        assertThat(jdbc.queryForObject("select failed_login_count from users where id = ?", Integer.class,
                other.getId())).isZero();
        assertThat(jdbc.queryForObject("select locked_until from users where id = ?", java.sql.Timestamp.class,
                other.getId())).isNull();
        assertThat(audits("LOCK", other.getId())).isEqualTo(1);
        assertThat(audits("UNLOCK", other.getId())).isEqualTo(1);
    }

    @Test
    void changeStatus_sameStatus_returns200WithoutAudit() throws Exception {
        mvc.perform(lock(other.getId(), "ACTIVE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk());
        assertThat(audits("UNLOCK", other.getId())).isZero();
    }

    @Test
    void changeStatus_businessErrors_returnExpectedCodesAndWriteNoAudit() throws Exception {
        mvc.perform(lock(admin.getId(), "LOCKED").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.code").value("CANNOT_LOCK_SELF"));

        grantRole(other, "ADMIN");
        mvc.perform(lock(other.getId(), "LOCKED").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.code").value("CANNOT_LOCK_ADMIN"));

        mvc.perform(lock(UUID.randomUUID(), "LOCKED").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNotFound());
        mvc.perform(lock(SystemAccount.ID, "ACTIVE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNotFound());

        assertThat(jdbc.queryForObject("select count(*) from audit_logs where admin_id = ?", Long.class,
                admin.getId())).isZero();
        assertThat(dbStatus(admin.getId())).isEqualTo("ACTIVE");
        assertThat(dbStatus(other.getId())).isEqualTo("ACTIVE");
    }

    @Test
    void changeStatus_invalidBody_returns400() throws Exception {
        for (String body : new String[] {"{\"status\":\"BANNED\"}", "{}", "{\"status\":null}"}) {
            mvc.perform(patch("/admin/users/" + other.getId() + "/status").contentType(JSON).content(body)
                    .header(HttpHeaders.AUTHORIZATION, adminToken)).andExpect(status().isBadRequest());
        }
        assertThat(dbStatus(other.getId())).isEqualTo("ACTIVE");
    }
}
