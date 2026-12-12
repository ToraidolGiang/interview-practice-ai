package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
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

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** AC-8: ma trận quyền (công khai / đã đăng nhập / theo permission của /admin/**) với: không token, thí sinh, admin, role tuỳ biến. */
class AuthorizationIntegrationTest extends AbstractSessionApiTest {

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
    void removeAdmin() {
        jdbc.update("delete from users where id = ?", admin.getId());
        if (customUser != null) {
            jdbc.update("delete from users where id = ?", customUser.getId());
            jdbc.update("delete from roles where code = ?", customRoleCode);
        }
    }

    private static MockHttpServletRequestBuilder withToken(MockHttpServletRequestBuilder req, String token) {
        return token == null ? req : req.header(HttpHeaders.AUTHORIZATION, token);
    }

    private int statusOf(MockHttpServletRequestBuilder req, String token) throws Exception {
        return mvc.perform(withToken(req, token)).andReturn().getResponse().getStatus();
    }

    // Nhóm công khai: không bao giờ bị chặn bởi bộ lọc bảo mật (body rỗng nên controller trả 400)
    @Test
    void publicAuthEndpointsAreNeverRejectedByAuthorization() throws Exception {
        String[] paths = {"/auth/register", "/auth/login", "/auth/forgot-password", "/auth/reset-password"};
        for (String path : paths) {
            for (String token : new String[] {null, ownerToken, adminToken}) {
                int code = statusOf(post(path).contentType(MediaType.APPLICATION_JSON).content("{}"), token);
                assertThat(code).as("%s với token=%s", path, token == null ? "không" : "có")
                        .isNotIn(401, 403);
            }
        }
    }

    // Nhóm đã đăng nhập: không token 401; thí sinh và admin đều qua
    @Test
    void authenticatedEndpointNeedsToken() throws Exception {
        assertThat(statusOf(get("/history"), null)).isEqualTo(401);
        assertThat(statusOf(get("/history"), ownerToken)).isEqualTo(200);
        assertThat(statusOf(get("/history"), adminToken)).isEqualTo(200);
    }

    @Test
    void questionEndpointNeedsToken() throws Exception {
        String path = "/questions/" + activeQuestion.getId();
        assertThat(statusOf(get(path), null)).isEqualTo(401);
        assertThat(statusOf(get(path), ownerToken)).isEqualTo(200);
        assertThat(statusOf(get(path), adminToken)).isEqualTo(200);
    }

    @Test
    void unauthorizedResponseHasErrorBody() throws Exception {
        mvc.perform(get("/history")).andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("UNAUTHORIZED"));
    }

    @Test
    void invalidTokenGets401() throws Exception {
        assertThat(statusOf(get("/history"), "Bearer khong-hop-le")).isEqualTo(401);
    }

    // Dữ liệu của người khác: không token 401, chủ sở hữu 200, thí sinh khác 403
    @Test
    void sessionOfAnotherUserIsDeniedButOwnerAllowed() throws Exception {
        PracticeSession session = newSession(owner, PracticeSession.Status.CREATED);
        String path = "/practice-sessions/" + session.getId();
        assertThat(statusOf(get(path), null)).isEqualTo(401);
        assertThat(statusOf(get(path), ownerToken)).isEqualTo(200);
        assertThat(statusOf(get(path), otherToken)).isEqualTo(403);
    }

    // Ma trận /admin/**: mỗi endpoint x {không token, CANDIDATE, ADMIN}. ADMIN "qua" nghĩa là không 401/403
    // (controller có thể trả 400/404 vì dữ liệu giả).
    private record AdminEndpoint(String name, java.util.function.Supplier<MockHttpServletRequestBuilder> request) {
    }

    private List<AdminEndpoint> adminEndpoints() {
        UUID id = UUID.randomUUID();
        return List.of(
                new AdminEndpoint("GET /admin/questions", () -> get("/admin/questions")),
                new AdminEndpoint("POST /admin/questions",
                        () -> post("/admin/questions").contentType(MediaType.APPLICATION_JSON).content("{}")),
                new AdminEndpoint("PUT /admin/questions/{id}", () -> put("/admin/questions/" + id)
                        .contentType(MediaType.APPLICATION_JSON).content("{}")),
                new AdminEndpoint("DELETE /admin/questions/{id}", () -> delete("/admin/questions/" + id)),
                new AdminEndpoint("POST /admin/questions/{id}/restore", () -> post("/admin/questions/" + id + "/restore")),
                new AdminEndpoint("GET /admin/analytics/overview", () -> get("/admin/analytics/overview")),
                new AdminEndpoint("GET /admin/analytics/export", () -> get("/admin/analytics/export")),
                new AdminEndpoint("GET /admin/analytics/users/{id}", () -> get("/admin/analytics/users/" + owner.getId())));
    }

    @Test
    void adminEndpointsRejectAnonymousWith401() throws Exception {
        for (AdminEndpoint e : adminEndpoints()) {
            assertThat(statusOf(e.request().get(), null)).as(e.name()).isEqualTo(401);
        }
    }

    @Test
    void adminEndpointsDenyCandidateWith403() throws Exception {
        for (AdminEndpoint e : adminEndpoints()) {
            assertThat(statusOf(e.request().get(), ownerToken)).as(e.name()).isEqualTo(403);
        }
    }

    @Test
    void adminEndpointsAllowAdmin() throws Exception {
        for (AdminEndpoint e : adminEndpoints()) {
            assertThat(statusOf(e.request().get(), adminToken)).as(e.name()).isNotIn(401, 403);
        }
        assertThat(statusOf(delete("/admin/questions/" + UUID.randomUUID()), adminToken)).isEqualTo(404);
    }

    // Role tuỳ biến chỉ có analytics.read: chứng minh kiểm theo permission chứ không theo tên role
    @Test
    void customRoleWithOnlyAnalyticsReadCanReadAnalyticsButNotWriteQuestions() throws Exception {
        String customToken = tokenWithCustomRole("analytics.read");

        assertThat(statusOf(get("/admin/analytics/overview"), customToken)).isEqualTo(200);
        assertThat(statusOf(get("/admin/analytics/export"), customToken)).isEqualTo(200);
        assertThat(statusOf(get("/admin/questions"), customToken)).isEqualTo(403);
        assertThat(statusOf(post("/admin/questions").contentType(MediaType.APPLICATION_JSON).content("{}"),
                customToken)).isEqualTo(403);
        assertThat(statusOf(delete("/admin/questions/" + UUID.randomUUID()), customToken)).isEqualTo(403);
        assertThat(statusOf(post("/admin/questions/" + UUID.randomUUID() + "/restore"), customToken)).isEqualTo(403);
    }

    @Test
    void customRoleWithOnlyQuestionsRestoreCanRestoreButNotWrite() throws Exception {
        String customToken = tokenWithCustomRole("questions.restore");

        assertThat(statusOf(post("/admin/questions/" + UUID.randomUUID() + "/restore"), customToken))
                .isNotIn(401, 403);
        assertThat(statusOf(delete("/admin/questions/" + UUID.randomUUID()), customToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/analytics/overview"), customToken)).isEqualTo(403);
    }

    @Test
    void customRoleWithOnlyQuestionsWriteCanWriteQuestionsButNotReadAnalyticsOrRestore() throws Exception {
        String customToken = tokenWithCustomRole("questions.write");

        assertThat(statusOf(get("/admin/questions"), customToken)).isEqualTo(200);
        assertThat(statusOf(get("/admin/analytics/overview"), customToken)).isEqualTo(403);
        assertThat(statusOf(post("/admin/questions/" + UUID.randomUUID() + "/restore"), customToken)).isEqualTo(403);
    }

    @Test
    void adminPathWithoutSpecificRuleIsDeniedEvenForAdmin() throws Exception {
        // denyAll cuối chuỗi: đường dẫn /admin chưa có quy tắc riêng phải 403, không được lọt qua
        assertThat(statusOf(get("/admin"), adminToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/"), adminToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/unknown"), adminToken)).isEqualTo(403);
        assertThat(statusOf(post("/admin/unknown").contentType(MediaType.APPLICATION_JSON).content("{}"), adminToken))
                .isEqualTo(403);
    }

    @Test
    void roleChangeInDatabaseTakesEffectOnNextRequest() throws Exception {
        assertThat(statusOf(get("/admin/analytics/overview"), ownerToken)).isEqualTo(403);

        grantRole(owner, "ADMIN");
        assertThat(statusOf(get("/admin/analytics/overview"), ownerToken)).isEqualTo(200);

        jdbc.update("delete from user_roles where user_id = ?", owner.getId());
        assertThat(statusOf(get("/admin/analytics/overview"), ownerToken)).isEqualTo(403);
    }

    @Test
    void lockedAdminGets401EvenWithValidToken() throws Exception {
        jdbc.update("update users set status = 'LOCKED' where id = ?", admin.getId());

        assertThat(statusOf(get("/admin/analytics/overview"), adminToken)).isEqualTo(401);
    }

    // Tạo role riêng chỉ chứa các permission đã cho, gán cho một user mới; dọn trong AfterEach
    private String tokenWithCustomRole(String... permissionCodes) {
        customRoleCode = "TEST_" + UUID.randomUUID().toString().substring(0, 8);
        jdbc.update("insert into roles (code, name) values (?, ?)", customRoleCode, "Role kiểm thử");
        for (String code : permissionCodes) {
            jdbc.update("insert into role_permissions (role_id, permission_id) select r.id, p.id from roles r, "
                    + "permissions p where r.code = ? and p.code = ?", customRoleCode, code);
        }
        customUser = newUser();
        grantRole(customUser, customRoleCode);
        return "Bearer " + jwt.generate(customUser);
    }

    @Test
    void forbiddenResponseHasErrorBody() throws Exception {
        mvc.perform(get("/admin/questions").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.code").value("FORBIDDEN"));
    }
}
