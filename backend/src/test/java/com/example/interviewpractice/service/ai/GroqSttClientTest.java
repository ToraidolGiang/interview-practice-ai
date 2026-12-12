package com.example.interviewpractice.service.ai;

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
