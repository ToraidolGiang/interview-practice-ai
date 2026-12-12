"""Cầu nối tới scripts/gold/metrics.py: import một nguồn, không sao chép hàm."""

import sys
from pathlib import Path

GOLD_DIR = Path(__file__).resolve().parents[4] / "scripts" / "gold"
_EXPECTED = GOLD_DIR / "metrics.py"


def _load():
    if "metrics" in sys.modules:
        existing = getattr(sys.modules["metrics"], "__file__", None)
        if existing is None or Path(existing).resolve() != _EXPECTED:
            raise ImportError(f"Module 'metrics' trùng tên, không phải {_EXPECTED}: {existing}")
    elif str(GOLD_DIR) not in sys.path:
        sys.path.insert(0, str(GOLD_DIR))
    import metrics  # noqa: PLC0415

    if Path(metrics.__file__).resolve() != _EXPECTED:
        raise ImportError(f"metrics lấy từ {metrics.__file__}, mong đợi {_EXPECTED}")
    return metrics


metrics = _load()

qwk = metrics.quadratic_weighted_kappa  # None khi mẫu số 0
mae = metrics.mean_absolute_error
spearman = metrics.spearman  # None khi một dãy hằng
content_score = metrics.content_score  # KHÔNG làm tròn; làm tròn HALF_UP thuộc port/score.py
SCALE = metrics.SCALE
