"""Tính điểm tổng và điểm nội dung (port ScoreCalculator.java), Decimal HALF_UP."""
from collections import namedtuple
from decimal import ROUND_HALF_UP, Context, Decimal

from .versions import DELIVERY_WEIGHT, llm_weights

# Ngưỡng/hằng: Java: ScoreCalculator.java:25-28
OFF_TOPIC_CAP = Decimal(30)
_HUNDRED = Decimal(100)
_FOUR = Decimal(4)
_PRECISION = Context(prec=20, rounding=ROUND_HALF_UP)  # MathContext(20, HALF_UP)
_EXACT = Context(prec=60)

ScoreOutcome = namedtuple("ScoreOutcome", ["total_score", "content_score"])


def _points(weight, score):
    """Java: ScoreCalculator.java:67-69. w*(s-1)/4."""
    return _PRECISION.divide(_EXACT.multiply(weight, _EXACT.subtract(score, Decimal(1))), _FOUR)


def _round(value):
    """Java: ScoreCalculator.java:71-73. setScale(1, HALF_UP)."""
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _require_exact_criteria(expected, criteria):
    """Java: ScoreCalculator.java:75-85."""
    seen = set()
    for code, _ in criteria:
        if code in seen:
            raise ValueError("Trùng tiêu chí: %s" % code)
        seen.add(code)
    if seen != set(expected):
        raise ValueError("Bộ tiêu chí không khớp loại câu hỏi: %s" % sorted(seen))


def calculate(question_type, criteria, delivery=None, off_topic=False):
    """Java: ScoreCalculator.java:35-64 (calculate).

    criteria: danh sách (code, điểm nguyên 1-5); delivery: Decimal điểm Delivery hoặc None khi thiếu dữ liệu.
    Trả ScoreOutcome(total_score, content_score) là Decimal một chữ số thập phân.
    """
    weights = llm_weights(question_type)  # Java: :37
    criteria = list(criteria)
    _require_exact_criteria(weights.keys(), criteria)  # Java: :38
    llm_points = Decimal(0)
    llm_weight_sum = Decimal(0)
    for code, s in criteria:  # Java: :42-49
        if s < 1 or s > 5:
            raise ValueError("Điểm tiêu chí ngoài 1-5: %s" % code)
        w = Decimal(weights[code])
        llm_points = _EXACT.add(llm_points, _points(w, Decimal(s)))
        llm_weight_sum = _EXACT.add(llm_weight_sum, w)
    content = _PRECISION.divide(_EXACT.multiply(llm_points, _HUNDRED), llm_weight_sum)  # Java: :52
    if delivery is not None:  # Java: :54-59
        total = _EXACT.add(llm_points, _points(DELIVERY_WEIGHT, Decimal(delivery)))
    else:
        total = content
    if off_topic and total > OFF_TOPIC_CAP:  # Java: :60-62
        total = OFF_TOPIC_CAP
    return ScoreOutcome(_round(total), _round(content))
