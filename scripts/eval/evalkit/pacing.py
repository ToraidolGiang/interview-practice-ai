"""Giãn lượt gọi theo hạn mức nhà cung cấp: cửa sổ trượt 60s theo token và request (T15).

Pacer không biết HTTP: http.py gọi before_attempt()/on_rate_limited() qua `current()`, PacedPort bọc
LlmPort để reserve/settle quanh mỗi complete(). Đồng hồ và sleep được tiêm để test không ngủ thật.
Thông điệp 429 chỉ được so khớp (đã redact ở http.py), không bao giờ lưu.
"""

import math
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, Optional

from .config import Config, LimitsCommon, ProviderLimits

WINDOW_SECONDS = 60.0

_local = threading.local()


class DailyQuotaExceeded(Exception):
    """Hạn mức NGÀY của provider đã cạn: không retry, runner dừng nhận việc mới cho provider này."""

    def __init__(self, provider: str):
        self.provider = provider
        super().__init__("Hạn mức ngày của '%s' có vẻ đã cạn" % provider)


@dataclass
class Reservation:
    entry: dict  # {"t": thời điểm, "tokens": số token đang tính trong cửa sổ}


def current() -> Optional["Pacer"]:
    return getattr(_local, "pacer", None)


@contextmanager
def use(pacer: Optional["Pacer"]):
    prev = current()
    _local.pacer = pacer
    try:
        yield
    finally:
        _local.pacer = prev


class Pacer:
    def __init__(self, limits: ProviderLimits, common: Optional[LimitsCommon] = None, name: str = "",
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.name = name
        self.limits = limits
        self.common = common or LimitsCommon()
        self._clock, self._sleep = clock, sleep
        self._lock = threading.Lock()
        self._tokens = []    # [{"t", "tokens"}] theo thứ tự thời gian
        self._requests = []  # [t]
        self._pause_until = 0.0
        self.daily_exhausted = False
        self._tl = threading.local()  # lượt đang chạy của luồng: {"res", "attempts"}

    @property
    def retry_after_cap(self) -> float:
        return self.common.retry_after_cap_seconds

    def estimate(self, call) -> int:
        chars = len(call.system or "") + len(call.user or "")
        return math.ceil(chars / self.common.chars_per_token) + int(self.common.est_output_tokens.get(call.kind, 0))

    # ---- cửa sổ trượt ----
    def _prune(self, now):
        cut = now - WINDOW_SECONDS
        self._tokens = [e for e in self._tokens if e["t"] > cut]
        self._requests = [t for t in self._requests if t > cut]

    def _token_wait(self, now, est) -> float:
        tpm = self.limits.tokens_per_minute
        if tpm is None or not self._tokens:
            return 0.0
        if est > tpm:  # lượt vượt hạn mức: chỉ đi một mình khi cửa sổ rỗng
            return self._tokens[-1]["t"] + WINDOW_SECONDS - now
        total = sum(e["tokens"] for e in self._tokens)
        until = now
        for e in self._tokens:
            if total + est <= tpm:
                break
            total -= e["tokens"]
            until = e["t"] + WINDOW_SECONDS
        return until - now

    def _request_wait(self, now) -> float:
        rpm = self.limits.requests_per_minute
        if rpm is None or len(self._requests) < rpm:
            return 0.0
        return self._requests[len(self._requests) - rpm] + WINDOW_SECONDS - now

    def _acquire(self, est: Optional[int], take_request: bool) -> Optional[dict]:
        """Chờ tới khi đủ chỗ trong cửa sổ rồi ghi nhận; est None = không tính token."""
        while True:
            with self._lock:
                if self.daily_exhausted:
                    raise DailyQuotaExceeded(self.name)
                now = self._clock()
                self._prune(now)
                wait = max(self._pause_until - now,
                           self._token_wait(now, est) if est is not None else 0.0,
                           self._request_wait(now) if take_request else 0.0)
                if wait <= 0:
                    entry = None
                    if take_request:
                        self._requests.append(now)
                    if est is not None:
                        entry = {"t": now, "tokens": est}
                        self._tokens.append(entry)
                    return entry
            self._sleep(wait)

    # ---- API ----
    def reserve(self, est: int) -> Reservation:
        """Giữ chỗ token + một slot request cho lượt đầu của complete()."""
        res = Reservation(self._acquire(max(0, int(est)), True))
        self._tl.state = {"res": res, "attempts": 0}
        return res

    def settle(self, res: Reservation, usage: Optional[Dict[str, int]]) -> None:
        """Thay ước lượng bằng token thật; usage thiếu/0 thì giữ ước lượng."""
        real = int((usage or {}).get("in", 0) or 0) + int((usage or {}).get("out", 0) or 0)
        with self._lock:
            if real > 0:
                res.entry["tokens"] = real
        st = getattr(self._tl, "state", None)
        if st is not None and st["res"] is res:
            self._tl.state = None

    def before_attempt(self) -> None:
        """Gọi ngay trước budget.acquire(): chờ pause; lượt retry (hoặc gọi lẻ) chiếm thêm một slot request."""
        st = getattr(self._tl, "state", None)
        if st is None:
            self._acquire(None, True)
            return
        first = st["attempts"] == 0
        st["attempts"] += 1
        self._acquire(None, not first)

    def on_server_busy(self, retry_after: Optional[float]) -> None:
        """503 có Retry-After: đặt pause chung của provider như 429 (không bao giờ là hạn mức ngày)."""
        if retry_after is None:
            return
        with self._lock:
            self._pause_until = max(self._pause_until,
                                    self._clock() + min(max(retry_after, 0.0), self.retry_after_cap))

    def on_rate_limited(self, retry_after: Optional[float], body: str = "") -> None:
        """429: hạn mức ngày -> DailyQuotaExceeded; ngược lại đặt pause theo Retry-After cho cả provider."""
        low = (body or "").lower()
        daily = any(p.lower() in low for p in self.common.daily_patterns)
        if not daily and retry_after is not None and retry_after > self.common.daily_retry_after_seconds:
            daily = True
        with self._lock:
            if daily:
                self.daily_exhausted = True
            elif retry_after is not None:
                self._pause_until = max(self._pause_until,
                                        self._clock() + min(max(retry_after, 0.0), self.retry_after_cap))
        if daily:
            raise DailyQuotaExceeded(self.name)


class PacedPort:
    """Bọc LlmPort: reserve -> gọi (pacer là `current()` cho http.py) -> settle bằng usage thật."""

    def __init__(self, port, pacer: Pacer):
        self._port, self.pacer = port, pacer

    def complete(self, call):
        res = self.pacer.reserve(self.pacer.estimate(call))
        raw = None
        try:
            with use(self.pacer):
                raw = self._port.complete(call)
            return raw
        finally:
            self.pacer.settle(res, raw.usage if raw is not None else None)


def build_pacers(cfg: Config, names: Iterable[str], clock=time.monotonic, sleep=time.sleep) -> Dict[str, Pacer]:
    return {n: Pacer(cfg.limits_for(n), cfg.limits_common, n, clock, sleep) for n in names}
