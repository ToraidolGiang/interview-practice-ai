package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;

import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** Trang Vận hành: thông báo cho ứng viên, giới hạn chấm điểm, lịch sử đăng nhập quản trị. */
class AdminOperationsIntegrationTest extends AbstractSessionApiTest {

    @Autowired
    private JwtService jwt;

    @Autowired
    private PasswordEncoder passwordEncoder;

    private User admin;
    private String adminToken;

    @BeforeEach
    void data() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
        jdbc.update("update users set password_hash = ? where id = ?", passwordEncoder.encode("matkhau-admin-123"),
                admin.getId());
    }

    @AfterEach
    void cleanUpOperations() {
        // Dọn đúng dữ liệu của test: thông báo do admin tạo, giới hạn đã sửa, nhật ký
        jdbc.update("delete from announcements where created_by = ?", admin.getId());
        jdbc.update("delete from app_settings where updated_by = ?", admin.getId());
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    private String announcement(String message, String level, boolean active, String starts, String ends) {
        return "{\"message\":\"" + message + "\",\"level\":\"" + level + "\",\"active\":" + active
                + (starts == null ? "" : ",\"startsAt\":\"" + starts + "\"")
                + (ends == null ? "" : ",\"endsAt\":\"" + ends + "\"") + "}";
    }

    @Test
    void candidatesSeeOnlyActiveAnnouncementsInTheirWindow() throws Exception {
        String tag = UUID.randomUUID().toString();
        for (String body : new String[] {
                announcement("Đang hiện " + tag, "INFO", true, null, null),
                announcement("Tắt " + tag, "INFO", false, null, null),
                announcement("Chưa tới giờ " + tag, "INFO", true, "2999-01-01T00:00:00Z", null),
                announcement("Đã hết hạn " + tag, "WARNING", true, null, "2001-01-01T00:00:00Z")}) {
            mvc.perform(post("/admin/announcements").contentType(MediaType.APPLICATION_JSON).content(body)
                    .header(HttpHeaders.AUTHORIZATION, adminToken)).andExpect(status().isCreated());
        }

        mvc.perform(get("/admin/announcements").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.message == 'Đang hiện " + tag + "')].showingNow").value(true))
                .andExpect(jsonPath("$[?(@.message == 'Tắt " + tag + "')].showingNow").value(false));

        String shown = mvc.perform(get("/announcements/active").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        assertThat(shown).contains("Đang hiện " + tag).doesNotContain("Tắt " + tag, "Chưa tới giờ " + tag,
                "Đã hết hạn " + tag);
        mvc.perform(get("/announcements/active")).andExpect(status().isUnauthorized());
    }

    @Test
    void announcementCanBeEditedAndDeletedWithAudit() throws Exception {
        String created = mvc.perform(post("/admin/announcements").contentType(MediaType.APPLICATION_JSON)
                .content(announcement("Bảo trì tối nay", "WARNING", true, null, null))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andReturn().getResponse().getContentAsString();
        String id = created.replaceAll(".*\"id\":\"([^\"]+)\".*", "$1");

        mvc.perform(put("/admin/announcements/" + id).contentType(MediaType.APPLICATION_JSON)
                .content(announcement("Bảo trì lúc 23:00", "WARNING", false, null, null))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.message").value("Bảo trì lúc 23:00"))
                .andExpect(jsonPath("$.showingNow").value(false));
        mvc.perform(delete("/admin/announcements/" + id).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNoContent());
        mvc.perform(delete("/admin/announcements/" + id).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNotFound());

        assertThat(jdbc.queryForList("select action from audit_logs where admin_id = ? and entity_type = 'ANNOUNCEMENT' "
                + "order by created_at", String.class, admin.getId())).containsExactly("CREATE", "UPDATE", "DELETE");
    }

    @Test
    void announcementValidation() throws Exception {
        mvc.perform(post("/admin/announcements").contentType(MediaType.APPLICATION_JSON)
                .content(announcement("  ", "INFO", true, null, null)).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest());
        mvc.perform(post("/admin/announcements").contentType(MediaType.APPLICATION_JSON)
                .content(announcement("Sai khoảng", "INFO", true, "2030-01-02T00:00:00Z", "2030-01-01T00:00:00Z"))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("endsAt"));
        mvc.perform(post("/admin/announcements").contentType(MediaType.APPLICATION_JSON)
                .content(announcement("Không phải admin", "INFO", true, null, null))
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void limitsCanBeChangedAndTakeEffectImmediately() throws Exception {
        mvc.perform(get("/admin/limits").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.maxEvaluationsPerDay").value(20))
                .andExpect(jsonPath("$.updatedAt").doesNotExist());

        mvc.perform(put("/admin/limits").contentType(MediaType.APPLICATION_JSON)
                .content("{\"maxEvaluationsPerDay\":35}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.maxEvaluationsPerDay").value(35))
                .andExpect(jsonPath("$.maxProcessingPerUser").value(3))
                .andExpect(jsonPath("$.defaultMaxEvaluationsPerDay").value(20))
                .andExpect(jsonPath("$.updatedByName").value(admin.getFullName()));

        assertThat(jdbc.queryForObject("select detail from audit_logs where admin_id = ? and entity_type = 'SETTING'",
                String.class, admin.getId())).isEqualTo("20 → 35");

        mvc.perform(put("/admin/limits").contentType(MediaType.APPLICATION_JSON)
                .content("{\"maxEvaluationsPerDay\":0,\"maxProcessingPerUser\":99}")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.length()").value(2));
    }

    @Test
    void adminLoginsAreRecordedWithOutcomeButCandidateLoginsAreNot() throws Exception {
        String bad = "{\"email\":\"" + admin.getEmail() + "\",\"password\":\"sai-mat-khau-1\"}";
        mvc.perform(post("/auth/login").contentType(MediaType.APPLICATION_JSON).content(bad)
                .header("User-Agent", "Kiểm thử/1.0")).andExpect(status().isUnauthorized());
        mvc.perform(post("/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"" + admin.getEmail() + "\",\"password\":\"matkhau-admin-123\"}"))
                .andExpect(status().isOk());
        mvc.perform(post("/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"" + owner.getEmail() + "\",\"password\":\"sai-mat-khau-1\"}"))
                .andExpect(status().isUnauthorized());

        mvc.perform(get("/admin/login-events").param("userId", admin.getId().toString())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(2))
                .andExpect(jsonPath("$.content[0].outcome").value("SUCCESS"))
                .andExpect(jsonPath("$.content[1].outcome").value("BAD_PASSWORD"))
                .andExpect(jsonPath("$.content[1].userAgent").value("Kiểm thử/1.0"))
                .andExpect(jsonPath("$.content[1].ip").isNotEmpty());
        assertThat(jdbc.queryForObject("select count(*) from login_events where user_id = ?", Long.class, owner.getId()))
                .isZero();
        mvc.perform(get("/admin/login-events").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }
}
