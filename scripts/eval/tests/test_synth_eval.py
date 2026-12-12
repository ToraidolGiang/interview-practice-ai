import unittest

from evalkit.config import Config
from evalkit.synth.evaluate import evaluate_synthetic


def var(qid, kind, i=None):
    suffix = "" if i is None else f"-{i}"
    return {"id": f"syn-{qid}-{kind}{suffix}", "question_id": qid,
            "source": {"question_id": qid, "point_index": i, "kind": kind}}


def res(verdicts, errors=(), status="OK"):
    return {"status": status, "errors": [{"quote": q} for q in errors],
            "points": [{"index": k + 1, "verdict": v} for k, v in enumerate(verdicts)]}


SWAPS = [{"question_id": "q1", "point_index": 1, "original": "a", "replacement": "Dùng HashMap để giữ thứ tự"}]
REPORT = {"swappable": 1, "total_points": 6, "not_checkable": [{"question_id": "q2", "point_index": 0, "reason": "x"}]}
CFG = Config(bootstrap_n=50, bootstrap_seed=1)
C, M, I, P = "COVERED", "MISSING", "INCORRECT", "PARTIAL"


class SynthEvalTest(unittest.TestCase):
    def run_eval(self, results, variants=None):
        variants = variants or [
            var("q1", "full"), var("q1", "drop", 0), var("q1", "swap", 1),
            var("q2", "full"), var("q2", "drop", 1),
        ]
        return evaluate_synthetic(variants, REPORT, {"A": results}, SWAPS, CFG)["providers"]["A"]

    def test_drop_counts_by_hand(self):
        out = self.run_eval({
            "syn-q1-drop-0": res([M, C, M]),   # TP 1, FP 1
            "syn-q2-drop-1": res([C, C, C]),   # FN 1
        })
        d = out["drop_detection"]
        self.assertEqual((d["tp"], d["fp"], d["fn"]), (1, 1, 1))
        self.assertAlmostEqual(d["precision"]["point"], 0.5)
        self.assertEqual((d["n_variants"], d["n_points"], d["n_clusters"]), (2, 6, 2))
        self.assertTrue(d["small"])

    def test_swap_by_verdict_or_error_quote(self):
        out = self.run_eval({"syn-q1-swap-1": res([C, C, C], errors=["dùng hashmap để giữ"])})
        s = out["swap_detection"]
        self.assertEqual((s["tp"], s["fp"], s["fn"]), (1, 0, 0))
        self.assertEqual((s["hit_by_verdict"], s["hit_by_error_quote"]), (0, 1))
        out = self.run_eval({"syn-q1-swap-1": res([I, C, I])})
        s = out["swap_detection"]
        self.assertEqual((s["tp"], s["fp"], s["fn"]), (0, 2, 1))  # ý 0 và ý 2 INCORRECT là FP, ý 1 không được báo là FN

    def test_error_quote_outside_swapped_segment_is_not_hit(self):
        out = self.run_eval({"syn-q1-swap-1": res([C, C, C], errors=["câu khác hoàn toàn"])})
        self.assertEqual(out["swap_detection"]["fn"], 1)
        self.assertEqual(out["swap_detection"]["tp"], 0)

    def test_false_alarm_on_full(self):
        out = self.run_eval({"syn-q1-full": res([C, M, C]), "syn-q2-full": res([C, P, C])})
        f = out["false_alarm_full"]
        self.assertEqual((f["n_full"], f["flagged"], f["partial_only"]), (2, 1, 1))
        self.assertAlmostEqual(f["rate"]["point"], 0.5)
        out = self.run_eval({"syn-q1-full": res([C, C, C], errors=["x"]), "syn-q2-full": res([C, C, C])})
        self.assertEqual(out["false_alarm_full"]["flagged"], 1)

    def test_skipped_results_counted_and_excluded(self):
        out = self.run_eval({"syn-q1-drop-0": res([M, C, C], status="INVALID"), "syn-q2-drop-1": res([C, M, C])})
        self.assertEqual(out["skipped"], {"missing_result": 3, "not_ok": 1})
        self.assertEqual(out["drop_detection"]["n_variants"], 1)

    def test_empty_gives_none_not_error(self):
        out = self.run_eval({})
        self.assertIsNone(out["drop_detection"]["precision"]["point"])
        self.assertIsNone(out["false_alarm_full"]["rate"]["point"])
        self.assertEqual(out["false_alarm_full"]["n_full"], 0)

    def test_report_info_providers_and_determinism(self):
        variants = [var("q1", "drop", 0)]
        r = evaluate_synthetic(variants, REPORT, {"A": {"syn-q1-drop-0": res([M, C])},
                                                  "B": {"syn-q1-drop-0": res([C, C])}}, SWAPS, CFG)
        self.assertEqual(set(r["providers"]), {"A", "B"})
        self.assertEqual(r["providers"]["A"]["drop_detection"]["tp"], 1)
        self.assertEqual(r["providers"]["B"]["drop_detection"]["fn"], 1)
        self.assertEqual((r["synthetic"]["swappable"], r["synthetic"]["not_checkable_count"]), (1, 1))
        self.assertTrue(any("reference_answer" in t for t in r["limitations"]))
        again = evaluate_synthetic(variants, REPORT, {"A": {"syn-q1-drop-0": res([M, C])},
                                                      "B": {"syn-q1-drop-0": res([C, C])}}, SWAPS, CFG)
        self.assertEqual(r, again)

    def test_points_without_index_use_position(self):
        r = {"status": "OK", "errors": [], "points": [{"verdict": C}, {"verdict": M}]}
        out = self.run_eval({"syn-q1-drop-0": r})
        self.assertEqual(out["drop_detection"]["fn"], 1)
        self.assertEqual(out["drop_detection"]["fp"], 1)


if __name__ == "__main__":
    unittest.main()
