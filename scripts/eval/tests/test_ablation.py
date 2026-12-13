"""Ablation 4 cấu hình (AC-17): chỉ dùng provider giả và thư mục tạm, không mạng, không khóa."""
import json
import tempfile
import unittest
from pathlib import Path

from evalkit import ablation
from evalkit.budget import CallBudget
from evalkit.cache import Cache
from evalkit.pipeline import SampleGrader
from evalkit.providers.fake import FakeProvider
from evalkit.runner import run

from tests.support_t5 import CHECK_EMPTY, MODELS, grade_body, sample

BAD_QUOTE = "câu này thí sinh không hề nói"


def body_with_unsupported_point():
    """Tiêu chí quote hợp lệ; ý 2 được khen COVERED nhưng quote không có trong transcript. LLM tự chấm CORRECTNESS=4."""
    d = json.loads(grade_body())
    d["points"][1]["quote"] = BAD_QUOTE
    return json.dumps(d, ensure_ascii=False)


def check_with_error(_unused=None):
    return json.dumps({"errors": [{"index": 1, "quote": "Độ sâu tối đa của cây quyết định",
                                   "explanation": "giả"}]}, ensure_ascii=False)


def router(check=CHECK_EMPTY):
    body = body_with_unsupported_point()
    return lambda call: check if call.kind == "check" else body


class SubsetTest(unittest.TestCase):
    def gold(self):
        return [{"id": "%s%d" % (t[0], i), "question_type": t} for t in ("TECHNICAL", "BEHAVIORAL", "INTRO")
                for i in range(10)]

    def test_deterministic_sized_and_stratified(self):
        a = ablation.select_subset(self.gold(), 6, 7)
        self.assertEqual(a, ablation.select_subset(self.gold(), 6, 7))
        self.assertEqual(len(a), 6)
        self.assertEqual({t: sum(1 for s in a if s["question_type"] == t) for t in ("TECHNICAL", "BEHAVIORAL", "INTRO")},
                         {"TECHNICAL": 2, "BEHAVIORAL": 2, "INTRO": 2})

    def test_keeps_original_order_and_caps_at_size(self):
        g = self.gold()
        sub = ablation.select_subset(g, 9, 1)
        self.assertEqual([s["id"] for s in sub], [s["id"] for s in g if s in sub])
        self.assertEqual(ablation.select_subset(g, 99, 1), g)

    def test_estimate_counts_check_only_for_technical_with_points(self):
        s = [sample("a"), sample("b", qtype="INTRO", ref=None), sample("c", ref=None)]
        self.assertEqual(ablation.estimate_calls(s, 2), (2 + 1 + 1) * 2)

    def test_results_dir_rejects_unknown_mode(self):
        with self.assertRaises(ValueError):
            ablation.results_dir("x", "khac")


class ModesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def grade(self, mode, provider, **kw):
        return SampleGrader("fake", provider, MODELS, Cache(self.out, "fake"), ablation_mode=mode, **kw).grade(sample())

    def test_direct_keeps_llm_correctness_and_makes_no_check_call(self):
        p = FakeProvider(router())
        r = self.grade(ablation.DIRECT, p)
        self.assertEqual((r["status"], r["correctness"], r["points"]), ("OK", 4, []))
        self.assertEqual([c.kind for c in p.calls], ["grade"])

    def test_points_recomputes_correctness_without_quote_downgrade(self):
        p = FakeProvider(router())
        r = self.grade(ablation.POINTS, p)
        self.assertEqual([x["verdict"] for x in r["points"]], ["COVERED", "COVERED"])
        self.assertEqual(r["correctness"], 5)
        self.assertEqual([c.kind for c in p.calls], ["grade"])

    def test_quote_downgrades_unsupported_point_without_check_call(self):
        p = FakeProvider(router())
        r = self.grade(ablation.QUOTE, p)
        self.assertEqual([x["verdict"] for x in r["points"]], ["COVERED", "PARTIAL"])
        self.assertLess(r["correctness"], 5)
        self.assertEqual([c.kind for c in p.calls], ["grade"])

    def test_check_adds_error_penalty_and_check_call(self):
        quote_only = self.grade(ablation.QUOTE, FakeProvider(router()))
        p = FakeProvider(router(check=check_with_error(None)))
        full = self.grade(ablation.CHECK, p)
        self.assertEqual([c.kind for c in p.calls], ["check"])  # lượt chấm đọc từ cache của cấu hình quote
        self.assertEqual(len(full["errors"]), 1)
        self.assertLess(full["correctness"], quote_only["correctness"])

    def test_all_modes_share_grade_cache_so_extra_modes_cost_no_calls(self):
        self.grade(ablation.CHECK, FakeProvider(router()))
        for mode in (ablation.QUOTE, ablation.POINTS, ablation.DIRECT):
            p = FakeProvider(router())
            self.assertEqual(self.grade(mode, p)["status"], "OK")
            self.assertEqual(p.calls, [], mode)

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):
            SampleGrader("fake", FakeProvider(), MODELS, Cache(self.out, "fake"), ablation_mode="khac")


