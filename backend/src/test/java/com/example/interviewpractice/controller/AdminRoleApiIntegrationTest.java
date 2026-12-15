package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.List;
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

/** T43: API quản lý vai trò; ma trận quyền roles.manage, quy tắc nghiệp vụ, audit, hiệu lực ngay. */
class AdminRoleApiIntegrationTest extends AbstractSessionApiTest {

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
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        if (customUser != null) {
            jdbc.update("delete from audit_logs where admin_id = ?", customUser.getId());
        }
        jdbc.update("delete from users where id = ?", admin.getId());
        if (customUser != null) {
            jdbc.update("delete from users where id = ?", customUser.getId());
        }
        jdbc.update("delete from roles where code like 'TEST_%'");
    }

    private int statusOf(MockHttpServletRequestBuilder req, String token) throws Exception {
        return mvc.perform(token == null ? req : req.header(HttpHeaders.AUTHORIZATION, token))
                .andReturn().getResponse().getStatus();
    }

    private MockHttpServletRequestBuilder setRoles(UUID id, String... codes) {
        String arr = codes.length == 0 ? "" : "\"" + String.join("\",\"", codes) + "\"";
        return put("/admin/users/" + id + "/roles").contentType(JSON).content("{\"roleCodes\":[" + arr + "]}");
    }

    private String newRole(String... permissions) {
        String code = "TEST_" + UUID.randomUUID().toString().substring(0, 8);
        jdbc.update("insert into roles (code, name) values (?, ?)", code, "Role kiểm thử");
        for (String p : permissions) {
            jdbc.update("insert into role_permissions (role_id, permission_id) select r.id, p.id from roles r, "
                    + "permissions p where r.code = ? and p.code = ?", code, p);
        }
        return code;
    }

    private String tokenWithOnly(String permission) {
        customRoleCode = newRole(permission);
        customUser = newUser();
        grantRole(customUser, customRoleCode);
        return "Bearer " + jwt.generate(customUser);
    }

    private List<String> roleCodesOf(UUID id) {
        return jdbc.queryForList("select r.code from user_roles ur join roles r on r.id = ur.role_id "
                + "where ur.user_id = ? order by r.code", String.class, id);
    }

    private String legacyRole(UUID id) {
        return jdbc.queryForObject("select role from users where id = ?", String.class, id);
    }

    private long audits(String action, UUID entityId) {
        return jdbc.queryForObject("select count(*) from audit_logs where action = ? and "
                + "entity_type = 'ROLE_ASSIGNMENT' and entity_id = ?", Long.class, action, entityId);
    }

    @Test
    void listRoles_permissionMatrix_allowsOnlyRolesManage() throws Exception {
        assertThat(statusOf(get("/admin/roles"), null)).isEqualTo(401);
        assertThat(statusOf(get("/admin/roles"), ownerToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/roles"), adminToken)).isEqualTo(200);
        assertThat(statusOf(get("/admin/roles"), tokenWithOnly("roles.manage"))).isEqualTo(200);
    }

    @Test
    void listRoles_customRoleWithOtherPermission_isForbidden() throws Exception {
        assertThat(statusOf(get("/admin/roles"), tokenWithOnly("users.lock"))).isEqualTo(403);
    }

    @Test
    void listRoles_returnsRolesWithTheirPermissions() throws Exception {
        String body = mvc.perform(get("/admin/roles").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.code=='ADMIN')].permissions.length()").value(12))
                .andExpect(jsonPath("$[?(@.code=='CANDIDATE')].permissions.length()").value(2))
                .andReturn().getResponse().getContentAsString();
        assertThat(body).contains("\"questions.read\"", "\"sessions.own\"", "\"roles.manage\"");
    }

    @Test
    void setRoles_permissionMatrix_allowsOnlyRolesManageAndDeniedWritesNothing() throws Exception {
        assertThat(statusOf(setRoles(other.getId(), "ADMIN"), null)).isEqualTo(401);
        assertThat(statusOf(setRoles(other.getId(), "ADMIN"), ownerToken)).isEqualTo(403);
        assertThat(statusOf(setRoles(other.getId(), "ADMIN"), tokenWithOnly("users.lock"))).isEqualTo(403);
        assertThat(roleCodesOf(other.getId())).isEmpty();
        assertThat(audits("ASSIGN_ROLE", other.getId())).isZero();

        assertThat(statusOf(setRoles(other.getId(), "CANDIDATE"), adminToken)).isEqualTo(200);
        assertThat(roleCodesOf(other.getId())).containsExactly("CANDIDATE");
    }

    @Test
    void setRoles_customRoleOnlyRolesManage_canAssignButCannotReadUsers() throws Exception {
        String token = tokenWithOnly("roles.manage");

        assertThat(statusOf(setRoles(other.getId(), "CANDIDATE"), token)).isEqualTo(200);
        assertThat(statusOf(get("/admin/users"), token)).isEqualTo(403);
    }

    @Test
    void unmappedAdminRolePaths_stillDenied() throws Exception {
        assertThat(statusOf(put("/admin/roles").contentType(JSON).content("[]"), adminToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/users/" + other.getId() + "/roles"), adminToken)).isEqualTo(403);
    }

    @Test
    void setRoles_promotion_takesEffectOnNextRequestAndSyncsLegacyRoleAndAudits() throws Exception {
        grantRole(other, "CANDIDATE");
        assertThat(statusOf(get("/admin/roles"), otherToken)).isEqualTo(403);

        mvc.perform(setRoles(other.getId(), "CANDIDATE", "ADMIN").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.role").value("ADMIN"))
                .andExpect(jsonPath("$.roleCodes[0]").value("ADMIN"))
                .andExpect(jsonPath("$.roleCodes[1]").value("CANDIDATE"));

        assertThat(legacyRole(other.getId())).isEqualTo("ADMIN");
        assertThat(statusOf(get("/admin/roles"), otherToken)).isEqualTo(200);
        assertThat(audits("ASSIGN_ROLE", other.getId())).isEqualTo(1);
        assertThat(audits("REVOKE_ROLE", other.getId())).isZero();
        assertThat(jdbc.queryForObject("select detail from audit_logs where action = 'ASSIGN_ROLE' and entity_id = ?",
                String.class, other.getId())).isEqualTo("role=ADMIN; before=[CANDIDATE]; after=[ADMIN, CANDIDATE]");
    }

    @Test
    void setRoles_revokeAdminFromOtherAdmin_syncsLegacyToCandidateAndAuditsRevoke() throws Exception {
        other.setRole(User.Role.ADMIN);
        users.save(other);
        grantRole(other, "ADMIN");

        mvc.perform(setRoles(other.getId(), "CANDIDATE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk()).andExpect(jsonPath("$.role").value("CANDIDATE"));

        assertThat(roleCodesOf(other.getId())).containsExactly("CANDIDATE");
        assertThat(legacyRole(other.getId())).isEqualTo("CANDIDATE");
        assertThat(audits("REVOKE_ROLE", other.getId())).isEqualTo(1);
        assertThat(audits("ASSIGN_ROLE", other.getId())).isEqualTo(1);
        assertThat(statusOf(get("/admin/roles"), otherToken)).isEqualTo(403);
    }

    @Test
    void setRoles_customRoleKeepsLegacyCandidate() throws Exception {
        String code = newRole("analytics.read");

        mvc.perform(setRoles(other.getId(), code).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk()).andExpect(jsonPath("$.role").value("CANDIDATE"));

        assertThat(statusOf(get("/admin/analytics/overview"), otherToken)).isEqualTo(200);
    }

    @Test
    void setRoles_sameSet_returns200WithoutAudit() throws Exception {
        grantRole(other, "CANDIDATE");

        mvc.perform(setRoles(other.getId(), "CANDIDATE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk());

        assertThat(audits("ASSIGN_ROLE", other.getId())).isZero();
        assertThat(audits("REVOKE_ROLE", other.getId())).isZero();
    }

    @Test
    void setRoles_adminRevokesOwnAdmin_returns409AndChangesNothing() throws Exception {
        mvc.perform(setRoles(admin.getId(), "CANDIDATE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isConflict()).andExpect(jsonPath("$.code").value("CANNOT_REVOKE_OWN_ADMIN"));

        assertThat(roleCodesOf(admin.getId())).containsExactly("ADMIN");
        assertThat(legacyRole(admin.getId())).isEqualTo("ADMIN");
        assertThat(jdbc.queryForObject("select count(*) from audit_logs where admin_id = ?", Long.class,
                admin.getId())).isZero();
    }

    @Test
    void setRoles_invalidInputAndMissingTargets_returnErrorsWithoutChanges() throws Exception {
        grantRole(other, "CANDIDATE");
        for (String[] codes : new String[][] {{}, {"KHONG_CO"}, {"CANDIDATE", "KHONG_CO"}, {""}}) {
            mvc.perform(setRoles(other.getId(), codes).header(HttpHeaders.AUTHORIZATION, adminToken))
                    .andExpect(status().isBadRequest());
        }
        mvc.perform(put("/admin/users/" + other.getId() + "/roles").contentType(JSON).content("{}")
                .header(HttpHeaders.AUTHORIZATION, adminToken)).andExpect(status().isBadRequest());
        mvc.perform(setRoles(UUID.randomUUID(), "CANDIDATE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNotFound());
        mvc.perform(setRoles(SystemAccount.ID, "CANDIDATE").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNotFound());

        assertThat(roleCodesOf(other.getId())).containsExactly("CANDIDATE");
        assertThat(jdbc.queryForObject("select count(*) from audit_logs where admin_id = ?", Long.class,
                admin.getId())).isZero();
    }
}
