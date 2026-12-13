import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evalkit import pilot
from evalkit.budget import CallBudget
from evalkit.config import Config
from tests.support_t5 import FAKE_KEY, MODELS, BudgetedFake, router, sample


def gold(n_tech=8, n_other=4):
    rows = []
    for i in range(n_tech):
        rows.append(dict(sample("t%d" % i), question_id="q%d" % (i % 6)))
    for i in range(n_other):
        rows.append(dict(sample("o%d" % i, "INTRO", None), question_id="o%d" % i))
    return rows


class SelectTest(unittest.TestCase):
    def test_four_technical_distinct_questions_plus_one_other_deterministic(self):
        g = gold()
        a = pilot.select_pilot_samples(g, 5, 7)
        self.assertEqual([s["id"] for s in a], [s["id"] for s in pilot.select_pilot_samples(g, 5, 7)])
        tech = [s for s in a if s["question_type"] == "TECHNICAL"]
        self.assertEqual(len(tech), 4)
        self.assertEqual(len({s["question_id"] for s in tech}), 4)
        self.assertEqual(len(a), 5)

    def test_not_enough_distinct_questions_raises(self):
        with self.assertRaises(ValueError):
            pilot.select_pilot_samples(gold(n_tech=3), 5, 1)


class ExtrapolateTest(unittest.TestCase):
    def test_check_scaled_by_technical_ratio(self):
        stats = {"grade": {"http": 10, "in": 1000, "out": 500}, "check": {"http": 4, "in": 400, "out": 40}}
        e = pilot.extrapolate(stats, 5, 4, 144, 36)
        self.assertAlmostEqual(e["http"], 10 / 5 * 144 + 4 / 4 * 36)
        self.assertAlmostEqual(e["in"], 1000 / 5 * 144 + 400 / 4 * 36)


class RunPilotTest(unittest.TestCase):
    def _run(self, cfg=None, **fake_kw):
        d = tempfile.mkdtemp()
        budget = CallBudget(fake_kw.pop("max_calls", 100))
        fake = BudgetedFake(budget, fake_kw.pop("responses", router()), **fake_kw)
        samples = pilot.select_pilot_samples(gold(), 5, 3)
        lines = []
        code = pilot.run_pilot(samples, {"fake": {"port": fake, "models": MODELS}}, d, budget,
                               cfg or Config(), 144, 36, [FAKE_KEY], lines.append)
        return code, "\n".join(lines), d

    def test_prints_tokens_extrapolation_and_ceiling_without_money(self):
        code, out, _ = self._run()
        self.assertEqual(code, 0)
        self.assertIn("token vào", out)
        self.assertIn("GỢI Ý --max-calls", out)
        self.assertIn("chưa xác minh bảng giá", out)
        self.assertNotIn("chi phí ước lượng", out)
        # mẫu INTRO nhận thân trả lời 2 ý nên INVALID và chấm lại: 6 lượt chấm + 4 lượt kiểm lỗi
        # -> 6/5*144 + 4/4*36 = 208.8; trần = ceil(208.8*1.3)+10+ceil(208.8*0.1) = 272+10+21 = 303
        self.assertIn("~209 lượt HTTP", out)
        self.assertIn(": 303.", out)
        self.assertIn("thời gian ước tính tối thiểu cho 144 mẫu", out)
        self.assertIn("retry quan sát: 0 lượt", out)

    def test_cost_printed_only_with_prices(self):
        code, out, _ = self._run(Config(prices={"fake": {"input_per_1m": 1.0, "output_per_1m": 2.0}}))
        self.assertIn("chi phí ước lượng", out)
        self.assertIn("chưa xác minh bảng giá", out)

    def test_404_stops_and_reports_without_changing_model(self):
        code, out, _ = self._run(error_code="HTTP_404")
        self.assertEqual(code, 2)
        self.assertIn("404", out)
        self.assertIn("m-grade", out)
        self.assertNotIn("GỢI Ý", out)

    def test_budget_exhausted_returns_4_without_extrapolation(self):
        code, out, d = self._run(max_calls=2)
        self.assertEqual(code, 4)
        self.assertNotIn("GỢI Ý", out)
        self.assertTrue((Path(d) / "state.json").exists())


if __name__ == "__main__":
    unittest.main()
