package com.example.interviewpractice.service.ai;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.client.ExpectedCount.once;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import java.math.BigDecimal;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.hamcrest.Matchers;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import com.example.interviewpractice.config.AiProperties;
import com.example.interviewpractice.config.GroqProperties;
import com.example.interviewpractice.entity.ApiUsage.Provider;
import com.example.interviewpractice.entity.Question;
import com.example.interviewpractice.service.scoring.KnowledgeError;

import tools.jackson.databind.json.JsonMapper;

class GroqLlmAndCheckTest {

    private static final String URL = "http://groq.test/chat/completions";

    private final UUID sessionId = UUID.randomUUID();
    private final ApiUsageRecorder recorder = mock(ApiUsageRecorder.class);
    private final GroqProperties groq = new GroqProperties("secret-key", "http://groq.test", "stt-model",
            "llm-model", "check-model");
    private MockRestServiceServer server;
    private GroqLlmClient llm;
    private GroqKnowledgeErrorDetector detector;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://groq.test");
        server = MockRestServiceServer.bindTo(builder).build();
        RestClient client = builder.build();
        AiProperties ai = new AiProperties(
                new AiProperties.Gemini("unused", "http://gemini.test", "s", "l"),
                new AiProperties.Fpt("x"), new AiProperties.Stt(Duration.ofSeconds(15)),
                new AiProperties.Llm(Duration.ofSeconds(15), 0.2, null));
        llm = new GroqLlmClient(client, new JsonMapper(), ai, groq, recorder);
        detector = new GroqKnowledgeErrorDetector(client, new JsonMapper(), groq, recorder);
    }

    private static String chatResponse(String content) {
        return "{\"choices\":[{\"message\":{\"content\":" + new JsonMapper().writeValueAsString(content)
                + "}}],\"usage\":{\"total_tokens\":321}}";
    }

    private LlmRequest request() {
        return new LlmRequest(sessionId, Question.Type.BEHAVIORAL, "system prompt", "user prompt");
    }

    @Test
    void chamDiemGuiModelJsonModeKhoaBearerVaSchemaTrongPrompt() {
        server.expect(once(), requestTo(URL))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header("Authorization", "Bearer secret-key"))
                .andExpect(jsonPath("$.model").value("llm-model"))
                .andExpect(jsonPath("$.temperature").value(0.2))
                .andExpect(jsonPath("$.response_format.type").value("json_object"))
                .andExpect(jsonPath("$.messages[0].role").value("system"))
                .andExpect(jsonPath("$.messages[0].content").value(Matchers.allOf(
                        Matchers.startsWith("system prompt"),
                        Matchers.containsString("JSON Schema"),
                        Matchers.containsString("\"type\":\"object\""))))
                .andExpect(jsonPath("$.messages[1].content").value("user prompt"))
                .andRespond(withSuccess(chatResponse("{\"ok\":true}"), MediaType.APPLICATION_JSON));

        LlmRawResult result = llm.score(request());

        server.verify();
        assertEquals("{\"ok\":true}", result.json());
        verify(recorder).record(eq(sessionId), eq(Provider.LLM), anyLong(), eq(BigDecimal.valueOf(321)));
    }

    @Test
    void chamDiemLoiMayChuNemLlmErrorVaVanGhiApiUsage() {
        server.expect(once(), requestTo(URL)).andRespond(withServerError());

        LlmException e = assertThrows(LlmException.class, () -> llm.score(request()));

        assertEquals(LlmException.LLM_ERROR, e.getErrorCode());
        verify(recorder).record(eq(sessionId), eq(Provider.LLM), anyLong(), isNull());
    }

    @Test
    void chamDiemThieuNoiDungThiLlmError() {
        server.expect(once(), requestTo(URL))
                .andRespond(withSuccess("{\"choices\":[]}", MediaType.APPLICATION_JSON));

        LlmException e = assertThrows(LlmException.class, () -> llm.score(request()));

        assertEquals(LlmException.LLM_ERROR, e.getErrorCode());
    }

    @Test
    void chamDiemPhanHoiKhongPhaiJsonThiLlmError() {
        server.expect(once(), requestTo(URL)).andRespond(withSuccess("khong phai json", MediaType.TEXT_PLAIN));

        LlmException e = assertThrows(LlmException.class, () -> llm.score(request()));

        assertEquals(LlmException.LLM_ERROR, e.getErrorCode());
    }

    @Test
    void kiemLoiDungModelRiengVaDocDanhSach() {
        server.expect(once(), requestTo(URL))
                .andExpect(jsonPath("$.model").value("check-model"))
                .andExpect(jsonPath("$.messages[1].content").value(Matchers.allOf(
                        Matchers.containsString("- Ý một"),
                        Matchers.containsString("<transcript>lời thí sinh</transcript>"))))
                .andRespond(withSuccess(chatResponse("""
                        {"errors":[{"quote":"đoạn sai","explanation":"đúng là A"}]}"""),
                        MediaType.APPLICATION_JSON));

        List<KnowledgeError> errors = detector.detect(sessionId, "Câu hỏi?", List.of("Ý một"), "lời thí sinh");

        server.verify();
        assertEquals(1, errors.size());
        assertEquals(1, errors.get(0).position());
        assertEquals("đoạn sai", errors.get(0).quote());
    }

    @Test
    void kiemLoiThieuMangErrorsThiInvalidResult() {
        server.expect(once(), requestTo(URL))
                .andRespond(withSuccess(chatResponse("{\"khac\":1}"), MediaType.APPLICATION_JSON));

        LlmException e = assertThrows(LlmException.class,
                () -> detector.detect(sessionId, "q", List.of("p"), "t"));

        assertEquals(LlmException.INVALID_RESULT, e.getErrorCode());
    }

    @Test
    void kiemLoiMayChuLoiThiLlmError() {
        server.expect(once(), requestTo(URL)).andRespond(withServerError());

        LlmException e = assertThrows(LlmException.class,
                () -> detector.detect(sessionId, "q", List.of("p"), "t"));

        assertEquals(LlmException.LLM_ERROR, e.getErrorCode());
        verify(recorder).record(eq(sessionId), eq(Provider.LLM), anyLong(), isNull());
    }

    @Test
    void doiSchemaGeminiSangJsonSchemaChuan() {
        Map<String, Object> gemini = Map.of(
                "type", "OBJECT",
                "properties", Map.of(
                        "a", Map.of("type", "STRING", "nullable", true),
                        "b", Map.of("type", "ARRAY", "items", Map.of("type", "INTEGER"))));

        Object out = GroqChat.toJsonSchema(gemini);

        Map<?, ?> root = assertInstanceOf(Map.class, out);
        assertEquals("object", root.get("type"));
        Map<?, ?> props = (Map<?, ?>) root.get("properties");
        assertEquals(List.of("string", "null"), ((Map<?, ?>) props.get("a")).get("type"));
        assertTrue(!((Map<?, ?>) props.get("a")).containsKey("nullable"));
        Map<?, ?> b = (Map<?, ?>) props.get("b");
        assertEquals("array", b.get("type"));
        assertEquals("integer", ((Map<?, ?>) b.get("items")).get("type"));
    }
}
