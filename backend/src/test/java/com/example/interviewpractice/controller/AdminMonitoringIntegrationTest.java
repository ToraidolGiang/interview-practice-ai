package com.example.interviewpractice.controller;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.reset;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.util.UUID;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.task.TaskExecutor;
import org.springframework.core.task.TaskRejectedException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import com.example.interviewpractice.entity.PracticeSession;
import com.example.interviewpractice.entity.User;
import com.example.interviewpractice.security.JwtService;

/**
 * Trang Giám sát: số liệu chất lượng chấm và AI trong ngày riêng 2001-08-08; chấm lại hàng loạt với executor giả
 * (không gọi AI thật). Chấm lại chỉ lấy 1 phiên mới nhất để không đụng phiên lỗi có sẵn trong CSDL dev.
 */
class AdminMonitoringIntegrationTest extends AbstractSessionApiTest {

    private static final String DAY = "2001-08-08";

    @MockitoBean(name = "scoringExecutor")
    private TaskExecutor executor;

    @Autowired
    private JwtService jwt;

    private User admin;
    private String adminToken;

    @BeforeEach
    void adminUser() {
        reset(executor);
        admin = newUser();
        admin.setRole(User.Role.ADMIN);
        admin = users.save(admin);
        grantRole(admin, "ADMIN");
        adminToken = "Bearer " + jwt.generate(admin);
    }

    @AfterEach
    void removeAdmin() {
        jdbc.update("delete from audit_logs where admin_id = ?", admin.getId());
        jdbc.update("delete from users where id = ?", admin.getId());
    }

    private void onDay(PracticeSession s) {
        jdbc.update("update practice_sessions set started_at = timestamptz '" + DAY + " 10:00:00+07' where id = ?",
                s.getId());
    }

    private UUID result(PracticeSession s, boolean injection, boolean offTopic) {
        UUID id = UUID.randomUUID();
        jdbc.update("insert into score_results (id, session_id, transcript, question_type, total_score, content_score, "
                + "feedback_text, rubric_version, prompt_version, model_version, injection_suspected, off_topic) values "
                + "(?, ?, 't', 'BEHAVIORAL', 60, 60, 'f', 'rubric-v1.0', 'prompt-v3', 'm', ?, ?)", id, s.getId(),
                injection, offTopic);
        return id;
    }

    private void usage(PracticeSession s, String provider, int latency) {
        jdbc.update("insert into api_usages (session_id, provider, called_at, latency_ms, estimated_cost) values "
                + "(?, ?, timestamptz '" + DAY + " 10:05:00+07', ?, 0.002)", s.getId(), provider, latency);
    }

