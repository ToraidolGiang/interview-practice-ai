"""Gọi HTTP POST JSON với retry hạ tầng + backoff; khóa luôn bị che (AC-3, AC-11).

Không lưu/ghi header; mọi thông điệp lỗi đi qua redact.
"""

import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional

import requests

from .. import pacing
from ..budget import CallBudget
from ..secrets import redact

RETRYABLE_STATUS = (429, 503)
MAX_RETRY_AFTER = 60.0


class HttpError(Exception):
    """Lỗi HTTP đã được che khóa. code dùng cho kết quả ERROR_<mã>."""

    def __init__(self, code: str, message: str, http_calls: int):
        self.code = code
        self.http_calls = http_calls
        super().__init__(message)


@dataclass
class HttpResult:
    text: str
    http_calls: int


def default_transport(url, headers, json_body, timeout):
    return requests.post(url, headers=headers, json=json_body, timeout=timeout)


def _retry_after_raw(resp) -> Optional[float]:
    try:
        return max(float((getattr(resp, "headers", None) or {}).get("Retry-After")), 0.0)
    except (TypeError, ValueError):
        return None


def post_with_backoff(
    url: str,
    headers: Dict[str, str],
    body: Dict[str, Any],
    budget: CallBudget,
    secrets: Iterable[str],
    retry: int = 3,
    backoff: Iterable[float] = (2, 4, 8),
    timeout: float = 60,
    sleep: Callable[[float], None] = time.sleep,
    transport: Callable = default_transport,
) -> HttpResult:
    """Tối đa 1 + retry lượt; mỗi lượt đếm vào budget trước khi gửi.

    429/503/timeout/ConnectionError được retry (429/503 ưu tiên Retry-After);
    4xx khác không retry. BudgetExhausted/DailyQuotaExceeded lan thẳng ra ngoài.
    """
    secrets = [s for s in secrets if s]
    pacer = pacing.current()  # None khi không chạy dưới PacedPort: hành vi cũ, trần Retry-After 60s
    cap = pacer.retry_after_cap if pacer else MAX_RETRY_AFTER
    waits: List[float] = list(backoff)
    calls = 0
    last_code, last_msg = "ERROR", ""
    for i in range(retry + 1):
        if pacer:
            pacer.before_attempt()  # chờ pacing nằm ngoài timeout HTTP (chỉ áp lên transport)
        budget.acquire()
        calls += 1
        wait_hint = None
        try:
            resp = transport(url, headers, body, timeout)
        except requests.Timeout:
            last_code, last_msg = "TIMEOUT", "Hết thời gian chờ"
        except requests.ConnectionError as e:
            last_code, last_msg = "CONNECTION", "Lỗi kết nối: " + redact(type(e).__name__, secrets)
        except requests.RequestException as e:
            raise HttpError("REQUEST", "Lỗi yêu cầu: " + redact(type(e).__name__, secrets), calls) from None
        else:
            status = resp.status_code
            if 200 <= status < 300:
                return HttpResult(resp.text, calls)
            snippet = redact((resp.text or "")[:300], secrets)
            last_code, last_msg = "HTTP_%d" % status, "HTTP %d: %s" % (status, snippet)
            if status not in RETRYABLE_STATUS:
                raise HttpError(last_code, last_msg, calls)
            raw_wait = _retry_after_raw(resp)
            if status == 429 and pacer:
                pacer.on_rate_limited(raw_wait, snippet)  # có thể ném DailyQuotaExceeded
            elif status == 503 and pacer:
                pacer.on_server_busy(raw_wait)
            wait_hint = None if raw_wait is None else min(raw_wait, cap)
        if i < retry:
            delay = wait_hint if wait_hint is not None else (waits[min(i, len(waits) - 1)] if waits else 0)
            sleep(delay)
    raise HttpError(last_code, "Hết lượt retry (%d lượt): %s" % (calls, last_msg), calls)
