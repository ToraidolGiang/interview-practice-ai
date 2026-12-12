import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cli
from evalkit.providers.http import HttpError
from tests.support_t5 import FAKE_KEY, MODELS, BudgetedFake, router, sample

ENV = {"GEMINI_API_KEY": FAKE_KEY, "GROQ_API_KEY": FAKE_KEY + "-B"}


class Harness:
    def __init__(self, n=4):
        self.tmp = Path(tempfile.mkdtemp())
        rows = [dict(sample("s%d" % i), question_id="q%d" % i) for i in range(n)]
        rows += [dict(sample("o%d" % i, "INTRO", None), question_id="o%d" % i) for i in range(n)]
        self.gold = self.tmp / "gold.jsonl"
        self.gold.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        self.out = self.tmp / "out"
        self.made = []
        self.order = []
        self.fakes = []

    def factory(self, names, keys, budget, cfg, env):
        self.made.append(list(names))
        res = {}
        for n in names:
            f = BudgetedFake(budget, router())
            orig = f.complete

            def complete(call, orig=orig):
                self.order.append(("request", (self.out / ".gitignore").exists()))
                return orig(call)
            f.complete = complete
            self.fakes.append(f)
            res[n] = {"port": f, "models": MODELS}
        return res

    def main(self, argv, env=ENV, sync=lambda out=print: 0, factory=None):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(argv, factory=factory or self.factory, env=env, check_sync=sync,
                            gold_path=self.gold)
        return code, o.getvalue(), e.getvalue()

    def requests(self):
        return sum(len(f.calls) for f in self.fakes)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.base = ["--out-dir", str(self.h.out)]

    def test_run_without_max_calls_exits_2_before_anything(self):
        called = []
        code, out, err = self.h.main(["run"] + self.base, env={}, sync=lambda out=print: called.append(1) or 0)
        self.assertEqual(code, 2)
        self.assertIn("--max-calls", err)
        self.assertEqual((self.h.made, called, self.h.requests()), ([], [], 0))

    def test_missing_key_stops_before_request_and_names_variable(self):
        code, out, err = self.h.main(["run", "--max-calls", "50"] + self.base, env={"GEMINI_API_KEY": FAKE_KEY})
        self.assertEqual(code, 2)
        self.assertIn("GROQ_API_KEY", err)
        self.assertNotIn(FAKE_KEY, out + err)
        self.assertEqual((self.h.made, self.h.requests()), ([], 0))

    def test_drift_exits_3_without_requests_and_stale_flag_overrides(self):
        drift = lambda out=print: 3
        code, _, _ = self.h.main(["run", "--max-calls", "50"] + self.base, sync=drift)
        self.assertEqual((code, self.h.requests()), (3, 0))
        code, _, err = self.h.main(["run", "--max-calls", "500", "--limit", "1", "--providers", "gemini",
                                   "--allow-stale-port"] + self.base, sync=drift)
        self.assertEqual(code, 0)
        self.assertIn("CẢNH BÁO LỚN", err)

    def test_cache_ignored_before_first_request(self):
        code, _, _ = self.h.main(["run", "--max-calls", "500", "--limit", "2", "--providers", "gemini"] + self.base)
        self.assertEqual(code, 0)
        self.assertTrue(self.h.order)
        self.assertTrue(all(ok for _, ok in self.h.order))
        self.assertIn("cache/", (self.h.out / ".gitignore").read_text(encoding="utf-8"))

    def test_budget_exhausted_exits_4_and_writes_state(self):
        code, out, err = self.h.main(["run", "--max-calls", "3", "--providers", "gemini"] + self.base)
        self.assertEqual(code, 4)
        state = json.loads((self.h.out / "state.json").read_text(encoding="utf-8"))
        self.assertFalse(state["complete"])
        self.assertEqual(state["max_calls"], 3)

    def test_check_sync_returns_its_code(self):
        self.assertEqual(self.h.main(["check-sync"], sync=lambda out=print: 3)[0], 3)

    def test_pilot_prints_ceiling_and_no_money(self):
        code, out, err = self.h.main(["pilot", "--providers", "gemini"] + self.base)
        self.assertEqual(code, 0, out + err)
        self.assertIn("GỢI Ý --max-calls", out)
        self.assertNotIn("chi phí ước lượng", out)

    def test_pilot_404_exits_2(self):
        def fac(names, keys, budget, cfg, env):
            return {n: {"port": BudgetedFake(budget, router(), error_code="HTTP_404"), "models": MODELS} for n in names}
        code, out, _ = self.h.main(["pilot", "--providers", "gemini"] + self.base, factory=fac)
        self.assertEqual(code, 2)
        self.assertIn("404", out)

    def test_no_key_leaks_in_output_or_out_dir(self):
        def fac(names, keys, budget, cfg, env):
            return {n: {"port": BudgetedFake(budget, router(), error_code="HTTP_500"), "models": MODELS} for n in names}
        code, out, err = self.h.main(["run", "--max-calls", "50", "--limit", "2"] + self.base, factory=fac)
        blob = out + err + "".join(p.read_text(encoding="utf-8", errors="replace")
                                   for p in self.h.out.rglob("*") if p.is_file())
        self.assertNotIn(FAKE_KEY, blob)

    def test_report_without_results_exits_2_and_synth_writes_only_to_out_dir(self):
        self.assertEqual(self.h.main(["report"] + self.base)[0], 2)
        self.assertEqual(self.h.main(["synth"] + self.base)[0], 0)
        self.assertTrue((self.h.out / "synthetic" / "synthetic.jsonl").is_file())


if __name__ == "__main__":
    unittest.main()


class CliAllErrorTest(unittest.TestCase):
    def test_f1_all_samples_error_flags_state_warns_and_keeps_exit_0(self):
        h = Harness(2)

        def factory(names, keys, budget, cfg, env):
            return {n: {"port": BudgetedFake(budget, router(), error_code="HTTP_401"), "models": MODELS}
                    for n in names}
        code, out, err = h.main(["run", "--max-calls", "200", "--out-dir", str(h.out)], factory=factory)
        self.assertEqual(code, 0)
        st = json.loads((h.out / "state.json").read_text(encoding="utf-8"))
        self.assertTrue(st["has_errors"])
        self.assertTrue(all(v > 0 for v in st["error_counts"].values()))
        self.assertIn("CẢNH BÁO", err)
        self.assertIn("MỌI mẫu", err)
        self.assertIn("HTTP_401", err)
        self.assertNotIn(FAKE_KEY, out + err + (h.out / "state.json").read_text(encoding="utf-8"))

    def test_f1_clean_run_has_no_errors_flag_and_no_warning(self):
        h = Harness(2)
        code, out, err = h.main(["run", "--max-calls", "200", "--out-dir", str(h.out)])
        self.assertEqual(code, 0)
        st = json.loads((h.out / "state.json").read_text(encoding="utf-8"))
        self.assertFalse(st["has_errors"])
        self.assertNotIn("CẢNH BÁO", err)