    @Test
    void reportCountsQualityFlagsLatencyAndDailyCost() throws Exception {
        PracticeSession a = newSession(owner, PracticeSession.Status.SCORED);
        PracticeSession b = newSession(owner, PracticeSession.Status.SCORED);
        PracticeSession c = newSession(owner, PracticeSession.Status.FAILED);
        for (PracticeSession s : new PracticeSession[] {a, b, c}) {
            onDay(s);
        }
        UUID ra = result(a, true, false);
        result(b, false, true);
        jdbc.update("insert into score_criteria (result_id, code, score, weight, reasoning, quote_invalid) values "
                + "(?, 'DEPTH', 2, 40, 'r', true)", ra);
        for (int i = 0; i < 2; i++) {
            jdbc.update("insert into evaluation_attempts (id, user_id, session_id, started_at) values (?, ?, ?, now())",
                    UUID.randomUUID(), owner.getId(), a.getId());
        }
        usage(a, "LLM", 1000);
        usage(b, "LLM", 3000);
        usage(a, "STT", 400);

        mvc.perform(get("/admin/monitoring").param("from", DAY).param("to", DAY)
                .header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quality.results").value(2))
                .andExpect(jsonPath("$.quality.injectionSuspected").value(1))
                .andExpect(jsonPath("$.quality.offTopic").value(1))
                .andExpect(jsonPath("$.quality.quoteInvalid").value(1))
                .andExpect(jsonPath("$.quality.rescoredSessions").value(1))
                .andExpect(jsonPath("$.quality.failedSessions").value(1))
                .andExpect(jsonPath("$.quality.totalSessions").value(3))
                .andExpect(jsonPath("$.providers[1].provider").value("LLM"))
                .andExpect(jsonPath("$.providers[1].calls").value(2))
                .andExpect(jsonPath("$.providers[1].avgLatencyMs").value(2000))
                .andExpect(jsonPath("$.providers[1].p95LatencyMs").value(2900))
                .andExpect(jsonPath("$.providers[2].calls").value(0))
                .andExpect(jsonPath("$.dailyCost[0].calls").value(3))
                .andExpect(jsonPath("$.queue.queueCapacity").isNumber());
    }

    @Test
    void reportNeedsARangeAndThePermission() throws Exception {
        mvc.perform(get("/admin/monitoring").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isBadRequest());
        mvc.perform(get("/admin/monitoring").param("from", DAY).param("to", DAY)
                .header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
        mvc.perform(post("/admin/monitoring/retry-failed").contentType(MediaType.APPLICATION_JSON)
                .content("{\"limit\":1}").header(HttpHeaders.AUTHORIZATION, ownerToken))
                .andExpect(status().isForbidden());
    }

    @Test
    void retryQueuesTheNewestRetryableFailureWithoutUsingTheUsersQuota() throws Exception {
        PracticeSession failed = newSession(owner, PracticeSession.Status.FAILED);
        jdbc.update("update practice_sessions set error_code = 'LLM_ERROR', audio_key = 'k/a.webm', "
                + "started_at = now() + interval '1 minute' where id = ?", failed.getId());

        mvc.perform(post("/admin/monitoring/retry-failed").contentType(MediaType.APPLICATION_JSON)
                .content("{\"limit\":1}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.queued").value(1))
                .andExpect(jsonPath("$.stoppedQueueFull").value(false));

        verify(executor).execute(any(Runnable.class));
        assertThat(statusOf(failed.getId())).isEqualTo("PROCESSING");
        assertThat(jdbc.queryForObject("select count(*) from evaluation_attempts where session_id = ?", Long.class,
                failed.getId())).isZero();
        assertThat(jdbc.queryForObject("select detail from audit_logs where admin_id = ? and action = 'RETRY_SCORING'",
                String.class, admin.getId())).isEqualTo("LLM_ERROR: 1");
    }

    @Test
    void retryPutsTheSessionBackWhenTheQueueIsFull() throws Exception {
        doThrow(new TaskRejectedException("đầy")).when(executor).execute(any(Runnable.class));
        PracticeSession failed = newSession(owner, PracticeSession.Status.FAILED);
        jdbc.update("update practice_sessions set error_code = 'INVALID_RESULT', audio_key = 'k/b.webm', "
                + "started_at = now() + interval '1 minute' where id = ?", failed.getId());

        mvc.perform(post("/admin/monitoring/retry-failed").contentType(MediaType.APPLICATION_JSON)
                .content("{\"limit\":1}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.queued").value(0))
                .andExpect(jsonPath("$.stoppedQueueFull").value(true));

        assertThat(statusOf(failed.getId())).isEqualTo("FAILED");
        assertThat(jdbc.queryForObject("select error_code from practice_sessions where id = ?", String.class,
                failed.getId())).isEqualTo("INVALID_RESULT");
    }

    @Test
    void answerTooShortIsNeverRetried() throws Exception {
        PracticeSession failed = newSession(owner, PracticeSession.Status.FAILED);
        jdbc.update("update practice_sessions set error_code = 'ANSWER_TOO_SHORT', audio_key = 'k/c.webm', "
                + "started_at = now() + interval '2 minute' where id = ?", failed.getId());

        mvc.perform(post("/admin/monitoring/retry-failed").contentType(MediaType.APPLICATION_JSON)
                .content("{\"limit\":1}").header(HttpHeaders.AUTHORIZATION, adminToken))
                .andExpect(status().isOk());

        assertThat(statusOf(failed.getId())).isEqualTo("FAILED");
    }
}
