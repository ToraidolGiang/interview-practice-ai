"""Hợp đồng nội bộ giữa pipeline và provider (tương đương LlmClient phía backend)."""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Protocol


@dataclass(frozen=True)
class CallSpec:
    provider: str
    model: str
    kind: str  # "grade" | "check"
    system: str
    user: str
    schema: Optional[Dict[str, Any]] = None
    temperature: float = 0.2
    attempt: int = 1
    repeat: int = 0


@dataclass
class RawResponse:
    body_text: str
    usage: Dict[str, int] = field(default_factory=lambda: {"in": 0, "out": 0})
    http_calls: int = 1


class LlmPort(Protocol):
    def complete(self, call: CallSpec) -> RawResponse:
        ...
