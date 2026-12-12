import json
import tempfile
import unittest
from pathlib import Path

from evalkit.budget import CallBudget
from evalkit.providers.fake import FakeProvider
from evalkit.runner import run

from tests.support_t5 import FAKE_KEY, MODELS, BudgetedFake, router, sample

SAMPLES = [sample("s%d" % i) for i in range(3)]


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "o"
        self.addCleanup(self.tmp.cleanup)

    def go(self, port, budget, samples=SAMPLES, **kw):
        return run(samples, {"fake": {"port": port, "models": MODELS}}, self.out, budget,
                   concurrency=1, secrets=[FAKE_KEY], **kw)

    def test_budget_exhausted_writes_incomplete_state_exit_4_then_resume_no_recall(self):
        b1 = CallBudget(3)  # mỗi mẫu cần 2 lượt (grade + check)
        p1 = BudgetedFake(b1, router(), infra_calls=1)
        r1 = self.go(p1, b1)
        self.assertEqual(r1["exit_code"], 4)
        st = json.loads((self.out / "state.json").read_text(encoding="utf-8"))
        self.assertFalse(st["complete"])
        self.assertEqual((st["done"], st["remaining"], st["http_calls"]), (1, 2, 3))
        ncached = len(p1.calls)
        b2 = CallBudget(100)
        p2 = BudgetedFake(b2, router(), infra_calls=1)
        r2 = self.go(p2, b2)
        self.assertEqual(r2["exit_code"], 0)
        self.assertEqual(len(p2.calls), 6 - ncached)  # chỉ gọi phần thiếu
        self.assertEqual(r2["state"]["done"], 3)
        rows = (self.out / "results" / "fake.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 3)

    def test_f5_oserror_in_cache_put_writes_state_and_stops(self):
        from unittest import mock
        from evalkit.cache import Cache
        b = CallBudget(100)
        p = FakeProvider(router())
        with mock.patch.object(Cache, "put", side_effect=OSError("disk full " + FAKE_KEY)):
            r = self.go(p, b)
        self.assertEqual(r["exit_code"], 4)
        st = json.loads((self.out / "state.json").read_text(encoding="utf-8"))
        self.assertFalse(st["complete"])
        self.assertIn("internal_error:fake", st["reason"])
        self.assertTrue(st["has_errors"])
        self.assertEqual(st["counts"]["fake"]["ERROR"], {"ERROR_INTERNAL": 1})
        self.assertEqual({"s0" in c.user for c in p.calls}, {True})  # chỉ mẫu đầu (score() thử lại 1 lần); không đụng mẫu còn lại
        text = (self.out / "results" / "fake.jsonl").read_text(encoding="utf-8")
        self.assertEqual(len(text.splitlines()), 1)
        self.assertIn("OSError", text)
        self.assertNotIn(FAKE_KEY, text + json.dumps(st))
        self.assertNotIn("disk full", text)

    def test_f5_recursion_error_marks_error_internal_and_continues(self):
        class Boom(FakeProvider):
            def complete(self, call):
                if "s0" in call.user:
                    raise RecursionError("deep " + FAKE_KEY)
                return super().complete(call)
        r = self.go(Boom(router()), CallBudget(100))
        st = r["state"]
        self.assertEqual(r["exit_code"], 0)
        self.assertEqual((st["done"], st["remaining"]), (3, 0))
        self.assertEqual(st["counts"]["fake"]["ERROR"], {"ERROR_INTERNAL": 1})
        self.assertEqual(st["counts"]["fake"]["OK"], 2)
        self.assertTrue(st["has_errors"])
        text = (self.out / "results" / "fake.jsonl").read_text(encoding="utf-8")
        self.assertIn("RecursionError", text)
        self.assertNotIn(FAKE_KEY, text)

    def test_budget_counts_infra_retries(self):
        b = CallBudget(100)
        self.go(BudgetedFake(b, router(), infra_calls=3), b, SAMPLES[:1])
        self.assertEqual(b.used, 6)  # grade + check, mỗi lượt 3 request HTTP

    def test_refresh_calls_again_without_refresh_does_not(self):
        p = FakeProvider(router())
        self.go(p, CallBudget(100), SAMPLES[:1])
        n = len(p.calls)
        self.go(p, CallBudget(100), SAMPLES[:1])
        self.assertEqual(len(p.calls), n)
        self.go(p, CallBudget(100), SAMPLES[:1], refresh=True)
        self.assertEqual(len(p.calls), 2 * n)

    def test_errors_counted_not_cached_and_retried_on_next_run(self):
        b = CallBudget(100)
        r = self.go(BudgetedFake(b, router(), infra_calls=2, error_code="HTTP_503"), b, SAMPLES[:2])
        c = r["state"]["counts"]["fake"]
        self.assertEqual(c["ERROR"], {"ERROR_HTTP_503": 2})
        self.assertFalse((self.out / "cache" / "fake.jsonl").exists())
        p = FakeProvider(router())
        r2 = self.go(p, CallBudget(100), SAMPLES[:2])
        self.assertEqual(r2["state"]["counts"]["fake"]["OK"], 2)

    def test_invalid_counted(self):
        r = self.go(FakeProvider(router(grade="x")), CallBudget(100), SAMPLES[:2])
        self.assertEqual(r["state"]["counts"]["fake"]["INVALID"], 2)

    def test_repeat_writes_k_results_with_repeat_index(self):
        self.go(FakeProvider(router()), CallBudget(100), SAMPLES[:1], repeat=2)
        rows = [json.loads(l) for l in (self.out / "results" / "fake.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([x["repeat"] for x in rows], [0, 1])

    def test_no_secret_or_authorization_in_any_output_file(self):
        p = FakeProvider(router(grade=router()(type("C", (), {"kind": "grade", "attempt": 1})()).replace(
            "Độ sâu", FAKE_KEY + " Độ sâu")))
        self.go(p, CallBudget(100), SAMPLES[:1])
        files = [f for f in self.out.rglob("*") if f.is_file()]
        self.assertTrue(files)
        for f in files:
            text = f.read_text(encoding="utf-8")
            self.assertNotIn(FAKE_KEY, text, f.name)
            self.assertNotIn("Authorization", text, f.name)

    def test_gitignore_written_before_cache(self):
        self.go(FakeProvider(router()), CallBudget(100), SAMPLES[:1])
        gi = (self.out / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("cache/", gi)
        self.assertIn("state.json", gi)

    def test_resume_after_corrupt_cache_line(self):
        p = FakeProvider(router())
        self.go(p, CallBudget(100), SAMPLES[:2])
        cp = self.out / "cache" / "fake.jsonl"
        with open(cp, "ab") as f:
            f.write(b'{"key": "tr')
        n = len(p.calls)
        r = self.go(p, CallBudget(100), SAMPLES[:2])
        self.assertEqual(len(p.calls), n)
        self.assertEqual(r["state"]["counts"]["fake"]["skipped_cache_lines"], 1)


if __name__ == "__main__":
    unittest.main()
