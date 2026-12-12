import unittest

from evalkit.stats.prf import counts, false_alarm_rate, prf, prf_with_ci


class PrfTest(unittest.TestCase):
    def test_hand_example(self):
        r = prf(tp=6, fp=2, fn=4)
        self.assertAlmostEqual(r["precision"], 0.75)
        self.assertAlmostEqual(r["recall"], 0.6)
        self.assertAlmostEqual(r["f1"], 12 / 18)

    def test_zero_denominators_return_none(self):
        r = prf(0, 0, 0)
        self.assertEqual((r["precision"], r["recall"], r["f1"]), (None, None, None))
        r = prf(0, 3, 0)
        self.assertEqual(r["precision"], 0.0)
        self.assertIsNone(r["recall"])

    def test_counts(self):
        self.assertEqual(counts([True, True, False, False], [True, False, True, False]), (1, 1, 1))
        with self.assertRaises(ValueError):
            counts([True], [])

    def test_false_alarm_rate(self):
        self.assertEqual(false_alarm_rate([True, False, False, False]), 0.25)
        self.assertIsNone(false_alarm_rate([]))

    def test_ci_degenerate_when_perfect(self):
        t = [True, False, True, False, True, False]
        c = ["q1", "q1", "q2", "q2", "q3", "q3"]
        r = prf_with_ci(t, t, c, n_boot=200)
        self.assertEqual(r["precision"]["point"], 1.0)
        self.assertEqual((r["recall"]["lo"], r["recall"]["hi"]), (1.0, 1.0))
        self.assertTrue(r["f1"]["small"])

    def test_ci_repeatable_and_bounded(self):
        t = [True, True, False, False, True, False, True, True]
        p = [True, False, False, True, True, False, True, False]
        c = ["q1", "q1", "q2", "q2", "q3", "q3", "q4", "q4"]
        r1 = prf_with_ci(t, p, c, n_boot=300)
        self.assertEqual(r1, prf_with_ci(t, p, c, n_boot=300))
        for name in ("precision", "recall", "f1"):
            self.assertGreaterEqual(r1[name]["lo"], 0.0)
            self.assertLessEqual(r1[name]["hi"], 1.0)

    def test_empty_and_length_mismatch(self):
        r = prf_with_ci([], [], [], n_boot=10)
        self.assertIsNone(r["precision"]["lo"])
        with self.assertRaises(ValueError):
            prf_with_ci([True], [True], [], n_boot=10)


if __name__ == "__main__":
    unittest.main()
