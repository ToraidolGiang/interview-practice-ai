import tempfile
import unittest
from pathlib import Path

from evalkit.output import csvio, review_list

REF = "- ý không\n- ý một"


def sample(i, qtype="TECHNICAL", qid=None, ref=REF):
    return {"id": i, "question_id": qid or "q-" + i, "question_type": qtype, "question": "Câu " + i,
            "reference_answer": ref if qtype == "TECHNICAL" else None, "transcript": "lời " + i}


def res(r, d, verdicts=("COVERED", "COVERED"), status="OK"):
    return {"status": status, "criteria": {"RELEVANCE": r, "DEPTH": d},
            "points": [{"index": i, "verdict": v} for i, v in enumerate(verdicts, start=1)], "errors": []}


class ReviewListTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def test_top_n_sorted_desc_and_ties_technical_then_id(self):
        samples = [sample("b", "BEHAVIORAL"), sample("a", "BEHAVIORAL"), sample("c"), sample("z"), sample("big"), sample("none")]
        results = {
            "big": {"gemini": res(5, 5), "groq": res(1, 1)},     # 8
            "b": {"gemini": res(3, 3), "groq": res(2, 2)},       # 2
            "a": {"gemini": res(3, 3), "groq": res(2, 2)},       # 2
            "c": {"gemini": res(3, 3), "groq": res(2, 2)},       # 2
            "z": {"gemini": res(3, 3), "groq": res(2, 2)},       # 2
            "none": {"gemini": res(3, 3), "groq": res(3, 3)},    # 0
        }
        top = review_list.build(samples, results, top_n=4)["top"]
        self.assertEqual([t["sample"]["id"] for t in top], ["big", "c", "z", "a"])
        self.assertEqual([t["rank"] for t in top], [1, 2, 3, 4])
        self.assertEqual(len(review_list.build(samples, results)["top"]), 6)  # mặc định 30 > 6

    def test_invalid_and_error_excluded_but_listed(self):
        samples = [sample("ok"), sample("bad"), sample("err")]
        results = {"ok": {"gemini": res(1, 1), "groq": res(5, 5)},
                   "bad": {"gemini": res(1, 1, status="INVALID"), "groq": res(5, 5)},
                   "err": {"gemini": res(1, 1), "groq": res(5, 5, status="ERROR_429")}}
        data = review_list.build(samples, results)
        self.assertEqual([t["sample"]["id"] for t in data["top"]], ["ok"])
        self.assertEqual({e["id"]: e["status"] for e in data["excluded"]},
                         {"bad": {"gemini": "INVALID", "groq": "OK"}, "err": {"gemini": "OK", "groq": "ERROR_429"}})

    def test_ac31_label_no_reference_answer_for_non_technical(self):
        samples = [sample("t"), sample("n", "BEHAVIORAL")]
        results = {i: {"gemini": res(1, 1), "groq": res(2, 2)} for i in ("t", "n")}
        review_list.write(self.out, samples, results)
        rows = csvio.read_csv(self.out / "review_list.csv")
        h = rows[0]
        by_id = {r[h.index("id")]: r for r in rows[1:]}
        self.assertEqual(by_id["n"][h.index("ghi chú reference")], review_list.NO_REFERENCE_LABEL)
        self.assertEqual(by_id["t"][h.index("ghi chú reference")], "")
        self.assertEqual(by_id["t"][h.index("reference_answer")], csvio.SAFE_PREFIX + REF)  # REF bắt đầu bằng "-"
        qrows = csvio.read_csv(self.out / "review_by_question.csv")
        self.assertIn(review_list.NO_REFERENCE_LABEL, [r[-1] for r in qrows[1:]])

    def test_ac32_per_point_disagreement_rate_with_reference_text(self):
        samples = [sample("s1", qid="Q"), sample("s2", qid="Q"), sample("s3", qid="Q")]
        results = {
            "s1": {"gemini": res(1, 1, ("COVERED", "MISSING")), "groq": res(1, 1, ("COVERED", "COVERED"))},
            "s2": {"gemini": res(1, 1, ("COVERED", "PARTIAL")), "groq": res(1, 1, ("COVERED", "COVERED"))},
            "s3": {"gemini": res(1, 1, ("COVERED", "COVERED")), "groq": res(1, 1, ("COVERED", "COVERED"))},
        }
        pts = {p["index"]: p for p in review_list.build(samples, results)["by_point"]}
        self.assertEqual((pts[2]["n"], pts[2]["n_disagree"]), (3, 2))
        self.assertAlmostEqual(pts[2]["rate"], 2 / 3)
        self.assertEqual(pts[1]["rate"], 0)
        self.assertEqual(pts[2]["text"], "ý một")
        review_list.write(self.out, samples, results)
        rows = csvio.read_csv(self.out / "review_by_point.csv")
        self.assertEqual(rows[1][1], "2")  # ý bất đồng nhiều nhất đứng đầu
        self.assertEqual(rows[1][5], "0.667")

    def test_point_index_is_one_based_and_out_of_range_ignored(self):
        samples = [sample("s", qid="Q")]
        extra = [{"index": 0, "verdict": "MISSING"}, {"index": 3, "verdict": "MISSING"}]
        a, b = res(1, 1, ("COVERED", "COVERED")), res(1, 1, ("MISSING", "COVERED"))
        a["points"] += extra
        b["points"] += extra
        results = {"s": {"gemini": a, "groq": b}}
        pts = {p["index"]: p for p in review_list.build(samples, results)["by_point"]}
        self.assertEqual(sorted(pts), [1, 2])  # 0 và 3 (ngoài 1..2) bị bỏ qua
        self.assertEqual(pts[1]["text"], "ý không")  # index=1 là ý đầu tiên, không lệch một
        self.assertEqual(pts[1]["n_disagree"], 1)
        self.assertEqual(pts[2]["text"], "ý một")
        review_list.write(self.out, samples, results)
        rows = csvio.read_csv(self.out / "review_list.csv")
        self.assertNotIn("ý0", rows[1][rows[0].index("verdict từng ý")])
        self.assertNotIn("ý3", rows[1][rows[0].index("verdict từng ý")])

    def test_columns_blank_for_reviewer_and_no_machine_label(self):
        samples = [sample("x")]
        results = {"x": {"gemini": res(1, 2), "groq": res(4, 5)}}
        review_list.write(self.out, samples, results)
        rows = csvio.read_csv(self.out / "review_list.csv")
        self.assertEqual(rows[0], review_list.REVIEW_HEADER)
        row = rows[1]
        self.assertEqual(row[-1], "")
        self.assertEqual(row[-2], "")
        self.assertEqual(row[rows[0].index("độ lệch")], "6")
        self.assertFalse(any("đúng" in c.lower() for c in row))

    def test_csv_bom_utf8_injection_and_redaction(self):
        p = csvio.write_csv(self.out / "t.csv", ["a", "b"], [["=SUM(A1)", "tiếng Việt"], ["+1", "-x"], ["@y", "khóa SECRET123"], [-3, None]],
                            secrets=["SECRET123"])
        self.assertEqual(p.read_bytes()[:3], b"\xef\xbb\xbf")
        rows = csvio.read_csv(p)
        self.assertEqual(rows[1], ["'=SUM(A1)", "tiếng Việt"])
        self.assertEqual(rows[2], ["'+1", "'-x"])
        self.assertEqual(rows[3], ["'@y", "khóa ***"])
        self.assertEqual(rows[4], ["-3", ""])


if __name__ == "__main__":
    unittest.main()


class CriteriaShapeTest(unittest.TestCase):
    def test_e2_build_accepts_criteria_as_list(self):
        def as_list(r, d):
            return {"status": "OK", "criteria": [("RELEVANCE", r), {"code": "DEPTH", "score": d}],
                    "points": [], "errors": []}
        samples = [sample("a")]
        results = {"a": {"gemini": as_list(5, 5), "groq": res(1, 1, ())}}
        top = review_list.build(samples, results)["top"]
        self.assertEqual(len(top), 1)
        self.assertEqual(review_list.deviation(results["a"]["gemini"], results["a"]["groq"]), 8)
