"""Precision / recall / F1 kèm CI bootstrap theo cụm."""

from evalkit.stats.bootstrap import DEFAULT_N_BOOT, DEFAULT_SEED, cluster_bootstrap


def prf(tp, fp, fn):
    """Trả dict precision, recall, f1; mỗi giá trị là None khi mẫu số 0 (không chia 0)."""
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    return {"precision": precision, "recall": recall, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def counts(y_true, y_pred):
    """Đếm tp/fp/fn từ hai dãy bool cùng độ dài."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true và y_pred phải cùng độ dài")
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if not t and p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and not p)
    return tp, fp, fn


def false_alarm_rate(flags):
    """Tỷ lệ báo động giả: flags là dãy bool (mẫu 'đầy đủ' bị báo lỗi). None khi rỗng."""
    return sum(1 for f in flags if f) / len(flags) if flags else None


def prf_with_ci(y_true, y_pred, clusters, n_boot=DEFAULT_N_BOOT, seed=DEFAULT_SEED):
    """P/R/F1 và CI cho từng chỉ số; trả {"precision": {...}, "recall": {...}, "f1": {...}}."""
    if not (len(y_true) == len(y_pred) == len(clusters)):
        raise ValueError("y_true, y_pred, clusters phải cùng độ dài")
    out = {}
    for name in ("precision", "recall", "f1"):
        def stat(idx, name=name):
            tp, fp, fn = counts([y_true[i] for i in idx], [y_pred[i] for i in idx])
            return prf(tp, fp, fn)[name]
        out[name] = cluster_bootstrap(clusters, stat, n_boot=n_boot, seed=seed)
    return out
