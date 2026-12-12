import json
import tempfile
import unittest
from pathlib import Path

from evalkit import pacing
from evalkit.budget import CallBudget
from evalkit.config import Config, LimitsCommon, ProviderLimits, load_config
from evalkit.pacing import DailyQuotaExceeded, PacedPort, Pacer
from evalkit.providers.base import CallSpec, RawResponse
from evalkit.providers.http import HttpError, post_with_backoff


class FakeClock:
    """Đồng hồ giả: sleep chỉ cộng thời gian, không ngủ thật."""

    def __init__(self):
        self.t = 1000.0
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def make(clock, **kw):
    common = kw.pop("common", LimitsCommon())
    return Pacer(ProviderLimits(**kw), common, "p", clock.now, clock.sleep)


class Resp:
    def __init__(self, status, text="", headers=None):
        self.status_code, self.text, self.headers = status, text, headers or {}


class SlidingWindowTest(unittest.TestCase):
    def test_tokens_per_minute_spaces_calls(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=1000)
        p.reserve(600)
        self.assertEqual(c.sleeps, [])
        p.reserve(600)  # 600+600 > 1000: chờ mục đầu ra khỏi cửa sổ 60s
        self.assertEqual(c.sleeps, [60.0])

    def test_partial_expiry_waits_only_as_needed(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=1000)
        p.reserve(400)
        c.t += 10
        p.reserve(400)
        c.t += 10
        p.reserve(500)  # 800+500>1000: cần mục đầu (t0) ra, còn 40s nữa
        self.assertEqual(c.sleeps, [40.0])

    def test_requests_per_minute(self):
        c = FakeClock()
        p = make(c, requests_per_minute=2)
        p.reserve(1)
        p.reserve(1)
        self.assertEqual(c.sleeps, [])
        p.reserve(1)
        self.assertEqual(c.sleeps, [60.0])

    def test_null_limits_never_wait(self):
        c = FakeClock()
        p = make(c)
        for _ in range(50):
            p.reserve(10 ** 6)
        self.assertEqual(c.sleeps, [])

    def test_call_larger_than_tpm_goes_alone_when_window_empty(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=1000)
        p.reserve(5000)
        self.assertEqual(c.sleeps, [])  # không kẹt mãi
        p.reserve(10)
        self.assertEqual(c.sleeps, [60.0])

    def test_settle_replaces_estimate_with_real_usage(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=1000)
        r = p.reserve(900)
        p.settle(r, {"in": 50, "out": 50})
        p.reserve(900)  # 100 thật + 900 <= 1000
        self.assertEqual(c.sleeps, [])

    def test_settle_without_usage_keeps_estimate(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=1000)
        r = p.reserve(900)
        p.settle(r, None)
        p.reserve(900)
        self.assertEqual(c.sleeps, [60.0])

    def test_estimate_uses_chars_per_token_and_output_estimate(self):
        p = make(FakeClock(), common=LimitsCommon(chars_per_token=3))
        spec = CallSpec("p", "m", "grade", "a" * 30, "b" * 31)  # 61 ký tự -> 21 token vào
        self.assertEqual(p.estimate(spec), 21 + 2000)
        self.assertEqual(p.estimate(CallSpec("p", "m", "check", "", "xyz")), 1 + 1000)


class RateLimitTest(unittest.TestCase):
    def test_retry_after_pauses_provider(self):
        c = FakeClock()
        p = make(c)
        p.on_rate_limited(12, "Rate limit reached, try again")
        p.before_attempt()
        self.assertEqual(c.sleeps, [12.0])

    def test_pause_capped_by_retry_after_cap(self):
        c = FakeClock()
        p = make(c)
        p.on_rate_limited(500, "rate")  # < 600 nên không phải hạn mức ngày
        p.before_attempt()
        self.assertEqual(c.sleeps, [65.0])

    def test_daily_pattern_raises_and_blocks_further_calls(self):
        p = make(FakeClock())
        with self.assertRaises(DailyQuotaExceeded) as cm:
            p.on_rate_limited(3, "Limit 200000 TOKENS PER DAY reached")
        self.assertEqual(cm.exception.provider, "p")
        with self.assertRaises(DailyQuotaExceeded):
            p.reserve(1)

    def test_long_retry_after_means_daily(self):
        p = make(FakeClock())
        with self.assertRaises(DailyQuotaExceeded):
            p.on_rate_limited(3600, "slow down")

    def test_per_minute_message_is_not_daily(self):
        p = make(FakeClock())
        p.on_rate_limited(5, "Rate limit reached on tokens per minute (TPM): Limit 8000")
        self.assertFalse(p.daily_exhausted)


