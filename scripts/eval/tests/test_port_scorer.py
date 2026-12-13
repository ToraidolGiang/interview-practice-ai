"""Luồng chấm thuần. Mỗi test ghi `Java test: file:dòng` (LlmScorerTest.java)."""
import json
import unittest

from evalkit.port import scorer
from evalkit.port.scorer import KnowledgeError
from evalkit.port.validator import InvalidResult, PointScore

T = "q là đoạn có thật. Độ sâu tối đa của cây. Số mẫu tối thiểu để chia nút."
REF = ["Độ sâu tối đa", "Số mẫu tối thiểu", "Cắt tỉa"]


def criteria_json(scores_quotes):
    codes = ["RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS"]
    return [{"code": c, "reasoning": "r", "quote": q, "score": s} for c, (s, q) in zip(codes, scores_quotes)]


def doc(crit, points=None):
    d = {"offTopic": False, "injectionSuspected": False, "feedbackText": "ok", "criteria": crit}
    if points is not None:
        d["points"] = points
    return json.dumps(d)


def three(q1, q2, q3):  # Java test: LlmScorerTest.java:96-102 (4/3/3)
    return doc(criteria_json([(4, q1), (3, q2), (3, q3)]))


def pt(i, verdict, quote):
    return {"index": i, "verdict": verdict, "quote": quote, "note": "n"}


class Fetcher:
    def __init__(self, *bodies):
        self.bodies, self.calls = list(bodies), []

    def __call__(self, attempt):
        self.calls.append(attempt)
        return self.bodies[min(len(self.calls), len(self.bodies)) - 1]


class QuoteFlowTest(unittest.TestCase):
    def test_mot_tren_ba_quote_sai_khong_retry_va_ha_ve_hai(self):  # Java test: LlmScorerTest.java:105
        f = Fetcher(three("q", "q", "bịa đặt"))
        r = scorer.score(f, "BEHAVIORAL", [], T)
        self.assertEqual(f.calls, [1])
        self.assertEqual((r.criteria[2].score, r.criteria[2].quote_invalid), (2, True))
        self.assertEqual((r.criteria[0].score, r.criteria[0].quote_invalid), (4, False))

    def test_qua_nua_sai_retry_dung_mot_lan_roi_thanh_cong(self):  # Java test: LlmScorerTest.java:119
        f = Fetcher(three("q", "bịa 1", "bịa 2"), three("q", "q", "q"))
        r = scorer.score(f, "BEHAVIORAL", [], T)
        self.assertEqual(f.calls, [1, 2])
        self.assertFalse(any(c.quote_invalid for c in r.criteria))

    def test_qua_nua_sai_hai_lan_thi_invalid_va_khong_goi_lan_ba(self):  # Java test: LlmScorerTest.java:130
        f = Fetcher(three("q", "bịa 1", "bịa 2"))
        with self.assertRaises(InvalidResult):
            scorer.score(f, "BEHAVIORAL", [], T)
        self.assertEqual(f.calls, [1, 2])

    def test_dung_mot_nua_bon_tieu_chi_khong_retry(self):  # Java test: LlmScorerTest.java:139
        crit = criteria_json([(4, "q"), (4, "q"), (4, "bịa"), (4, "bịa")])
        f = Fetcher(doc(crit))
        r = scorer.score(f, "TECHNICAL", [], T)
        self.assertEqual(f.calls, [1])
        self.assertEqual([c.quote_invalid for c in r.criteria], [False, False, True, True])

    def test_f6_budget_exhausted_not_retried_in_score(self):
        from evalkit.budget import BudgetExhausted
        from evalkit.pacing import DailyQuotaExceeded
        for exc in (BudgetExhausted(3), DailyQuotaExceeded("fake")):
            calls = []

            def fetch(attempt, exc=exc):
                calls.append(attempt)
                if attempt == 1:
                    raise exc
                return three("q", "q", "q")  # như thể attempt 2 có cache hit
            with self.assertRaises(type(exc)):
                scorer.score(fetch, "TECHNICAL", [], T)
            self.assertEqual(calls, [1])

    def test_loi_lan_dau_lan_hai_ok(self):  # Java: OneRetry.java:14-20
        f = Fetcher("rác", three("q", "q", "q"))
        scorer.score(f, "BEHAVIORAL", [], T)
        self.assertEqual(f.calls, [1, 2])


