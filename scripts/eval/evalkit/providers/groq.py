"""Adapter Groq chat/completions (Java: GroqChat.java:29-52). Không reasoning_effort/max_tokens (AC-13)."""

import json
from typing import Callable, Dict, Optional

from ..budget import CallBudget
from ..config import Config
from ..port.schema import groq_system
from .base import CallSpec, RawResponse
from .http import default_transport, post_with_backoff

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"  # application.yml:46
DEFAULT_LLM_MODEL = "openai/gpt-oss-120b"  # application.yml:48
DEFAULT_CHECK_MODEL = "openai/gpt-oss-120b"  # application.yml:49


def models_from_env(env: Dict[str, str]) -> Dict[str, str]:
    return {
        "grade": env.get("GROQ_LLM_MODEL") or DEFAULT_LLM_MODEL,
        "check": env.get("GROQ_CHECK_MODEL") or DEFAULT_CHECK_MODEL,
    }


class GroqProvider:
    name = "groq"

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
        system = groq_system(call.system, call.schema) if call.schema is not None else call.system
        return {
            "model": call.model,
            "temperature": call.temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": call.user},
            ],
        }

    def complete(self, call: CallSpec) -> RawResponse:
        kwargs = {"sleep": self._sleep} if self._sleep else {}
        res = post_with_backoff(
            self._base + "/chat/completions",
            {"Authorization": "Bearer " + self._key, "Content-Type": "application/json"},
            self.build_body(call), self._budget, [self._key],
            retry=self._cfg.retry, backoff=self._cfg.backoff_seconds,
            timeout=self._cfg.timeout_seconds, transport=self._transport, **kwargs)
        try:
            root = json.loads(res.text)
        except ValueError:
            root = {}
        try:
            text = root["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            text = ""
        u = root.get("usage") if isinstance(root, dict) else None
        u = u if isinstance(u, dict) else {}
        p, c, t = u.get("prompt_tokens"), u.get("completion_tokens"), u.get("total_tokens")
        if isinstance(p, int) and isinstance(c, int):
            usage = {"in": p, "out": c}
        else:
            usage = {"in": t if isinstance(t, int) else 0, "out": 0}
        return RawResponse(text if isinstance(text, str) else "", usage, res.http_calls)