class _SeqPort:
    def __init__(self, script):
        self.budget = CallBudget(20)
        self.script = iter(script)

    def complete(self, call):
        res = post_with_backoff("u", {}, {}, self.budget, [], sleep=lambda s: None,
                                transport=lambda *a: next(self.script))
        return RawResponse(res.text, {"in": 1, "out": 1}, res.http_calls)


class HttpIntegrationTest(unittest.TestCase):
    def post(self, pacer, script, budget, **kw):
        it = iter(script)
        sleeps = []
        with pacing.use(pacer):
            res = post_with_backoff("http://x", {"Authorization": "Bearer K"}, {}, budget, ["K"],
                                    sleep=sleeps.append, transport=lambda *a: next(it), **kw)
        return res, sleeps

    def test_429_retry_goes_through_budget_and_uses_cap_65(self):
        b = CallBudget(10)
        res, sleeps = self.post(make(FakeClock()), [Resp(429, "rate", {"Retry-After": "64"}), Resp(200, "{}")], b)
        self.assertEqual((res.http_calls, b.used), (2, 2))
        self.assertEqual(sleeps, [64.0])  # không bị cắt ở 60 khi có pacer

    def test_without_pacer_cap_stays_60(self):
        b = CallBudget(10)
        it = iter([Resp(429, "", {"Retry-After": "64"}), Resp(200, "{}")])
        sleeps = []
        post_with_backoff("u", {}, {}, b, [], sleep=sleeps.append, transport=lambda *a: next(it))
        self.assertEqual(sleeps, [60.0])

    def test_daily_429_stops_without_retry_and_counts_one_call(self):
        b = CallBudget(10)
        with self.assertRaises(DailyQuotaExceeded):
            self.post(make(FakeClock()), [Resp(429, "quota: requests per day exceeded", {})], b)
        self.assertEqual(b.used, 1)

    def test_pacing_wait_happens_before_transport_not_inside_timeout(self):
        c = FakeClock()
        p = make(c)
        p.on_rate_limited(20, "rate")
        seen = []

        def transport(url, headers, body, timeout):
            seen.append((c.t, timeout))
            return Resp(200, "{}")
        with pacing.use(p):
            post_with_backoff("u", {}, {}, CallBudget(5), [], timeout=7, transport=transport)
        self.assertEqual(c.sleeps, [20.0])
        self.assertEqual(seen, [(1020.0, 7)])  # timeout truyền nguyên cho transport

    def test_retry_attempts_take_extra_request_slot(self):
        c = FakeClock()
        p = make(c, requests_per_minute=2)
        spec = CallSpec("p", "m", "check", "s", "u")
        port = _SeqPort([Resp(503, ""), Resp(200, "{}")])
        PacedPort(port, p).complete(spec)  # reserve = slot 1, retry = slot 2: không chờ
        self.assertEqual((port.budget.used, c.sleeps), (2, []))
        PacedPort(_SeqPort([Resp(200, "{}")]), p).complete(spec)  # cửa sổ đã đầy
        self.assertEqual(c.sleeps, [60.0])


class PacedPortTest(unittest.TestCase):
    def test_complete_reserves_then_settles_real_usage(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=3000)
        seen = []

        class Port:
            def complete(self, call):
                seen.append(pacing.current())
                return RawResponse("{}", {"in": 10, "out": 10}, 1)
        port = PacedPort(Port(), p)
        spec = CallSpec("p", "m", "grade", "s", "u")  # ước lượng 1 + 2000
        port.complete(spec)
        port.complete(spec)  # thật 20 -> không phải chờ dù 2*2001 > 3000
        self.assertEqual(c.sleeps, [])
        self.assertIs(seen[0], p)
        self.assertIsNone(pacing.current())

    def test_error_keeps_estimate_and_clears_current(self):
        c = FakeClock()
        p = make(c, tokens_per_minute=3000)

        class Port:
            def complete(self, call):
                raise HttpError("HTTP_500", "x", 1)
        with self.assertRaises(HttpError):
            PacedPort(Port(), p).complete(CallSpec("p", "m", "grade", "s", "u"))
        self.assertIsNone(pacing.current())
        p.reserve(2000)  # 2001 giữ nguyên + 2000 > 3000
        self.assertEqual(c.sleeps, [60.0])


