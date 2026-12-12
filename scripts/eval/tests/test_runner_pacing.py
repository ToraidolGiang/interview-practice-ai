import json
import tempfile
import threading
import unittest
from pathlib import Path

import cli
from evalkit import pilot
from evalkit.budget import CallBudget
from evalkit.config import Config, ProviderLimits
from evalkit.pacing import DailyQuotaExceeded, Pacer, build_pacers
from evalkit.providers.base import RawResponse
from evalkit.providers.fake import FakeProvider
from evalkit.providers.http import post_with_backoff
from evalkit.runner import run
from tests.support_t5 import FAKE_KEY, MODELS, BudgetedFake, router, sample
from tests.test_cli import ENV, Harness
from tests.test_pacing import FakeClock, Resp

SAMPLES = [sample("s%d" % i) for i in range(3)]


class Tracker(FakeProvider):
    """Ghi số luồng đồng thời và (tùy chọn) gặp nhau ở một rào chắn."""

    def __init__(self, barrier=None, fail_after=None):
        super().__init__(router())
        self.lock = threading.Lock()
        self.active = self.max_active = self.n = 0
        self.barrier, self.fail_after = barrier, fail_after

    def complete(self, call):
        with self.lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.n += 1
            n = self.n
        try:
            if self.barrier is not None and n == 1:
                self.barrier.wait(5)
            if self.fail_after is not None and n > self.fail_after:
                raise DailyQuotaExceeded("a")
            return super().complete(call)
        finally:
            with self.lock:
                self.active -= 1


