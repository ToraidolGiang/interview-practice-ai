package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** Thao tác hàng loạt, xuất CSV ngân hàng (nhập lại được) và lịch sử nhật ký của một câu hỏi. */
class AdminQuestionBankIntegrationTest extends AbstractSessionApiTest {

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;
    private Question unused;

    @BeforeEach
    void data() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
        unused = newQuestion(Question.Status.ACTIVE);
        newSession(owner, PracticeSession.Status.SCORED);
    }

    @AfterEach
    void removeAdmin() {
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    private String bulk(String action, UUID... ids) {
        StringBuilder list = new StringBuilder();
        for (UUID id : ids) {
            list.append(list.isEmpty() ? "" : ",").append('"').append(id).append('"');
        }
        return "{\"action\":\"" + action + "\",\"ids\":[" + list + "]}";
    }

    private String statusOf(Question q) {
        return jdbc.queryForObject("select status from questions where id = ?", String.class, q.getId());
    }

    @Test
    void bulkHideThenRestore() throws Exception {
        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content(bulk("HIDE", activeQuestion.getId(), unused.getId())).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.hidden").value(2))
                .andExpect(jsonPath("$.deleted").value(0));
        assertThat(statusOf(unused)).isEqualTo("HIDDEN");

        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content(bulk("RESTORE", activeQuestion.getId(), unused.getId())).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.restored").value(2));
        assertThat(statusOf(activeQuestion)).isEqualTo("ACTIVE");
        assertThat(jdbc.queryForObject("select count(*) from audit_logs where admin_id = ? and action in ('HIDE', 'RESTORE')",
                Long.class, admin.getId())).isEqualTo(4);
    }

    @Test
    void bulkDeleteRemovesUnusedHidesUsedAndCountsMissing() throws Exception {
        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content(bulk("DELETE", activeQuestion.getId(), unused.getId(), UUID.randomUUID()))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.hidden").value(1))
                .andExpect(jsonPath("$.deleted").value(1))
                .andExpect(jsonPath("$.notFound").value(1));
        assertThat(statusOf(activeQuestion)).isEqualTo("HIDDEN");
        assertThat(jdbc.queryForObject("select count(*) from questions where id = ?", Long.class, unused.getId()))
                .isZero();
    }

    @Test
    void bulkValidatesTheRequestAndNeedsAdmin() throws Exception {
        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content("{\"action\":\"HIDE\",\"ids\":[]}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest());
        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content(bulk("HIDE", unused.getId())).header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void exportedCsvCanBeImportedBackIncludingFormulaLikeContent() throws Exception {
        String content = "=1+1 có phải công thức? " + UUID.randomUUID();
        jdbc.update("update questions set content = ?, answer_hint = 'Gợi ý, có dấu phẩy' where id = ?", content,
                unused.getId());

        byte[] csv = mvc.perform(get("/admin/questions/export").param("keyword", content.substring(24))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsByteArray();
        String text = new String(csv, StandardCharsets.UTF_8);
        assertThat(text).startsWith("﻿Nội dung,Ngành,Vị trí,Độ khó,Loại")
                .contains("\"'=1+1", "\"Marketing\"", "\"Trung bình\"", "\"Hành vi\"", "\"Gợi ý, có dấu phẩy\"");

        // Nhập lại đúng file vừa xuất: nội dung được khôi phục nguyên văn nên bị báo trùng với chính câu đó
        mvc.perform(multipart("/admin/questions/import").file(new MockMultipartFile("file", "x.csv", "text/csv", csv))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalRows").value(1))
                .andExpect(jsonPath("$.rows[0].content").value(content))
                .andExpect(jsonPath("$.rows[0].errors[0]").value("Đã có câu hỏi trùng nội dung ở vị trí Chuyên viên SEO"));
    }

    @Test
    void auditLogCanBeFilteredByOneQuestion() throws Exception {
        mvc.perform(post("/admin/questions/bulk").contentType(MediaType.APPLICATION_JSON)
                .content(bulk("HIDE", unused.getId(), activeQuestion.getId())).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk());

        mvc.perform(get("/admin/audit-logs").param("entityId", unused.getId().toString())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.content[0].entityId").value(unused.getId().toString()));
    }
}
