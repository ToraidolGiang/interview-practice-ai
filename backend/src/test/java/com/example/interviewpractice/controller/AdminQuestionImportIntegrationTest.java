package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.mock.web.MockMultipartFile;

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/** Nhập câu hỏi từ CSV, khối "Câu hỏi cần chú ý" và role trong chi tiết người dùng. */
class AdminQuestionImportIntegrationTest extends AbstractSessionApiTest {

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;
    private String tag;

    @BeforeEach
    void adminUser() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
        tag = UUID.randomUUID().toString();
    }

    @AfterEach
    void cleanUpAdmin() {
        jdbc.update("delete from questions where created_by = ?", admin.getId());
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    private MockMultipartFile csv(String body) {
        return new MockMultipartFile("file", "cau-hoi.csv", "text/csv", body.getBytes(StandardCharsets.UTF_8));
    }

    private String sample() {
        return "Nội dung,Ngành,Vị trí,Độ khó,Loại,Gợi ý trả lời,Đáp án tham chiếu,Trạng thái\n"
                + "\"Câu nhập A " + tag + ", có dấu phẩy\",IT,Backend Developer,Trung bình,Hành vi,Nêu ví dụ,,\n"
                + "Câu nhập B " + tag + ",Marketing,Chung,hard,TECHNICAL,,\"Ý 1; ý 2\",Ẩn\n"
                + "Câu lỗi " + tag + ",Y tế,Chung,Dễ,Hành vi,,,\n"
                + "Câu kỹ thuật thiếu đáp án " + tag + ",IT,Chung,Dễ,Kỹ thuật,,,\n"
                + "\"Câu nhập A " + tag + ", có dấu phẩy\",IT,Backend Developer,Khó,Hành vi,,,\n"
                + activeQuestion.getContent() + ",Marketing,Chuyên viên SEO,Dễ,Hành vi,,,\n";
    }

    @Test
    void dryRunReportsEachRowAndSavesNothing() throws Exception {
        mvc.perform(multipart("/admin/questions/import").file(csv(sample()))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.dryRun").value(true))
                .andExpect(jsonPath("$.totalRows").value(6))
                .andExpect(jsonPath("$.validRows").value(2))
                .andExpect(jsonPath("$.imported").value(0))
                .andExpect(jsonPath("$.rows[0].line").value(2))
                .andExpect(jsonPath("$.rows[0].level").value("MEDIUM"))
                .andExpect(jsonPath("$.rows[1].status").value("HIDDEN"))
                .andExpect(jsonPath("$.rows[2].errors[0]").value("Ngành không có trong danh mục"))
                .andExpect(jsonPath("$.rows[3].errors[0]").value("Câu Kỹ thuật cần đáp án tham chiếu"))
                .andExpect(jsonPath("$.rows[4].errors[0]").value(org.hamcrest.Matchers.startsWith("Trùng với một dòng")))
                .andExpect(jsonPath("$.rows[5].errors[0]").value("Đã có câu hỏi trùng nội dung ở vị trí Chuyên viên SEO"));

        assertThat(jdbc.queryForObject("select count(*) from questions where created_by = ?", Long.class,
                admin.getId())).isZero();
    }

    @Test
    void importSavesValidRowsWithAuditAndSkipsTheRest() throws Exception {
        mvc.perform(multipart("/admin/questions/import").file(csv(sample())).param("dryRun", "false")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.imported").value(2))
                .andExpect(jsonPath("$.errorRows").value(4));

        assertThat(jdbc.queryForList("select status from questions where created_by = ? order by content",
                String.class, admin.getId())).containsExactly("ACTIVE", "HIDDEN");
        assertThat(jdbc.queryForObject("select reference_answer from questions where created_by = ? "
                + "and question_type = 'TECHNICAL'", String.class, admin.getId())).isEqualTo("Ý 1; ý 2");
        assertThat(jdbc.queryForList("select detail from audit_logs where admin_id = ? order by detail",
                String.class, admin.getId())).containsExactly(
                        "IT · Backend Developer · Hành vi · Trung bình · Nhập từ CSV",
                        "Marketing · Chung · Kỹ thuật · Khó · Nhập từ CSV · Ẩn");
    }

    @Test
    void fileLevelProblemsGet400WithAReadableMessage() throws Exception {
        mvc.perform(multipart("/admin/questions/import").file(csv("content,industry\nx,IT\n"))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value("INVALID_IMPORT_FILE"))
                .andExpect(jsonPath("$.message").value("Thiếu cột bắt buộc: position, level, questionType"));

        byte[] latin1 = "content,industry,position,level,questionType\nCâu,IT,Chung,EASY,INTRO\n"
                .getBytes(StandardCharsets.ISO_8859_1);
        mvc.perform(multipart("/admin/questions/import")
                .file(new MockMultipartFile("file", "a.csv", "text/csv", latin1))
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value(org.hamcrest.Matchers.containsString("UTF-8")));
    }

    @Test
    void candidatesCannotImport() throws Exception {
        mvc.perform(multipart("/admin/questions/import").file(csv(sample()))
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void insightsListMostPracticedQuestionsWithTheirStats() throws Exception {
        PracticeSession scored = newSession(owner, PracticeSession.Status.SCORED);
        jdbc.update("update practice_sessions set total_score = 42 where id = ?", scored.getId());
        newSession(owner, PracticeSession.Status.FAILED);
        // Nhiều phiên hơn mọi câu khác trong CSDL dev để chắc nằm đầu danh sách
        long top = jdbc.queryForObject("select coalesce(max(n), 0) from (select count(*) n from practice_sessions "
                + "group by question_id) t", Long.class);
        for (long i = 0; i < top; i++) {
            newSession(other, PracticeSession.Status.CREATED);
        }

        mvc.perform(get("/admin/questions/insights").param("limit", "3").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.mostPracticed[0].id").value(activeQuestion.getId().toString()))
                .andExpect(jsonPath("$.mostPracticed[0].averageScore").value(42.0))
                .andExpect(jsonPath("$.mostPracticed[0].failedCount").value(1))
                .andExpect(jsonPath("$.minScoredForLowest").value(3))
                .andExpect(jsonPath("$.mostFailed").isArray());

        mvc.perform(get("/admin/questions").param("keyword", activeQuestion.getContent())
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.content[0].averageScore").value(42.0))
                .andExpect(jsonPath("$.content[0].failedCount").value(1));
    }

    @Test
    void userDetailListsTheRbacRoles() throws Exception {
        mvc.perform(get("/admin/analytics/users/" + admin.getId()).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.roleCodes[0]").value("ADMIN"));
        mvc.perform(get("/admin/analytics/users/" + owner.getId()).header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.roleCodes.length()").value(0));
    }

}