class PointsFlowTest(unittest.TestCase):
    def tech(self, points):
        return doc(criteria_json([(5, "q"), (5, "q"), (5, "q"), (5, "q")]), points)

    def test_y_duoc_khen_ma_trich_dan_bia_bi_ha_mot_bac(self):  # Java test: LlmScorerTest.java:199
        body = self.tech([pt(1, "COVERED", "độ sâu tối đa"), pt(2, "COVERED", "câu bịa hoàn toàn khác"),
                          pt(3, "PARTIAL", "cũng bịa nốt")])
        r = scorer.score(Fetcher(body), "TECHNICAL", REF, T)
        self.assertEqual([p.verdict for p in r.points], ["COVERED", "PARTIAL", "MISSING"])
        self.assertEqual([p.quote_invalid for p in r.points], [False, True, True])

    def test_correctness_tinh_tu_cac_y(self):  # Java test: LlmScorerTest.java:190
        body = self.tech([pt(1, "COVERED", "độ sâu tối đa"), pt(2, "COVERED", "số mẫu tối thiểu"),
                          pt(3, "MISSING", None)])
        r = scorer.score(Fetcher(body), "TECHNICAL", REF, T)
        c = r.criteria[3]
        self.assertEqual((c.score, c.quote, c.quote_invalid), (4, "độ sâu tối đa", False))
        self.assertEqual([p.point_text for p in r.points], REF)

    def test_thieu_y_trong_points_thi_thu_lai_roi_invalid(self):  # Java test: LlmScorerTest.java:213
        f = Fetcher(self.tech([pt(1, "COVERED", "độ sâu tối đa")]))
        with self.assertRaises(InvalidResult):
            scorer.score(f, "TECHNICAL", REF, T)
        self.assertEqual(f.calls, [1, 2])

    def test_keep_supported_chi_giu_loi_co_trich_dan_that_va_danh_so_lai(self):  # Java test: LlmScorerTest.java:228
        kept = scorer.keep_supported([KnowledgeError(1, "câu bịa", "e1"), KnowledgeError(2, "độ sâu tối đa", "e2"),
                                      KnowledgeError(3, "", "e3")], T)
        self.assertEqual([(e.index, e.explanation) for e in kept], [(1, "e2")])

    def test_penalize_tru_diem_theo_so_loi_va_giu_nguyen_khi_khong_loi(self):  # Java test: LlmScorerTest.java:239
        body = self.tech([pt(1, "COVERED", "độ sâu tối đa"), pt(2, "COVERED", "số mẫu tối thiểu"),
                          pt(3, "COVERED", "độ sâu tối đa")])
        base = scorer.score(Fetcher(body), "TECHNICAL", REF, T)
        self.assertIs(scorer.penalize(base, []), base)
        errs = [KnowledgeError(1, "a", "x"), KnowledgeError(2, "b", "y")]
        # 3 ý đủ trừ 2*0,5 -> 2/3 -> 1 + HALF_UP(2,67) = 4
        self.assertEqual(scorer.penalize(base, errs).criteria[3].score, 4)
        self.assertEqual(base.criteria[3].score, 5)  # bản gốc không bị đổi

    def test_penalize_khong_co_y_thi_giu_nguyen(self):  # Java: LlmScorer.java:86-88
        r = scorer.score(Fetcher(three("q", "q", "q")), "BEHAVIORAL", [], T)
        self.assertIs(scorer.penalize(r, [KnowledgeError(1, "a", "b")]), r)

    def test_check_points_va_apply_correctness_truc_tiep(self):  # Java: LlmScorer.java:91-122
        pts = [PointScore(1, "a", "PARTIAL", "bịa"), PointScore(2, "b", "INCORRECT", None)]
        out = scorer.check_points(pts, T)
        self.assertEqual([p.verdict for p in out], ["MISSING", "INCORRECT"])
        self.assertEqual(scorer.apply_correctness([], [], 0), [])


if __name__ == "__main__":
    unittest.main()
