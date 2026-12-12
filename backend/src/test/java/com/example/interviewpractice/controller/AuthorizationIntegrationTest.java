package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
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

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** AC-8: ma trận quyền theo SecurityConfig (công khai / đã đăng nhập / admin) với 3 vai trò: không token, thí sinh, admin. */
class AuthorizationIntegrationTest extends AbstractSessionApiTest {

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;

    @BeforeEach
    void createAdmin() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        adminToken = "Bearer " + jwt.generate(admin);
    }

    @AfterEach
    void removeAdmin() {
        jdbc.update("delete from users where id = ?", admin.getId());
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

    // Nhóm admin: không token 401, thí sinh 403, admin qua được bộ lọc
    @Test
    void adminQuestionListIsAdminOnly() throws Exception {
        assertThat(statusOf(get("/admin/questions"), null)).isEqualTo(401);
        assertThat(statusOf(get("/admin/questions"), ownerToken)).isEqualTo(403);
        assertThat(statusOf(get("/admin/questions"), adminToken)).isEqualTo(200);
    }

    @Test
    void adminQuestionWriteIsAdminOnly() throws Exception {
        String path = "/admin/questions/" + UUID.randomUUID();
        assertThat(statusOf(delete(path), null)).isEqualTo(401);
        assertThat(statusOf(delete(path), ownerToken)).isEqualTo(403);
        assertThat(statusOf(delete(path), adminToken)).isEqualTo(404);
        assertThat(statusOf(post("/admin/questions").contentType(MediaType.APPLICATION_JSON).content("{}"), null))
                .isEqualTo(401);
        assertThat(statusOf(post("/admin/questions").contentType(MediaType.APPLICATION_JSON).content("{}"),
                ownerToken)).isEqualTo(403);
    }

    @Test
    void adminAnalyticsIsAdminOnly() throws Exception {
        for (String path : new String[] {"/admin/analytics/overview", "/admin/analytics/export",
                "/admin/analytics/users/" + owner.getId()}) {
            assertThat(statusOf(get(path), null)).as(path).isEqualTo(401);
            assertThat(statusOf(get(path), ownerToken)).as(path).isEqualTo(403);
            assertThat(statusOf(get(path), adminToken)).as(path).isNotIn(401, 403);
        }
    }

    @Test
    void forbiddenResponseHasErrorBody() throws Exception {
        mvc.perform(get("/admin/questions").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden()).andExpect(jsonPath("$.code").value("FORBIDDEN"));
    }
}
