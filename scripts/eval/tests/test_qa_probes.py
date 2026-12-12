"""QA probe (vòng tester): thử phá các điểm rủi ro đã biết, không mạng/khóa."""
import json
import tempfile
import unittest
from pathlib import Path

from evalkit.cache import Cache
from evalkit.output import report, review_list
from evalkit.stats import agreement
from evalkit.pipeline import SampleGrader
from evalkit.providers.fake import FakeProvider
from evalkit.synth import evaluate as synth_eval
from tests.support_t5 import MODELS, grade_body, router, sample


def _grade_with_missing_first(tmp, name):
    body = json.loads(grade_body())
    body["points"][0]["verdict"] = "MISSING"
    p = FakeProvider(router(grade=json.dumps(body, ensure_ascii=False)))
    return SampleGrader(name, p, MODELS, Cache(Path(tmp), name)).grade(sample())


class IndexConventionCrossTest(unittest.TestCase):
    """AC-30..32/28: points[].index (từ 1) từ pipeline thật đi đúng vào review_list và synth.evaluate (từ 0)."""

    def test_pipeline_index_one_based_flows_into_review_list_and_synth_eval(self):
        with tempfile.TemporaryDirectory() as tmp:
            miss = _grade_with_missing_first(tmp, "a")
            cov = SampleGrader("b", FakeProvider(router()), MODELS, Cache(Path(tmp), "b")).grade(sample())
        self.assertEqual([p["index"] for p in miss["points"]], [1, 2])
        # review_list: ý số 1 bất đồng, ý số 2 đồng thuận
        s = sample()
        s["question_id"] = "q1"
        norm = lambda r: dict(r, criteria=agreement.normalize_criteria(r["criteria"]))  # như report._results_for_review
        out = review_list.build([s], {s["id"]: {"gemini": norm(miss), "groq": norm(cov)}})
        rows = {r["index"]: r for r in out["by_point"]}
        self.assertEqual(rows[1]["n_disagree"], 1)
        self.assertEqual(rows[2]["n_disagree"], 0)
        # synth.evaluate: chỉ số từ 0 -> ý đầu là key 0
        self.assertEqual(synth_eval._verdicts(miss), {0: "MISSING", 1: "COVERED"})


class LimitsNegationTest(unittest.TestCase):
    def test_negation_must_be_in_same_sentence_even_inside_limits(self):
        B, E = report.LIMITS_BEGIN, report.LIMITS_END
        # khẳng định trong khối Giới hạn vẫn bị chặn; phủ định ở dòng khác không "che" dòng khẳng định
        text = "\n".join([B, "Không dùng làm kết luận.", "Bộ chấm đạt chuẩn.", E])
        self.assertTrue(report.find_forbidden(text))


if __name__ == "__main__":
    unittest.main()


class F10MissingCriterionTest(unittest.TestCase):
    def test_f10_pair_missing_criterion_does_not_crash_content_row(self):
        from evalkit.stats import agreement
        full = {"scores": {c: 3 for c in agreement.gold_bridge.metrics.WEIGHTS["TECHNICAL"]}, "off_topic": False}
        part = {"scores": {"CORRECTNESS": 3}, "off_topic": False}
        pairs = [{"id": "a", "qid": "q1", "qtype": "TECHNICAL", "pred": full, "ref": full},
                 {"id": "b", "qid": "q2", "qtype": "TECHNICAL", "pred": part, "ref": full}]
        from evalkit.config import Config
        rows = agreement.compare_pairs("t", pairs, 0, Config())
        self.assertTrue(any(r.get("scale") == "0-100" or "0-100" in str(r) for r in rows))
