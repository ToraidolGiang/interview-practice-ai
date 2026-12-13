"""Adapter Gemini generateContent (Java: GeminiLlmClient.java:48-72, GeminiKnowledgeErrorDetector.java:70-93)."""

import json
from typing import Callable, Dict, Optional

from ..budget import CallBudget
from ..config import Config
from .base import CallSpec, RawResponse
from .http import default_transport, post_with_backoff

DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com"  # application.yml:41
DEFAULT_LLM_MODEL = "gemini-3.8-flash"  # application.yml:43
DEFAULT_CHECK_MODEL = "gemini-3-flash-preview"  # application.yml:61
CHECK_THINKING_LEVEL = "minimal"  # application.yml:62


def models_from_env(env: Dict[str, str]) -> Dict[str, str]:
    return {
        "grade": env.get("GEMINI_LLM_MODEL") or DEFAULT_LLM_MODEL,
        "check": env.get("GEMINI_CHECK_MODEL") or DEFAULT_CHECK_MODEL,
    }


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, budget: CallBudget, config: Optional[Config] = None,
                 base_url: str = DEFAULT_BASE_URL, sleep: Optional[Callable] = None,
                 transport: Callable = default_transport):
        self._key = api_key
        self._budget = budget
        self._cfg = config or Config()
        self._base = base_url.rstrip("/")
        self._sleep = sleep
        self._transport = transport

    def build_body(self, call: CallSpec) -> dict:
        gen = {"temperature": call.temperature, "responseMimeType": "application/json"}
        if call.schema is not None:
            gen["responseSchema"] = call.schema
        if call.kind == "check":
            gen["thinkingConfig"] = {"thinkingLevel": CHECK_THINKING_LEVEL}
        return {
            "systemInstruction": {"parts": [{"text": call.system}]},
            "contents": [{"role": "user", "parts": [{"text": call.user}]}],
            "generationConfig": gen,
        }

    def complete(self, call: CallSpec) -> RawResponse:
        kwargs = {"sleep": self._sleep} if self._sleep else {}
        res = post_with_backoff(
            "%s/v1beta/models/%s:generateContent" % (self._base, call.model),
            {"x-goog-api-key": self._key, "Content-Type": "application/json"},
            self.build_body(call), self._budget, [self._key],
            retry=self._cfg.retry, backoff=self._cfg.backoff_seconds,
            timeout=self._cfg.timeout_seconds, transport=self._transport, **kwargs)
        return RawResponse(_text(res.text), _usage(res.text), res.http_calls)


def _text(raw: str) -> str:
    """candidates[0].content.parts[0].text; thiếu thì trả rỗng (validator sẽ đánh INVALID)."""
    try:
        t = json.loads(raw)["candidates"][0]["content"]["parts"][0]["text"]
    except (ValueError, KeyError, IndexError, TypeError):
        return ""
    return t if isinstance(t, str) else ""


def _usage(raw: str) -> Dict[str, int]:
    try:
        u = json.loads(raw).get("usageMetadata") or {}
    except (ValueError, AttributeError):
        u = {}
    total = u.get("totalTokenCount")
    total = total if isinstance(total, int) else 0
    p, c = u.get("promptTokenCount"), u.get("candidatesTokenCount")
    if isinstance(p, int) and isinstance(c, int):
        return {"in": p, "out": c}
    return {"in": total, "out": 0}
