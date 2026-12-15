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

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/**
 * API cho khu quản trị theo Figma: lọc và đếm câu hỏi, Nhật ký thao tác, Cấu hình chấm điểm, số liệu chi tiết của
 * Tổng quan và Tài khoản của chính mình.
 */
class AdminFigmaApiIntegrationTest extends AbstractSessionApiTest {

    private static final String DAY = "2001-06-06";

    @Autowired
    private JwtService jwt;

    @Autowired
    private PasswordEncoder passwordEncoder;

    private User admin;
    private String adminToken;

    @BeforeEach
    void adminUser() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin.setFullName("Quản trị kiểm thử " + UUID.randomUUID());
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
    }

    @AfterEach
    void removeAdmin() {
        // audit_logs.admin_id chặn xoá user (ON DELETE RESTRICT)
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    // ---------- Quản lý câu hỏi ----------

    @Test
    void questionListFiltersByTaxonomyAndReportsPracticeCount() throws Exception {
        newSession(owner, PracticeSession.Status.SCORED);
        newSession(other, PracticeSession.Status.CREATED);

        mvc.perform(get("/admin/questions").param("industry", "Marketing").param("position", "Chuyên viên SEO")
                .param("level", "MEDIUM").param("questionType", "BEHAVIORAL")
                .param("keyword", activeQuestion.getContent())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.content[0].practiceCount").value(2))
                .andExpect(jsonPath("$.content[0].updatedAt").doesNotExist());

        mvc.perform(get("/admin/questions").param("level", "HARD").param("keyword", activeQuestion.getContent())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalElements").value(0));
    }

    @Test
    void questionStatsCountEveryStatus() throws Exception {
        long active = jdbc.queryForObject("select count(*) from questions where status = 'ACTIVE'", Long.class);
        long hidden = jdbc.queryForObject("select count(*) from questions where status = 'HIDDEN'", Long.class);

        mvc.perform(get("/admin/questions/stats").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.active").value(active))
                .andExpect(jsonPath("$.hidden").value(hidden))
                .andExpect(jsonPath("$.total").value(active + hidden));
        mvc.perform(get("/admin/questions/stats").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void updateCanHideAQuestionThroughTheStatusField() throws Exception {
        String body = """
                {"content": "%s", "industry": "Marketing", "position": "Chuyên viên SEO", "level": "MEDIUM",
                 "questionType": "BEHAVIORAL", "status": "HIDDEN"}""".formatted(activeQuestion.getContent());

        mvc.perform(put("/admin/questions/" + activeQuestion.getId()).contentType(MediaType.APPLICATION_JSON)
                .content(body).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("HIDDEN"))
                .andExpect(jsonPath("$.updatedAt").isNotEmpty());

        assertThat(jdbc.queryForObject("select action from audit_logs where admin_id = ? and entity_id = ?",
                String.class, admin.getId(), activeQuestion.getId())).isEqualTo("HIDE");
    }

    // ---------- Nhật ký thao tác ----------

    @Test
    void auditLogShowsHideOfAUsedQuestionWithLabelAndDetail() throws Exception {
        newSession(owner, PracticeSession.Status.SCORED);
        mvc.perform(delete("/admin/questions/" + activeQuestion.getId()).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNoContent());

        mvc.perform(get("/admin/audit-logs").param("adminId", admin.getId().toString()).param("action", "HIDE")
                // Phần mã ngẫu nhiên viết hoa: ILIKE không phân biệt hoa thường (chữ ASCII)
                .param("q", activeQuestion.getContent().substring("Câu hỏi phiên ".length()).toUpperCase())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.content[0].adminName").value(admin.getFullName()))
                .andExpect(jsonPath("$.content[0].entityType").value("QUESTION"))
                .andExpect(jsonPath("$.content[0].entityLabel").value(activeQuestion.getContent()))
                .andExpect(jsonPath("$.content[0].detail").value("Đã dùng trong 1 phiên nên chuyển sang Ẩn thay vì xoá"));

        mvc.perform(get("/admin/audit-logs/admins").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.id == '" + admin.getId() + "')].fullName").value(admin.getFullName()));
    }

    @Test
    void auditLogKeepsTheLabelOfAHardDeletedQuestion() throws Exception {
        Question unused = newQuestion(Question.Status.ACTIVE);
        mvc.perform(delete("/admin/questions/" + unused.getId()).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isNoContent());

        mvc.perform(get("/admin/audit-logs").param("adminId", admin.getId().toString())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.content[0].action").value("DELETE"))
                .andExpect(jsonPath("$.content[0].entityLabel").value(unused.getContent()));
    }

    @Test
    void auditLogRejectsUnknownActionAndNonAdmins() throws Exception {
        mvc.perform(get("/admin/audit-logs").param("action", "DROP").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("action"));
        mvc.perform(get("/admin/audit-logs").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
        mvc.perform(get("/admin/audit-logs/admins").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void lockingAUserIsLoggedWithTheEmail() throws Exception {
        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                .patch("/admin/users/" + owner.getId() + "/status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"LOCKED\"}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk());

        mvc.perform(get("/admin/audit-logs").param("adminId", admin.getId().toString()).param("action", "LOCK")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.content[0].entityLabel").value(owner.getEmail()))
                .andExpect(jsonPath("$.content[0].detail").value("Hoạt động → Đã khoá"));
    }

    // ---------- Cấu hình chấm điểm ----------

    @Test
    void scoringConfigExposesTheRunningRubric() throws Exception {
        mvc.perform(get("/admin/scoring-config").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.versions.rubric").value("rubric-v1.0"))
                .andExpect(jsonPath("$.versions.fillerList").value("filler-vi-v1"))
                .andExpect(jsonPath("$.weights[?(@.questionType == 'TECHNICAL')].weights.CORRECTNESS").value(35))
                .andExpect(jsonPath("$.weights[?(@.questionType == 'BEHAVIORAL')].weights.DELIVERY").value(10))
                .andExpect(jsonPath("$.wpmBands[0].score").value(5))
                .andExpect(jsonPath("$.wpmBands[0].ranges[0].min").value(140))
                .andExpect(jsonPath("$.fillerBands[0].maxRate").value(2))
                .andExpect(jsonPath("$.rules.minWords").value(15))
                .andExpect(jsonPath("$.notFillers[0]").value("thì"));
        mvc.perform(get("/admin/scoring-config").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    // ---------- Số liệu chi tiết của Tổng quan ----------

    @Test
    void breakdownGivesDailyCountsCriterionAveragesAndErrors() throws Exception {
        PracticeSession scored = newSession(owner, PracticeSession.Status.SCORED);
        PracticeSession failed = newSession(owner, PracticeSession.Status.FAILED);
        jdbc.update("update practice_sessions set started_at = timestamptz '" + DAY + " 23:30:00+07' where id = ?",
                scored.getId());
        jdbc.update("update practice_sessions set started_at = timestamptz '" + DAY + " 00:10:00+07', "
                + "error_code = 'STT_ERROR' where id = ?", failed.getId());
        UUID resultId = UUID.randomUUID();
        jdbc.update("insert into score_results (id, session_id, transcript, question_type, total_score, content_score, "
                + "delivery_score, feedback_text, rubric_version, prompt_version, model_version) values "
                + "(?, ?, 't', 'BEHAVIORAL', 70, 70, 4, 'f', 'rubric-v1.0', 'prompt-v3', 'm')", resultId, scored.getId());
        jdbc.update("insert into score_criteria (result_id, code, score, weight, reasoning) values "
                + "(?, 'RELEVANCE', 4, 20, 'r'), (?, 'DEPTH', 3, 40, 'r')", resultId, resultId);

        mvc.perform(get("/admin/analytics/breakdown").param("from", "2001-06-05").param("to", DAY)
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.daily.length()").value(2))
                .andExpect(jsonPath("$.daily[0].sessions").value(0))
                .andExpect(jsonPath("$.daily[1].date").value(DAY))
                .andExpect(jsonPath("$.daily[1].sessions").value(2))
                .andExpect(jsonPath("$.criteria.length()").value(5))
                .andExpect(jsonPath("$.criteria[0].code").value("RELEVANCE"))
                .andExpect(jsonPath("$.criteria[0].average").value(4.0))
                .andExpect(jsonPath("$.criteria[1].average").doesNotExist())
                .andExpect(jsonPath("$.criteria[4].code").value("DELIVERY"))
                .andExpect(jsonPath("$.criteria[4].average").value(4.0))
                .andExpect(jsonPath("$.errors[0].code").value("STT_ERROR"))
                .andExpect(jsonPath("$.errors[0].count").value(1));

        mvc.perform(get("/admin/analytics/overview").param("from", DAY).param("to", DAY)
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.failedSessions").value(1))
                .andExpect(jsonPath("$.newUsers").value(0));
    }

    @Test
    void breakdownNeedsABoundedRange() throws Exception {
        mvc.perform(get("/admin/analytics/breakdown").param("from", DAY).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest());
        mvc.perform(get("/admin/analytics/breakdown").param("from", "2000-01-01").param("to", "2001-06-06")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("to"));
    }

    // ---------- Tài khoản của chính mình ----------

    @Test
    void accountProfileCanBeReadAndRenamed() throws Exception {
        mvc.perform(get("/account").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value(admin.getEmail()))
                .andExpect(jsonPath("$.passwordHash").doesNotExist());

        mvc.perform(put("/account/profile").contentType(MediaType.APPLICATION_JSON).content("{\"fullName\":\"  \"}")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].message").value("Họ và tên không được để trống"));

        mvc.perform(put("/account/profile").contentType(MediaType.APPLICATION_JSON)
                .content("{\"fullName\":\"  Tên Mới  \"}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.fullName").value("Tên Mới"));
    }

    @Test
    void passwordChangeChecksTheCurrentPasswordThenLetsTheUserLogInWithTheNewOne() throws Exception {
        jdbc.update("update users set password_hash = ? where id = ?", passwordEncoder.encode("matkhau-cu-123"),
                owner.getId());

        mvc.perform(put("/account/password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"currentPassword\":\"sai-roi-123\",\"newPassword\":\"matkhau-moi-123\","
                        + "\"confirmPassword\":\"matkhau-moi-123\"}")
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("currentPassword"));
        assertThat(jdbc.queryForObject("select failed_login_count from users where id = ?", Integer.class,
                owner.getId())).isEqualTo(1);

        mvc.perform(put("/account/password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"currentPassword\":\"matkhau-cu-123\",\"newPassword\":\"matkhau-moi-123\","
                        + "\"confirmPassword\":\"khac-han-123\"}")
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("confirmPassword"));

        mvc.perform(put("/account/password").contentType(MediaType.APPLICATION_JSON)
                .content("{\"currentPassword\":\"matkhau-cu-123\",\"newPassword\":\"matkhau-moi-123\","
                        + "\"confirmPassword\":\"matkhau-moi-123\"}")
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isNoContent());

        mvc.perform(post("/auth/login").contentType(MediaType.APPLICATION_JSON)
                .content("{\"email\":\"" + owner.getEmail() + "\",\"password\":\"matkhau-moi-123\"}"))
                .andExpect(status().isOk());
        mvc.perform(get("/account").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(jsonPath("$.lastLoginAt").isNotEmpty());
    }

    @Test
    void accountNeedsLogin() throws Exception {
        mvc.perform(get("/account")).andExpect(status().isUnauthorized());
    }
}
