"""Bootstrap percentile lấy lại mẫu theo cụm (question_id), không theo từng mẫu."""

import numpy as np

DEFAULT_N_BOOT = 2000
DEFAULT_SEED = 20261204
DEFAULT_CONFIDENCE = 0.95
SMALL_N = 30


def is_small(n, threshold=SMALL_N):
    """Cờ nhóm nhỏ (AC-22): n < ngưỡng."""
    return n < threshold


def cluster_bootstrap(clusters, stat_fn, n_boot=DEFAULT_N_BOOT, seed=DEFAULT_SEED,
                      confidence=DEFAULT_CONFIDENCE, small_threshold=SMALL_N):
    """CI percentile cho stat_fn, lấy lại mẫu theo cụm.

    clusters: dãy nhãn cụm (vd question_id), mỗi phần tử ứng một mẫu.
    stat_fn: nhận mảng chỉ số mẫu (numpy int), trả số hoặc None khi không xác định.
    Trả dict: point, lo, hi, n, n_clusters, n_boot, used, dropped, small,
    single_cluster, degenerate, undefined. lo/hi là None khi không có lần hợp lệ.
    """
    n = len(clusters)
    result = {"point": None, "lo": None, "hi": None, "n": n, "n_clusters": 0,
              "n_boot": n_boot, "used": 0, "dropped": 0, "small": is_small(n, small_threshold),
              "single_cluster": False, "degenerate": False, "undefined": True}
    if n == 0:
        return result
    groups = {}
    for i, key in enumerate(clusters):
        groups.setdefault(key, []).append(i)
    members = [np.asarray(v, dtype=np.int64) for v in groups.values()]
    k = len(members)
    result["n_clusters"] = k
    result["single_cluster"] = k == 1
    result["point"] = stat_fn(np.arange(n, dtype=np.int64))

    rng = np.random.default_rng(seed)
    values = []
    for _ in range(n_boot):
        picks = rng.integers(0, k, size=k)
        value = stat_fn(np.concatenate([members[p] for p in picks]))
        if value is not None:
            values.append(value)
    result["used"] = len(values)
    result["dropped"] = n_boot - len(values)
    if values:
        tail = (1 - confidence) / 2 * 100
        lo, hi = np.percentile(values, [tail, 100 - tail])
        result["lo"], result["hi"] = float(lo), float(hi)
        result["degenerate"] = result["lo"] == result["hi"]
        result["undefined"] = result["point"] is None
    return result