class ConfigLimitsTest(unittest.TestCase):
    def load(self, raw):
        d = Path(tempfile.mkdtemp()) / "c.json"
        d.write_text(json.dumps(raw), encoding="utf-8")
        return load_config(d)

    def test_missing_keys_use_defaults(self):
        cfg = self.load({})
        self.assertEqual(cfg.limits_for("groq").tokens_per_minute, 8000)
        self.assertEqual(cfg.limits_for("gemini").timeout_seconds, 120)
        self.assertIsNone(cfg.limits_for("gemini").tokens_per_minute)
        self.assertIsNone(cfg.limits_for("groq").requests_per_minute)
        self.assertEqual((cfg.limits_for("groq").concurrency, cfg.limits_for("gemini").concurrency), (1, 1))
        self.assertEqual(cfg.limits_common.chars_per_token, 3)
        self.assertEqual(cfg.limits_common.est_output_tokens, {"grade": 2000, "check": 1000})
        self.assertEqual(cfg.limits_common.retry_after_cap_seconds, 65)
        self.assertEqual(cfg.retry_allowance, 0.1)
        self.assertEqual(cfg.timeout_seconds, 60)  # khóa toàn cục cũ giữ nguyên

    def test_partial_override_and_null(self):
        cfg = self.load({"limits": {"groq": {"tokens_per_minute": None, "requests_per_minute": 30}},
                         "limits_common": {"chars_per_token": 4}, "pilot": {"retry_allowance": 0.2}})
        self.assertIsNone(cfg.limits_for("groq").tokens_per_minute)
        self.assertEqual(cfg.limits_for("groq").requests_per_minute, 30)
        self.assertEqual(cfg.limits_for("gemini").timeout_seconds, 120)
        self.assertEqual(cfg.limits_common.chars_per_token, 4)
        self.assertEqual(cfg.limits_common.retry_after_cap_seconds, 65)
        self.assertEqual(cfg.retry_allowance, 0.2)

    def test_shipped_config_json_matches_defaults(self):
        cfg = load_config()
        self.assertEqual(cfg.limits_for("groq"), Config().limits_for("groq"))
        self.assertEqual(cfg.limits_for("gemini"), Config().limits_for("gemini"))
        self.assertEqual(cfg.limits_common, LimitsCommon())

    def test_for_provider_applies_timeout_only_when_set(self):
        cfg = Config()
        self.assertEqual(cfg.for_provider("gemini").timeout_seconds, 120)
        self.assertEqual(cfg.for_provider("groq").timeout_seconds, 60)

    def test_build_pacers_per_provider(self):
        ps = pacing.build_pacers(Config(), ["groq", "gemini"])
        self.assertEqual(ps["groq"].limits.tokens_per_minute, 8000)
        self.assertIsNone(ps["gemini"].limits.tokens_per_minute)


if __name__ == "__main__":
    unittest.main()


class Server503PauseTest(unittest.TestCase):
    def _post_503(self, headers):
        c = FakeClock()
        p = make(c)
        with pacing.use(p):
            with self.assertRaises(HttpError):
                post_with_backoff("u", {}, {}, CallBudget(5), [], retry=0, sleep=lambda s: None,
                                  transport=lambda *a: Resp(503, "busy", headers))
        return c, p

    def test_f3_503_with_retry_after_sets_shared_pause(self):
        c, p = self._post_503({"Retry-After": "30"})
        p.before_attempt()  # luồng khác của cùng provider phải chờ pause
        self.assertEqual(c.sleeps, [30.0])

    def test_f3_503_retry_after_is_capped(self):
        c, p = self._post_503({"Retry-After": "9999"})
        p.before_attempt()
        self.assertEqual(c.sleeps, [p.retry_after_cap])

    def test_f3_503_without_retry_after_sets_no_pause(self):
        c, p = self._post_503({})
        p.before_attempt()
        self.assertEqual(c.sleeps, [])
