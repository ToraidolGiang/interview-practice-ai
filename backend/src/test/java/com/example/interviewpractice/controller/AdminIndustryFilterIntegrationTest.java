package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/**
 * Lọc theo ngành ở Tổng quan (overview, breakdown, export) và khối "Câu hỏi cần chú ý". Dữ liệu ở ngày riêng
 * 2001-07-07: một phiên của câu Marketing (activeQuestion) do owner luyện, hai phiên của câu IT do other luyện.
 */
class AdminIndustryFilterIntegrationTest extends AbstractSessionApiTest {

    private static final String DAY = "2001-07-07";

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;
    private Question itQuestion;

    @BeforeEach
    void data() {
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);

        itQuestion = new Question();
        itQuestion.setContent("Câu IT lọc ngành " + UUID.randomUUID());
        itQuestion.setIndustry("IT");
        itQuestion.setPosition("Backend Developer");
        itQuestion.setLevel(Question.Level.EASY);
        itQuestion.setQuestionType(Question.Type.BEHAVIORAL);
        itQuestion.setCreatedBy(owner);
        itQuestion = questions.save(itQuestion);

        PracticeSession marketing = newSession(owner, PracticeSession.Status.SCORED);
        PracticeSession it1 = session(other, PracticeSession.Status.SCORED);
        PracticeSession it2 = session(other, PracticeSession.Status.FAILED);
        for (PracticeSession s : new PracticeSession[] {marketing, it1, it2}) {
            jdbc.update("update practice_sessions set started_at = timestamptz '" + DAY + " 10:00:00+07' where id = ?",
                    s.getId());
        }
        jdbc.update("update practice_sessions set total_score = 50 where id = ?", marketing.getId());
        jdbc.update("update practice_sessions set total_score = 90 where id = ?", it1.getId());
        jdbc.update("update practice_sessions set error_code = 'LLM_ERROR' where id = ?", it2.getId());
        usage(marketing.getId(), "STT");
        usage(it1.getId(), "STT");
        usage(it1.getId(), "LLM");
    }

    @AfterEach
    void removeAdmin() {
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    private PracticeSession session(User user, PracticeSession.Status status) {
        PracticeSession s = new PracticeSession();
        s.setUser(user);
        s.setQuestion(itQuestion);
        s.setStatus(status);
        return sessions.save(s);
    }

    private void usage(UUID sessionId, String provider) {
        jdbc.update("insert into api_usages (session_id, provider, called_at, latency_ms, estimated_cost) values "
                + "(?, ?, timestamptz '" + DAY + " 10:05:00+07', 100, 0.001)", sessionId, provider);
    }

    @Test
    void overviewCountsOnlySessionsAndAiCallsOfTheIndustry() throws Exception {
        mvc.perform(get("/admin/analytics/overview").param("from", DAY).param("to", DAY).param("industry", "IT")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalSessions").value(2))
                .andExpect(jsonPath("$.activeUsers").value(1))
                .andExpect(jsonPath("$.failedSessions").value(1))
                .andExpect(jsonPath("$.averageScore").value(90.0))
                .andExpect(jsonPath("$.aiApiCalls.stt").value(1))
                .andExpect(jsonPath("$.aiApiCalls.llm").value(1));

        mvc.perform(get("/admin/analytics/overview").param("from", DAY).param("to", DAY)
                .param("industry", "Marketing").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalSessions").value(1))
                .andExpect(jsonPath("$.averageScore").value(50.0))
                .andExpect(jsonPath("$.aiApiCalls.llm").value(0));

        mvc.perform(get("/admin/analytics/overview").param("from", DAY).param("to", DAY)
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.totalSessions").value(3))
                .andExpect(jsonPath("$.aiApiCalls.stt").value(2));
    }

    @Test
    void breakdownIsScopedToTheIndustry() throws Exception {
        mvc.perform(get("/admin/analytics/breakdown").param("from", DAY).param("to", DAY).param("industry", "Marketing")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.daily[0].sessions").value(1))
                .andExpect(jsonPath("$.errors.length()").value(0));

        mvc.perform(get("/admin/analytics/breakdown").param("from", DAY).param("to", DAY).param("industry", "IT")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.daily[0].sessions").value(2))
                .andExpect(jsonPath("$.errors[0].code").value("LLM_ERROR"));
    }

    @Test
    void exportListsOnlyUsersWhoPractisedTheIndustry() throws Exception {
        String csv = mvc.perform(get("/admin/analytics/export").param("from", DAY).param("to", DAY)
                .param("industry", "IT").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString(java.nio.charset.StandardCharsets.UTF_8);

        assertThat(csv).contains(other.getEmail()).doesNotContain(owner.getEmail());
    }

    @Test
    void unknownIndustryIs400() throws Exception {
        mvc.perform(get("/admin/analytics/overview").param("industry", "Y tế")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors[0].field").value("industry"));
    }

    @Test
    void insightsFollowTheIndustryAndPositionFilter() throws Exception {
        mvc.perform(get("/admin/questions/insights").param("industry", "IT").param("position", "Backend Developer")
                .param("limit", "20").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.mostPracticed[*].industry").value(org.hamcrest.Matchers.everyItem(
                        org.hamcrest.Matchers.is("IT"))))
                .andExpect(jsonPath("$.mostPracticed[?(@.id == '" + itQuestion.getId() + "')]").exists())
                .andExpect(jsonPath("$.mostPracticed[?(@.id == '" + activeQuestion.getId() + "')]").doesNotExist())
                .andExpect(jsonPath("$.mostFailed[?(@.id == '" + itQuestion.getId() + "')]").exists());

        mvc.perform(get("/admin/questions/insights").param("industry", "Marketing").param("limit", "20")
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(jsonPath("$.mostPracticed[?(@.id == '" + activeQuestion.getId() + "')]").exists())
                .andExpect(jsonPath("$.mostPracticed[?(@.id == '" + itQuestion.getId() + "')]").doesNotExist());
    }
}
