package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.nio.charset.StandardCharsets;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** Trang Người dùng: lọc, sắp xếp, xuất CSV, khoá hàng loạt, gửi email đặt lại mật khẩu. */
class AdminUsersManagementIntegrationTest extends AbstractSessionApiTest {

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;

    @BeforeEach
    void data() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin.setFullName("Aaa Quản trị lọc");
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
        newSession(owner, PracticeSession.Status.SCORED);
    }

    @AfterEach
    void removeAdmin() {
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    @Test
    void listFiltersByRolePracticeAndSignUpDateAndSorts() throws Exception {
        mvc.perform(get("/admin/users").param("q", "session-").param("role", "ADMIN")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.content[?(@.id == '" + admin.getId() + "')]").exists())
                .andExpect(jsonPath("$.content[?(@.id == '" + owner.getId() + "')]").doesNotExist());

        mvc.perform(get("/admin/users").param("q", owner.getEmail()).param("practiced", "true")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(1));
        mvc.perform(get("/admin/users").param("q", other.getEmail()).param("practiced", "true")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(0));
        mvc.perform(get("/admin/users").param("q", other.getEmail()).param("createdFrom", "2999-01-01")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(0));

        mvc.perform(get("/admin/users").param("q", "session-").param("sort", "sessions").param("dir", "desc")
                .param("size", "100").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.content[0].totalSessions").value(org.hamcrest.Matchers.greaterThanOrEqualTo(1)));

        mvc.perform(get("/admin/users").param("sort", "password").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("sort"));
    }

    @Test
    void exportUsesTheSameFilter() throws Exception {
        String csv = mvc.perform(get("/admin/users/export").param("q", owner.getEmail())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString(StandardCharsets.UTF_8);

        assertThat(csv).startsWith("﻿Họ tên,Email").contains(owner.getEmail(), "Thí sinh", "Hoạt động")
                .doesNotContain(other.getEmail());
    }

    @Test
    void bulkLockSkipsSelfAndReportsEachOutcome() throws Exception {
        String body = "{\"status\":\"LOCKED\",\"ids\":[\"" + owner.getId() + "\",\"" + other.getId() + "\",\""
                + admin.getId() + "\"]}";
        mvc.perform(post("/admin/users/bulk-status").contentType(MediaType.APPLICATION_JSON).content(body)
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.changed").value(2))
                .andExpect(jsonPath("$.skipped[0].email").value(admin.getEmail()));
        assertThat(jdbc.queryForObject("select status from users where id = ?", String.class, other.getId()))
                .isEqualTo("LOCKED");
        assertThat(jdbc.queryForObject("select status from users where id = ?", String.class, admin.getId()))
                .isEqualTo("ACTIVE");

        mvc.perform(post("/admin/users/bulk-status").contentType(MediaType.APPLICATION_JSON)
                .content(body.replace("LOCKED", "ACTIVE")).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.changed").value(2))
                .andExpect(jsonPath("$.unchanged").value(1));
    }

    @Test
    void passwordResetEmailRespectsCooldownAndLockedAccounts() throws Exception {
        mvc.perform(post("/admin/users/" + owner.getId() + "/password-reset").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.result").value("SENT"));
        mvc.perform(post("/admin/users/" + owner.getId() + "/password-reset").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.result").value("RECENTLY_SENT"));
        assertThat(jdbc.queryForObject("select count(*) from audit_logs where admin_id = ? and action = 'SEND_RESET'",
                Long.class, admin.getId())).isEqualTo(1);

        jdbc.update("update users set status = 'LOCKED' where id = ?", other.getId());
        mvc.perform(post("/admin/users/" + other.getId() + "/password-reset").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value("USER_LOCKED"));
    }

    @Test
    void candidatesCannotUseTheUserManagementEndpoints() throws Exception {
        mvc.perform(get("/admin/users/export").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
        mvc.perform(post("/admin/users/bulk-status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"LOCKED\",\"ids\":[\"" + other.getId() + "\"]}")
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
        mvc.perform(post("/admin/users/" + other.getId() + "/password-reset").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }
}