class RunnerPacingTest(unittest.TestCase):
    def setUp(self):
        self.out = Path(tempfile.mkdtemp())

    def go(self, ports, budget=None, samples=SAMPLES, **kw):
        provs = {n: {"port": p, "models": MODELS} for n, p in ports.items()}
        limits = {n: ProviderLimits() for n in ports}
        return run(samples, provs, self.out, budget or CallBudget(1000), 2, 1, False, [FAKE_KEY],
                   limits=limits, pacers=kw.pop("pacers", None) or {}, **kw)

    def test_two_providers_run_in_parallel_each_sequential(self):
        barrier = threading.Barrier(2)  # chỉ qua được khi hai provider cùng đang trong complete()
        a, b = Tracker(barrier), Tracker(barrier)
        res = self.go({"a": a, "b": b})
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual((a.max_active, b.max_active), (1, 1))  # concurrency 1 mỗi provider
        self.assertEqual(res["state"]["done"], 6)

    def test_daily_quota_stops_that_provider_only_exit_4_and_resumes(self):
        a, b = Tracker(fail_after=2), Tracker()  # a: 2 lượt (chấm + kiểm lỗi) của mẫu đầu rồi hết hạn mức ngày
        res = self.go({"a": a, "b": b})
        st = res["state"]
        self.assertEqual(res["exit_code"], 4)
        self.assertEqual((st["complete"], st["reason"]), (False, "daily_quota:a"))
        self.assertEqual(st["done"], 3 + 1)  # b xong cả 3, a xong 1
        on_disk = json.loads((self.out / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(on_disk["reason"], "daily_quota:a")
        a2 = Tracker()
        res2 = self.go({"a": a2, "b": Tracker()})
        self.assertEqual(res2["exit_code"], 0)
        self.assertEqual(a2.n, 4)  # mẫu đầu lấy từ cache: chỉ 2 mẫu còn lại x 2 lượt

    def test_reason_joins_budget_and_daily(self):
        a = Tracker(fail_after=0)
        res = self.go({"a": a, "b": Tracker()}, budget=CallBudget(1))
        self.assertEqual(res["exit_code"], 4)
        self.assertIn("daily_quota:a", res["state"]["reason"])

    def test_limits_none_keeps_old_behaviour(self):
        p = Tracker()
        res = run(SAMPLES, {"a": {"port": p, "models": MODELS}}, self.out, CallBudget(100), 2, 1, False, [])
        self.assertEqual((res["exit_code"], res["state"]["reason"]), (0, None))

    def test_pacer_wraps_port_and_spaces_runs_without_real_sleep(self):
        c = FakeClock()
        pacer = Pacer(ProviderLimits(tokens_per_minute=3000), None, "a", c.now, c.sleep)
        res = self.go({"a": Tracker()}, pacers={"a": pacer})
        self.assertEqual(res["exit_code"], 0)
        # usage thật 15/lượt << ước lượng, nên chỉ lượt đầu mỗi ước lượng chờ nhau; không ngủ thật dù đã chạy 6 lượt
        self.assertLessEqual(len(c.sleeps), 6)

    def test_infra_retry_still_counts_budget_with_pacing(self):
        c = FakeClock()
        pacer = Pacer(ProviderLimits(), None, "a", c.now, c.sleep)
        budget = CallBudget(1000)

        class Port:
            def __init__(self):
                self.first = True

            def complete(self, call):
                seq = [Resp(429, "slow", {"Retry-After": "1"}), Resp(200, "{}")]
                it = iter(seq)
                r = post_with_backoff("u", {}, {}, budget, [], sleep=lambda s: None, transport=lambda *a: next(it))
                body = router()(call)
                return RawResponse(body, {"in": 1, "out": 1}, r.http_calls)
        res = self.go({"a": Port()}, budget=budget, samples=SAMPLES[:1], pacers={"a": pacer})
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual(budget.used, 4)  # 2 complete x (429 + 200)
        self.assertEqual(res["state"]["http_calls"], 4)

    def test_no_key_or_header_in_state_or_files_on_daily_429(self):
        c = FakeClock()
        pacer = Pacer(ProviderLimits(), None, "a", c.now, c.sleep)
        budget = CallBudget(50)

        class Port:
            def complete(self, call):
                body = "tokens per day exceeded Authorization: Bearer " + FAKE_KEY
                return_ = post_with_backoff("u", {"Authorization": "Bearer " + FAKE_KEY}, {}, budget, [FAKE_KEY],
                                            sleep=lambda s: None, transport=lambda *a: Resp(429, body, {}))
                return return_
        res = self.go({"a": Port()}, budget=budget, pacers={"a": pacer})
        self.assertEqual(res["state"]["reason"], "daily_quota:a")
        for f in self.out.rglob("*"):
            if f.is_file():
                text = f.read_text(encoding="utf-8", errors="replace")
                self.assertNotIn(FAKE_KEY, text, str(f))
                self.assertNotIn("Bearer", text, str(f))


class CliDailyQuotaTest(unittest.TestCase):
    def test_cli_exit_4_with_daily_quota_reason(self):
        h = Harness(2)

        def factory(names, keys, budget, cfg, env):
            return {n: {"port": Tracker(fail_after=0), "models": MODELS} for n in names}
        code, out, err = h.main(["run", "--max-calls", "50", "--out-dir", str(h.out)], factory=factory)
        self.assertEqual(code, 4)
        st = json.loads((h.out / "state.json").read_text(encoding="utf-8"))
        self.assertFalse(st["complete"])
        self.assertTrue(st["reason"].startswith("daily_quota:"))
        self.assertIn("hạn mức ngày", err)


class PilotPacingTest(unittest.TestCase):
    def _run(self, cfg, infra_calls=1, max_calls=200):
        from tests.test_pilot import gold
        d = tempfile.mkdtemp()
        budget = CallBudget(max_calls)
        fake = BudgetedFake(budget, router(), infra_calls=infra_calls)
        samples = pilot.select_pilot_samples(gold(), 5, 3)
        lines = []
        code = pilot.run_pilot(samples, {"fake": {"port": fake, "models": MODELS}}, d, budget, cfg,
                               144, 36, [FAKE_KEY], lines.append)
        return code, "\n".join(lines)

    def test_min_time_from_token_limit(self):
        cfg = Config(limits={"fake": ProviderLimits(tokens_per_minute=100)})
        code, out = self._run(cfg)
        self.assertEqual(code, 0)
        self.assertIn("thời gian ước tính tối thiểu cho 144 mẫu: 31 phút 20 giây", out)  # 3132 token / 100 * 60s

    def test_min_time_line_printed_without_limits_using_observed_latency(self):
        code, out = self._run(Config(limits={}))
        self.assertIn("thời gian ước tính tối thiểu cho 144 mẫu:", out)

    def test_ceiling_ignores_429_retries_and_prints_them_separately(self):
        _, base = self._run(Config())
        code, out = self._run(Config(), infra_calls=3)  # mỗi complete() thêm 2 lượt retry
        self.assertIn("retry quan sát: 20 lượt (không đưa vào ngoại suy)", out)
        pick = lambda s: [l for l in s.splitlines() if "GỢI Ý" in l][0].split("): ")[1].split(".")[0]
        self.assertEqual(pick(out), pick(base))
        self.assertIn("phụ cấp retry 10%", out)

    def test_allowance_is_configurable(self):
        _, out = self._run(Config(retry_allowance=0.0))
        self.assertIn(": 282.", out)  # ceil(208.8*1.3)+10+0


if __name__ == "__main__":
    unittest.main()


class CachedResultsWhenDailyStoppedTest(unittest.TestCase):
    def test_f2_cached_sample_still_in_results_when_provider_stopped_by_daily_quota(self):
        out = Path(tempfile.mkdtemp())
        s = [sample("s%d" % i) for i in range(3)]

        def go(port, samples):
            return run(samples, {"a": {"port": port, "models": MODELS}}, out, CallBudget(1000), 2, 1, False,
                       [FAKE_KEY], limits={"a": ProviderLimits()}, pacers={})
        go(Tracker(), [s[2]])  # s2 vào cache
        port = Tracker(fail_after=0)  # lượt mạng đầu tiên: hết hạn mức ngày
        res = go(port, s)
        self.assertEqual(res["exit_code"], 4)
        self.assertEqual(res["state"]["done"], 1)
        self.assertLessEqual(port.n, 2)  # mạng chỉ bị chạm bởi s0/s1 (lượt hết hạn mức); s2 lấy từ cache
        rows = [json.loads(x) for x in (out / "results" / "a.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([r["id"] for r in rows], ["s2"])
