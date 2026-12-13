"""Nạp config.json -> dataclass; thiếu khóa thì dùng mặc định (G5)."""

import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config.json"


@dataclass(frozen=True)
class ProviderLimits:
    """Hạn mức một provider; None = không biết/không giãn theo đại lượng đó (T15)."""
    tokens_per_minute: Optional[int] = None
    requests_per_minute: Optional[int] = None
    concurrency: int = 1
    timeout_seconds: Optional[float] = None  # None = dùng timeout toàn cục


@dataclass(frozen=True)
class LimitsCommon:
    """Tham số pacing dùng chung. Giá trị mặc định chưa xác minh với nhà cung cấp (xem design.md)."""
    chars_per_token: float = 3
    est_output_tokens: Dict[str, int] = field(default_factory=lambda: {"grade": 2000, "check": 1000})
    retry_after_cap_seconds: float = 65
    daily_retry_after_seconds: float = 600
    daily_patterns: Tuple[str, ...] = ("per day", "TPD", "RPD", "daily", "requests per day", "tokens per day")


# groq tpm=8000 thấy ở header pilot; hạn mức ngày/mọi hạn mức Gemini CHƯA XÁC MINH nên để None.
DEFAULT_LIMITS = {
    "groq": ProviderLimits(tokens_per_minute=8000),
    "gemini": ProviderLimits(timeout_seconds=120),
}


@dataclass(frozen=True)
class Config:
    retry: int = 3
    backoff_seconds: List[float] = field(default_factory=lambda: [2, 4, 8])
    timeout_seconds: float = 60
    concurrency: int = 2
    prices: Dict[str, Dict[str, float]] = field(default_factory=dict)
    forbidden_phrases: List[str] = field(default_factory=list)
    bootstrap_n: int = 2000
    bootstrap_seed: int = 20261204
    pilot_n: int = 5
    small_n: int = 30  # nhóm có n nhỏ hơn ngưỡng này bị gắn cờ "mẫu nhỏ" (AC-22)
    review_top_n: int = 30  # số câu lệch xuất cho người rà (AC-30)
    limits: Dict[str, ProviderLimits] = field(default_factory=lambda: dict(DEFAULT_LIMITS))
    limits_common: LimitsCommon = field(default_factory=LimitsCommon)
    retry_allowance: float = 0.1  # phụ cấp retry cho trần --max-calls gợi ý (pilot.retry_allowance)

    def limits_for(self, name: str) -> ProviderLimits:
        return self.limits.get(name, ProviderLimits())

    def for_provider(self, name: str) -> "Config":
        """Bản cấu hình cho adapter của provider: timeout theo limits.<provider> nếu có."""
        lim = self.limits_for(name)
        if lim.timeout_seconds is None:
            return self
        return replace(self, timeout_seconds=float(lim.timeout_seconds))


def _opt(v, cast):
    return None if v is None else cast(v)


def _parse_limits(raw: dict) -> Dict[str, ProviderLimits]:
    out = dict(DEFAULT_LIMITS)
    for name, v in (raw or {}).items():
        base = out.get(name, ProviderLimits())
        v = v or {}
        out[name] = ProviderLimits(
            tokens_per_minute=_opt(v["tokens_per_minute"], int) if "tokens_per_minute" in v else base.tokens_per_minute,
            requests_per_minute=_opt(v["requests_per_minute"], int) if "requests_per_minute" in v else base.requests_per_minute,
            concurrency=max(1, int(v.get("concurrency", base.concurrency))),
            timeout_seconds=_opt(v["timeout_seconds"], float) if "timeout_seconds" in v else base.timeout_seconds)
    return out


def _parse_common(raw: dict) -> LimitsCommon:
    d = LimitsCommon()
    raw = raw or {}
    return LimitsCommon(
        chars_per_token=float(raw.get("chars_per_token", d.chars_per_token)),
        est_output_tokens={**d.est_output_tokens, **{k: int(v) for k, v in (raw.get("est_output_tokens") or {}).items()}},
        retry_after_cap_seconds=float(raw.get("retry_after_cap_seconds", d.retry_after_cap_seconds)),
        daily_retry_after_seconds=float(raw.get("daily_retry_after_seconds", d.daily_retry_after_seconds)),
        daily_patterns=tuple(raw.get("daily_patterns", d.daily_patterns)))


def load_config(path=None) -> Config:
    p = Path(path) if path else DEFAULT_PATH
    raw = json.loads(p.read_text(encoding="utf-8"))
    d = Config()
    boot = raw.get("bootstrap", {})
    pilot = raw.get("pilot", {})
    return Config(
        retry=int(raw.get("retry", d.retry)),
        backoff_seconds=list(raw.get("backoff_seconds", d.backoff_seconds)),
        timeout_seconds=float(raw.get("timeout_seconds", d.timeout_seconds)),
        concurrency=int(raw.get("concurrency", d.concurrency)),
        prices=dict(raw.get("prices", {})),
        forbidden_phrases=list(raw.get("forbidden_phrases", [])),
        bootstrap_n=int(boot.get("n", d.bootstrap_n)),
        bootstrap_seed=int(boot.get("seed", d.bootstrap_seed)),
        pilot_n=int(pilot.get("n", d.pilot_n)),
        small_n=int(raw.get("small_n", d.small_n)),
        review_top_n=int(raw.get("review_top_n", d.review_top_n)),
        limits=_parse_limits(raw.get("limits")),
        limits_common=_parse_common(raw.get("limits_common")),
        retry_allowance=float(pilot.get("retry_allowance", d.retry_allowance)),
    )
