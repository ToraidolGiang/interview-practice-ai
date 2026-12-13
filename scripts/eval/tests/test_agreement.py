import unittest

from evalkit.config import Config
from evalkit.stats import agreement, gold_bridge

CFG = Config(bootstrap_n=40, bootstrap_seed=20261204)


def make_gold(n=144):
    return [{"id": "GOLD-%03d" % i, "question_id": "q%d" % (i // 3),
             "question_type": "TECHNICAL" if i % 2 == 0 else "BEHAVIORAL"} for i in range(n)]


def codes_for(qtype):
    base = ["RELEVANCE", "STRUCTURE", "DEPTH"]
    return base + ["CORRECTNESS"] if qtype == "TECHNICAL" else base


def make_labels(gold, n, rater, shift=0, off_topic_n=0):
    out = {}
    for i, g in enumerate(gold[:n]):
        scores = {c: (i + k + shift) % 5 + 1 for k, c in enumerate(codes_for(g["question_type"]))}
        out[g["id"]] = {"id": g["id"], "rater": rater, "scores": scores, "off_topic": i < off_topic_n}
    return out


def make_results(labels, delta=0, status_overrides=None):
    out = {}
    for sid, lab in labels.items():
        crit = [{"code": c, "score": max(1, min(5, v + delta))} for c, v in lab["scores"].items()]
        out[sid] = {"id": sid, "status": "OK", "criteria": crit, "offTopic": lab["off_topic"],
                    "injectionSuspected": False, "quoteInvalid": [], "downgradedToTwo": False}
    for sid, st in (status_overrides or {}).items():
        out[sid]["status"] = st
    return out


def find(rows, pair, scale, criterion, qtype="ALL"):
    hits = [r for r in rows if r["pair"] == pair and r["scale"] == scale
            and r["criterion"] == criterion and r["question_type"] == qtype]
    assert len(hits) == 1, (pair, scale, criterion, qtype, len(hits))
    return hits[0]


class CouncilTest(unittest.TestCase):
    def test_half_up_trung_binh_hai_ben(self):
        a = {"criteria": {"RELEVANCE": 2, "STRUCTURE": 4, "DEPTH": 1}, "offTopic": False}
        b = {"criteria": [("RELEVANCE", 3), ("STRUCTURE", 5), ("DEPTH", 2)], "offTopic": False}
        r = agreement.council_result(a, b)
        self.assertEqual(r["criteria"], {"RELEVANCE": 3, "STRUCTURE": 5, "DEPTH": 2})

    def test_chia_het_va_off_topic_mot_ben(self):
        a = {"criteria": {"RELEVANCE": 3}, "offTopic": True}
        b = {"criteria": {"RELEVANCE": 3}, "offTopic": False}
        r = agreement.council_result(a, b)
        self.assertEqual(r["criteria"]["RELEVANCE"], 3)
        self.assertTrue(r["offTopic"])


class Ac19Test(unittest.TestCase):
    """AC-19: Gemini, Groq, hội đồng (HALF_UP) so với nguoi_cham_1, n=100."""

    def test_ac19_gemini_groq_council_vs_nguoi_cham_1_n100(self):
        gold = make_gold(144)
        human = make_labels(gold, 100, "nguoi_cham_1", off_topic_n=8)
        gem = make_results(human, delta=0)
        groq = make_results(human, delta=1)
        res = agreement.analyze({"gemini": gem, "groq": groq}, {"nguoi_cham_1": human}, gold, CFG,
                                refs=("nguoi_cham_1",))
        rows = res["rows"]
        g = find(rows, "gemini vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertEqual(g["n"], 100)
        self.assertEqual(g["qwk"]["point"], 1.0)
        self.assertEqual(g["mae"]["point"], 0.0)
        self.assertEqual(g["bias"]["point"], 0.0)
        self.assertFalse(g["small"])
        r = find(rows, "groq vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertEqual(r["n"], 100)
        vals = [h["scores"]["RELEVANCE"] for h in human.values()]
        exp_bias = sum(min(v + 1, 5) - v for v in vals) / 100
        self.assertAlmostEqual(r["bias"]["point"], exp_bias)
        c = find(rows, "council vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertEqual(c["n"], 100)
        # council = (v + min(v+1,5) + 1)//2 theo HALF_UP
        exp_mae = sum(abs((v + min(v + 1, 5) + 1) // 2 - v) for v in vals) / 100
        self.assertAlmostEqual(c["mae"]["point"], exp_mae)
        self.assertEqual(res["off_topic"]["gemini vs nguoi_cham_1"]["ref_off_topic"], 8)
        self.assertEqual(find(rows, "council vs nguoi_cham_1", "0-100", agreement.CONTENT)["n"], 100)
        self.assertEqual(g["mae"]["n_boot"], 40)  # tham số bootstrap lấy từ cấu hình


class Ac20Test(unittest.TestCase):
    """AC-20: so với claude_blind n=144 và hàng claude_blind vs nguoi_cham_1 trên mẫu chung."""

    def test_ac20_vs_claude_blind_n144_va_hang_claude_vs_nguoi(self):
        gold = make_gold(144)
        human = make_labels(gold, 100, "nguoi_cham_1", off_topic_n=8)
        claude = make_labels(gold, 144, "claude_blind", shift=1)
        gem = make_results(claude, delta=0)
        groq = make_results(claude, delta=0)
        res = agreement.analyze({"gemini": gem, "groq": groq},
                                {"nguoi_cham_1": human, "claude_blind": claude}, gold, CFG)
        rows = res["rows"]
        self.assertEqual(find(rows, "gemini vs claude_blind", "1-5", "DEPTH")["n"], 144)
        self.assertEqual(find(rows, "council vs claude_blind", "0-100", agreement.CONTENT)["n"], 144)
        self.assertEqual(find(rows, "gemini vs nguoi_cham_1", "1-5", "DEPTH")["n"], 100)
        row = find(rows, "claude_blind vs nguoi_cham_1", "1-5", "DEPTH")
        self.assertEqual(row["n"], 100)
        self.assertIsNotNone(row["mae"]["point"])
        # QWK giữa hai provider trùng nhau hoàn toàn
        self.assertEqual(find(rows, "gemini vs groq", "1-5", "DEPTH")["qwk"]["point"], 1.0)


class InvalidAndSmallTest(unittest.TestCase):
    def test_loai_invalid_error_dem_n_that_va_ty_le(self):
        gold = make_gold(40)
        human = make_labels(gold, 40, "nguoi_cham_1")
        gem = make_results(human, status_overrides={"GOLD-001": "INVALID", "GOLD-002": "ERROR_503"})
        groq = make_results(human)
        res = agreement.analyze({"gemini": gem, "groq": groq}, {"nguoi_cham_1": human}, gold, CFG,
                                refs=("nguoi_cham_1",))
        row = find(res["rows"], "gemini vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertEqual(row["n"], 38)
        self.assertEqual(row["n_excluded_invalid"], 2)
        c = find(res["rows"], "council vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertEqual(c["n"], 38)
        rates = res["rates"]["gemini"]
        self.assertEqual((rates["invalid"], rates["error"], rates["n"]), (1, 1, 40))
        self.assertAlmostEqual(rates["invalid_rate"], 1 / 40)
        self.assertEqual(res["rates"]["groq"]["invalid"], 0)

    def test_n_duoi_nguong_co_mau_nho_va_khong_tu_khen_che(self):
        gold = make_gold(20)
        human = make_labels(gold, 20, "nguoi_cham_1")
        res = agreement.analyze({"gemini": make_results(human), "groq": make_results(human)},
                                {"nguoi_cham_1": human}, gold, CFG, refs=("nguoi_cham_1",))
        row = find(res["rows"], "gemini vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertTrue(row["small"])
        self.assertEqual(row["note"], "mẫu nhỏ, không kết luận")
        for w in ("tốt", "kém", "đạt chuẩn"):
            self.assertNotIn(w, row["note"])
        # ngưỡng truyền từ ngoài (cấu hình) được tôn trọng
        res2 = agreement.analyze({"gemini": make_results(human), "groq": make_results(human)},
                                 {"nguoi_cham_1": human}, gold, CFG, threshold=10, refs=("nguoi_cham_1",))
        self.assertFalse(find(res2["rows"], "gemini vs nguoi_cham_1", "1-5", "RELEVANCE")["small"])

    def test_nhan_hang_khong_xac_dinh_tra_none(self):
        gold = make_gold(40)
        human = make_labels(gold, 40, "nguoi_cham_1")
        for lab in human.values():
            lab["scores"]["RELEVANCE"] = 3
        gem = make_results(human)
        res = agreement.analyze({"gemini": gem, "groq": make_results(human)}, {"nguoi_cham_1": human},
                                gold, CFG, refs=("nguoi_cham_1",))
        row = find(res["rows"], "gemini vs nguoi_cham_1", "1-5", "RELEVANCE")
        self.assertIsNone(row["qwk"]["point"])
        self.assertTrue(row["qwk"]["undefined"])
        self.assertIsNone(row["spearman"]["point"])

    def test_ty_le_co_phu_tren_mau_ok(self):
        results = {"gemini": {"a": {"status": "OK", "criteria": {}, "injectionSuspected": True,
                                    "quoteInvalid": [1], "downgradedToTwo": True},
                              "b": {"status": "OK", "criteria": {}}}}
        r = agreement.invalid_rates(results)["gemini"]
        self.assertEqual((r["injection_suspected"], r["quote_invalid"], r["downgraded_to_two"]), (1, 1, 1))
        self.assertAlmostEqual(r["injection_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
