import json
import unittest

from evalkit.budget import BudgetExhausted, CallBudget
from evalkit.providers.base import CallSpec
from evalkit.providers.fake import FakeProvider
from evalkit.providers.gemini import GeminiProvider, models_from_env as g_models
from evalkit.providers.groq import GroqProvider, models_from_env as q_models
from evalkit.port.schema import groq_system

KEY = "FAKE-KEY-999"
SCHEMA = {"type": "OBJECT", "properties": {"a": {"type": "STRING", "nullable": True}}}


class Resp:
    def __init__(self, status, text):
        self.status_code, self.text, self.headers = status, text, {}


class Rec:
    def __init__(self, resp):
        self.resp, self.seen = resp, []

    def __call__(self, url, headers, body, timeout):
        self.seen.append((url, dict(headers), body, timeout))
        return self.resp


def spec(provider, kind="grade", temp=0.2):
    return CallSpec(provider, "m1", kind, "SYS", "USER", SCHEMA, temp)


class GeminiTest(unittest.TestCase):
    def test_request_and_parse(self):
        raw = json.dumps({"candidates": [{"content": {"parts": [{"text": "{\"x\":1}"}]}}],
                          "usageMetadata": {"totalTokenCount": 42}})
        t = Rec(Resp(200, raw))
        r = GeminiProvider(KEY, CallBudget(5), transport=t).complete(spec("gemini"))
        url, headers, body, timeout = t.seen[0]
        self.assertTrue(url.endswith("/v1beta/models/m1:generateContent"))
        self.assertEqual(headers["x-goog-api-key"], KEY)
        self.assertNotIn(KEY, url)
        gen = body["generationConfig"]
        self.assertEqual((gen["temperature"], gen["responseMimeType"], gen["responseSchema"]),
                         (0.2, "application/json", SCHEMA))
        self.assertNotIn("thinkingConfig", gen)
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], "SYS")
        self.assertEqual(timeout, 60)
        self.assertEqual((r.body_text, r.usage, r.http_calls), ('{"x":1}', {"in": 42, "out": 0}, 1))

    def test_check_has_thinking_minimal(self):
        t = Rec(Resp(200, "{}"))
        r = GeminiProvider(KEY, CallBudget(5), transport=t).complete(spec("gemini", "check", 0.1))
        gen = t.seen[0][2]["generationConfig"]
        self.assertEqual(gen["thinkingConfig"], {"thinkingLevel": "minimal"})
        self.assertEqual(gen["temperature"], 0.1)
        self.assertEqual(r.body_text, "")

    def test_budget_enforced(self):
        t = Rec(Resp(200, "{}"))
        with self.assertRaises(BudgetExhausted):
            GeminiProvider(KEY, CallBudget(0), transport=t).complete(spec("gemini"))
        self.assertEqual(t.seen, [])

    def test_models_from_env(self):
        self.assertEqual(g_models({})["grade"], "gemini-3.8-flash")
        self.assertEqual(g_models({"GEMINI_CHECK_MODEL": "z"})["check"], "z")


class GroqTest(unittest.TestCase):
    def test_request_and_parse(self):
        raw = json.dumps({"choices": [{"message": {"content": "{\"y\":2}"}}], "usage": {"total_tokens": 7}})
        t = Rec(Resp(200, raw))
        r = GroqProvider(KEY, CallBudget(5), transport=t).complete(spec("groq"))
        url, headers, body, _ = t.seen[0]
        self.assertTrue(url.endswith("/chat/completions"))
        self.assertEqual(headers["Authorization"], "Bearer " + KEY)
        self.assertEqual(body["response_format"], {"type": "json_object"})
        self.assertNotIn("reasoning_effort", body)
        self.assertNotIn("max_tokens", body)
        self.assertEqual(body["messages"][0]["content"], groq_system("SYS", SCHEMA))
        self.assertEqual(body["messages"][1], {"role": "user", "content": "USER"})
        self.assertEqual((r.body_text, r.usage), ('{"y":2}', {"in": 7, "out": 0}))

    def test_missing_content_is_empty(self):
        t = Rec(Resp(200, "not json"))
        self.assertEqual(GroqProvider(KEY, CallBudget(5), transport=t).complete(spec("groq")).body_text, "")

    def test_models_from_env(self):
        self.assertEqual(q_models({})["check"], "openai/gpt-oss-120b")


class SecretsTest(unittest.TestCase):
    def test_error_has_no_key_and_nothing_cached_in_response(self):
        from evalkit.providers.http import HttpError
        t = Rec(Resp(401, "bad key " + KEY))
        with self.assertRaises(HttpError) as cm:
            GroqProvider(KEY, CallBudget(5), transport=t).complete(spec("groq"))
        self.assertNotIn(KEY, str(cm.exception))

    def test_raw_response_has_no_header(self):
        t = Rec(Resp(200, "{}"))
        r = GroqProvider(KEY, CallBudget(5), transport=t).complete(spec("groq"))
        self.assertNotIn(KEY, repr(vars(r)))


class FakeTest(unittest.TestCase):
    def test_deterministic_sequence_and_record(self):
        f = FakeProvider(["a", "b"])
        outs = [f.complete(spec("fake")).body_text for _ in range(3)]
        self.assertEqual(outs, ["a", "b", "b"])
        self.assertEqual(len(f.calls), 3)

    def test_callable(self):
        self.assertEqual(FakeProvider(lambda c: c.user).complete(spec("fake")).body_text, "USER")


if __name__ == "__main__":
    unittest.main()