class RunnerAblationTest(unittest.TestCase):
    def test_results_go_to_ablation_dir_and_default_dir_untouched(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            providers = {"fake": {"port": FakeProvider(router()), "models": MODELS}}
            res = run([sample("a"), sample("b")], providers, out, CallBudget(100), ablation=ablation.DIRECT)
            self.assertEqual(res["exit_code"], 0)
            rows = [json.loads(x) for x in (out / "ablation" / "direct" / "results" / "fake.jsonl").read_text("utf-8").splitlines()]
            self.assertEqual([r["ablation"] for r in rows], ["direct", "direct"])
            self.assertTrue((out / "ablation" / "direct" / "state.json").exists())
            self.assertFalse((out / "results").exists())
            self.assertTrue((out / "cache" / "fake.jsonl").exists())

    def test_default_mode_keeps_old_layout_without_ablation_key(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            providers = {"fake": {"port": FakeProvider(router()), "models": MODELS}}
            run([sample("a")], providers, out, CallBudget(100))
            row = json.loads((out / "results" / "fake.jsonl").read_text("utf-8").splitlines()[0])
            self.assertNotIn("ablation", row)


class CliAblationTest(unittest.TestCase):
    def setUp(self):
        from tests.test_cli import Harness
        self.h = Harness(n=4)
        self.base = ["--out-dir", str(self.h.out), "--providers", "groq"]

    def test_all_runs_four_configs_with_one_set_of_requests(self):
        code, out, _ = self.h.main(["run", "--max-calls", "100", "--subset", "4", "--ablation", "all"] + self.base)
        self.assertEqual(code, 0)
        sizes = {m: len((self.h.out / "ablation" / m / "results" / "groq.jsonl").read_text("utf-8").splitlines())
                 for m in ("direct", "points", "quote")}
        self.assertEqual(sizes, {"direct": 4, "points": 4, "quote": 4})
        self.assertEqual(len((self.h.out / "results" / "groq.jsonl").read_text("utf-8").splitlines()), 4)
        from tests.test_cli import Harness
        plain = Harness(n=4)
        plain.main(["run", "--max-calls", "100", "--subset", "4", "--out-dir", str(plain.out), "--providers", "groq"])
        self.assertEqual(self.h.requests(), plain.requests())  # 4 cấu hình tốn đúng bằng một lần chạy thường
        self.assertIn("cận trên", out)

    def test_subset_with_limit_is_rejected(self):
        code, _, err = self.h.main(["run", "--max-calls", "5", "--subset", "2", "--limit", "2"] + self.base)
        self.assertEqual(code, 2)
        self.assertEqual(self.h.requests(), 0)

    def test_unknown_ablation_value_is_rejected_by_parser(self):
        with self.assertRaises(SystemExit):
            self.h.main(["run", "--max-calls", "5", "--ablation", "khac"] + self.base)


if __name__ == "__main__":
    unittest.main()
