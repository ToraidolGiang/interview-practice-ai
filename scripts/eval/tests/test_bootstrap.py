import sys
import unittest
from pathlib import Path

from evalkit.stats import bootstrap, gold_bridge
from evalkit.stats.bootstrap import cluster_bootstrap, is_small


def mae_stat(a, b):
    return lambda idx: gold_bridge.mae([a[i] for i in idx], [b[i] for i in idx])


def qwk_stat(a, b):
    return lambda idx: gold_bridge.qwk([a[i] for i in idx], [b[i] for i in idx])


class GoldBridgeTest(unittest.TestCase):
    def test_metrics_come_from_gold_directory(self):
        self.assertEqual(Path(gold_bridge.metrics.__file__).resolve(), gold_bridge.GOLD_DIR / "metrics.py")
        self.assertIs(gold_bridge.qwk, sys.modules["metrics"].quadratic_weighted_kappa)

    def test_qwk_none_for_constant_labels(self):
        self.assertIsNone(gold_bridge.qwk([3, 3], [3, 3]))


class ClusterBootstrapTest(unittest.TestCase):
    def test_all_agree_gives_degenerate_ci(self):
        a = [1, 2, 3, 4, 5, 2] * 2
        clusters = ["q1", "q1", "q2", "q2", "q3", "q3"] * 2
        r = cluster_bootstrap(clusters, mae_stat(a, a), n_boot=200)
        self.assertEqual((r["point"], r["lo"], r["hi"]), (0.0, 0.0, 0.0))
        self.assertTrue(r["degenerate"])

    def test_same_seed_repeats_and_other_seed_may_differ(self):
        a = [1, 2, 3, 4, 5, 3, 2, 4]
        b = [1, 3, 3, 5, 4, 3, 1, 4]
        c = ["q1", "q1", "q2", "q2", "q3", "q3", "q4", "q4"]
        r1 = cluster_bootstrap(c, mae_stat(a, b), n_boot=300)
        r2 = cluster_bootstrap(c, mae_stat(a, b), n_boot=300)
        self.assertEqual(r1, r2)
        self.assertEqual(r1["n_boot"], 300)
        self.assertLessEqual(r1["lo"], r1["point"] + 1e-9)
        self.assertGreaterEqual(r1["hi"], r1["point"] - 1e-9)

    def test_resamples_whole_clusters(self):
        seen = []

        def stat(idx):
            seen.append(sorted(idx.tolist()))
            return 0.0

        cluster_bootstrap(["x", "x", "y", "y", "y"], stat, n_boot=50)
        allowed = {0, 1, 2, 3, 4}
        for s in seen[1:]:
            self.assertTrue(set(s) <= allowed)
            # cụm x (2 mẫu) và y (3 mẫu): số lần x xuất hiện luôn chẵn theo mẫu, y theo bội 3
            self.assertEqual(s.count(0), s.count(1))
            self.assertTrue(s.count(2) == s.count(3) == s.count(4))

    def test_dropped_counted_when_qwk_undefined(self):
        # q1 chỉ có nhãn 3 khớp, q2 có nhãn đa dạng: lần chỉ bốc q1 -> QWK None
        a = [3, 3, 1, 5, 2, 4]
        c = ["q1", "q1", "q2", "q2", "q2", "q2"]
        r = cluster_bootstrap(c, qwk_stat(a, a), n_boot=400)
        self.assertGreater(r["dropped"], 0)
        self.assertEqual(r["used"] + r["dropped"], 400)
        self.assertEqual(r["point"], 1.0)

    def test_constant_labels_all_dropped_no_zero_division(self):
        a = [3, 3, 3, 3]
        r = cluster_bootstrap(["q1", "q1", "q2", "q2"], qwk_stat(a, a), n_boot=50)
        self.assertIsNone(r["point"])
        self.assertIsNone(r["lo"])
        self.assertIsNone(r["hi"])
        self.assertEqual(r["dropped"], 50)
        self.assertTrue(r["undefined"])

    def test_empty_group(self):
        r = cluster_bootstrap([], lambda idx: 0.0, n_boot=10)
        self.assertEqual((r["n"], r["n_clusters"], r["used"]), (0, 0, 0))
        self.assertIsNone(r["lo"])
        self.assertTrue(r["small"])

    def test_single_cluster_flagged_and_degenerate(self):
        a = [1, 2, 3]
        b = [2, 2, 5]
        r = cluster_bootstrap(["q1"] * 3, mae_stat(a, b), n_boot=100)
        self.assertTrue(r["single_cluster"])
        self.assertTrue(r["degenerate"])
        self.assertEqual(r["lo"], r["hi"])

    def test_small_flag_threshold(self):
        self.assertTrue(is_small(29))
        self.assertFalse(is_small(30))
        self.assertFalse(is_small(36))
        self.assertTrue(is_small(36, threshold=40))

    def test_defaults(self):
        self.assertEqual((bootstrap.DEFAULT_N_BOOT, bootstrap.DEFAULT_SEED), (2000, 20261204))


if __name__ == "__main__":
    unittest.main()
