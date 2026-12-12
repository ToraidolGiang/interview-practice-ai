import json
import shutil
import tempfile
import unittest
from pathlib import Path

from evalkit.synth import assemble as asm
from evalkit.synth import variants as var

REPO = Path(__file__).resolve().parents[3]
Q = {
    "question_id": "q1",
    "question": "Giải thích DNS?",
    "reference_answer": "- A ánh xạ tên miền tới IPv4\n- CNAME đặt bí danh\n- MX chỉ định máy chủ mail",
}
SWAPS = [
    {"question_id": "q1", "point_index": 0, "original": "A ánh xạ tên miền tới IPv4", "replacement": "A đặt bí danh", "note": ""},
    {"question_id": "q1", "point_index": 1, "original": "không có trong transcript", "replacement": "x", "note": ""},
]


class SynthTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def build(self, **kw):
        return var.build_variants([Q], SWAPS, **kw)

    def by_id(self, variants):
        return {v["id"]: v for v in variants}

    def test_variant_count_and_ids(self):
        variants, report = self.build()
        # 1 full + 3 drop + 1 swap (ý 1 original không khớp, ý 2 không có mục)
        self.assertEqual(len(variants), 5)
        self.assertTrue(all(v["id"].startswith("syn-") for v in variants))
        self.assertEqual(sorted(self.by_id(variants)), ["syn-q1-drop-0", "syn-q1-drop-1", "syn-q1-drop-2", "syn-q1-full", "syn-q1-swap-0"])

    def test_expected_labels(self):
        v = self.by_id(self.build()[0])
        self.assertEqual(v["syn-q1-full"]["expected"], {"missing": [], "swapped": [], "full": True})
        self.assertEqual(v["syn-q1-drop-1"]["expected"], {"missing": [1], "swapped": [], "full": False})
        self.assertEqual(v["syn-q1-swap-0"]["expected"], {"missing": [], "swapped": [0], "full": False})
        self.assertEqual(v["syn-q1-drop-1"]["source"], {"question_id": "q1", "point_index": 1, "kind": "drop"})
        self.assertNotIn("CNAME đặt bí danh", v["syn-q1-drop-1"]["transcript"])
        self.assertIn("A ánh xạ tên miền tới IPv4", v["syn-q1-drop-1"]["transcript"])

    def test_swap_replaces_only_listed_string(self):
        v = self.by_id(self.build()[0])
        self.assertIn("A đặt bí danh", v["syn-q1-swap-0"]["transcript"])
        self.assertNotIn("A ánh xạ tên miền tới IPv4", v["syn-q1-swap-0"]["transcript"])
        self.assertIn("CNAME đặt bí danh", v["syn-q1-swap-0"]["transcript"])

    def test_points_without_swap_are_skipped_and_reported(self):
        _, report = self.build()
        self.assertEqual((report["swappable"], report["total_points"]), (1, 3))
        reasons = {(n["point_index"]): n["reason"] for n in report["not_checkable"]}
        self.assertEqual(sorted(reasons), [1, 2])
        self.assertIn("original", reasons[1])
        self.assertIn("swaps.json", reasons[2])

    def test_swap_entry_for_unknown_point_is_reported(self):
        swaps = SWAPS + [{"question_id": "zzz", "point_index": 0, "original": "a", "replacement": "b", "note": ""}]
        _, report = var.build_variants([Q], swaps)
        self.assertEqual(report["unknown_question_ids"], ["zzz"])
        self.assertEqual(len(report["invalid_swap_entries"]), 1)

    def test_duplicate_swap_entry_rejected(self):
        p = self.tmp / "s.json"
        p.write_text(json.dumps(SWAPS[:1] * 2), encoding="utf-8")
        with self.assertRaises(ValueError):
            var.load_swaps(p)

    def test_deterministic_with_same_seed_and_varies_with_seed(self):
        a = self.build(seed=7)[0]
        b = self.build(seed=7)[0]
        self.assertEqual(a, b)
        transcripts = {self.build(seed=s)[0][0]["transcript"] for s in range(20)}
        self.assertGreater(len(transcripts), 1)

    def test_override_wins_and_swap_skipped_if_original_gone(self):
        path = self.tmp / "override.json"
        path.write_text(json.dumps({"q1": {"0": "Em nghĩ A trỏ tên tới IP"}}), encoding="utf-8")
        override = asm.load_override(path)
        variants, report = self.build(override=override)
        v = self.by_id(variants)
        self.assertIn("Em nghĩ A trỏ tên tới IP", v["syn-q1-full"]["transcript"])
        self.assertNotIn("A ánh xạ tên miền tới IPv4", v["syn-q1-full"]["transcript"])
        self.assertNotIn("syn-q1-swap-0", v)
        self.assertEqual(report["swappable"], 0)
        self.assertIn("Em nghĩ A trỏ tên tới IP", v["syn-q1-drop-2"]["transcript"])

    def test_missing_override_file_means_no_override(self):
        self.assertEqual(asm.load_override(self.tmp / "nope.json"), {})
        self.assertEqual(asm.load_override(None), {})

    def test_write_variants_to_temp_dir_and_roundtrip(self):
        variants, _ = self.build()
        target = var.write_variants(variants, self.tmp / "synthetic")
        rows = [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(rows, variants)

    def test_refuses_to_write_into_data_gold(self):
        variants, _ = self.build()
        gold = self.tmp / "data" / "gold"
        with self.assertRaises(ValueError):
            var.write_variants(variants, gold)
        self.assertFalse(gold.exists())

    def test_real_gold_and_swaps_file(self):
        gold = REPO / "data" / "gold" / "gold_v1.jsonl"
        if not gold.is_file():
            self.skipTest("không có gold_v1.jsonl")
        before = gold.read_bytes()
        questions = var.load_technical_questions(gold)
        swaps = var.load_swaps(REPO / "scripts" / "eval" / "swaps.json")
        variants, report = var.build_variants(questions, swaps)
        self.assertEqual(len(questions), 6)
        self.assertEqual(report["invalid_swap_entries"], [])
        self.assertEqual(report["unknown_question_ids"], [])
        # mọi mục swaps.json khớp transcript ghép thật (không bịa chuỗi)
        self.assertEqual(report["swappable"], len(swaps))
        self.assertEqual(len(variants), 6 + report["total_points"] + report["swappable"])
        self.assertEqual(gold.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
