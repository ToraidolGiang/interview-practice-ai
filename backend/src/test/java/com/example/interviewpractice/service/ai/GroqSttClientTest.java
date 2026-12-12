package com.example.interviewpractice.service.ai;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.client.ExpectedCount.once;
import static org.springframework.test.web.client.ExpectedCount.times;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.mock.http.client.MockClientHttpRequest;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import com.example.interviewpractice.config.GroqProperties;
import com.example.interviewpractice.entity.ApiUsage.Provider;

import tools.jackson.databind.json.JsonMapper;

class GroqSttClientTest {

    private static final String URL = "http://groq.test/audio/transcriptions";

    private final UUID sessionId = UUID.randomUUID();
    private final ApiUsageRecorder recorder = mock(ApiUsageRecorder.class);
    private MockRestServiceServer server;
    private GroqSttClient stt;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://groq.test");
        server = MockRestServiceServer.bindTo(builder).build();
        GroqProperties groq = new GroqProperties("secret-key", "http://groq.test", "stt-model", "l", "c");
        stt = new GroqSttClient(builder.build(), new JsonMapper(), groq, recorder);
    }

    @Test
    void guiMultipartVoiKhoaBearerVaTraVanBanDaCatKhoangTrang() {
        server.expect(once(), requestTo(URL))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("Authorization", "Bearer secret-key"))
                .andExpect(header("Content-Type", org.hamcrest.Matchers.startsWith("multipart/form-data")))
                .andRespond(withSuccess("{\"text\":\"  ừm xin chào  \"}", MediaType.APPLICATION_JSON));

        String text = stt.transcribe(sessionId, new byte[] {1, 2, 3}, "audio/webm");

        server.verify();
        assertEquals("ừm xin chào", text);
        verify(recorder).record(eq(sessionId), eq(Provider.STT), anyLong(), isNull());
    }

    @Test
    void formGuiDiCoModelNgonNguNhietDoVaPromptTuDemCungThuatNgu() {
        server.expect(once(), requestTo(URL))
                .andExpect(request -> {
                    String body = ((MockClientHttpRequest) request).getBodyAsString(java.nio.charset.StandardCharsets.UTF_8);
                    assertThat(body).contains("name=\"model\"").contains("stt-model");
                    assertThat(body).containsPattern("(?s)name=\"language\".*?\\R\\Rvi\\R");
                    assertThat(body).containsPattern("(?s)name=\"temperature\".*?\\R\\R0\\R");
                    assertThat(body).contains("name=\"prompt\"").contains(GroqSttClient.HINT_PROMPT);
                })
                .andRespond(withSuccess("{\"text\":\"ok\"}", MediaType.APPLICATION_JSON));

        stt.transcribe(sessionId, new byte[] {1}, "audio/webm");

        server.verify();
    }

    @Test
    void promptCoTuDemVaThuatNguIvaKhongVuotGioiHan() {
        String prompt = GroqSttClient.HINT_PROMPT;
        assertThat(prompt).contains("Ừm", "kiểu như", "HashMap", "O(n)", "O(1)", "Spring Boot", "CI/CD");
        // "REST" làm từ thường bị chép nhầm thành "REST", không đưa vào gợi ý
        assertThat(prompt).doesNotContain("REST");
        // Groq tối đa 224 token; ước thận trọng 3 token cho mỗi từ (tách theo khoảng trắng) vẫn dưới 224
        assertThat(prompt.split("\\s+").length * 3).isLessThan(224);
    }

    @Test
    void loiMayChuThiThuLaiDungMotLanRoiNemSttException() {
        server.expect(times(2), requestTo(URL)).andRespond(withServerError());

        assertThrows(SttException.class, () -> stt.transcribe(sessionId, new byte[] {1}, "audio/webm"));

        server.verify();
        verify(recorder, org.mockito.Mockito.times(2)).record(eq(sessionId), eq(Provider.STT), anyLong(), isNull());
    }

    @Test
    void thieuTruongTextThiSttException() {
        server.expect(times(2), requestTo(URL))
                .andRespond(withSuccess("{\"khac\":1}", MediaType.APPLICATION_JSON));

        assertThrows(SttException.class, () -> stt.transcribe(sessionId, new byte[] {1}, "audio/webm"));
    }
}
