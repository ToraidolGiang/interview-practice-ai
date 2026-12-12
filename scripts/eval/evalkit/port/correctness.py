"""Quy kết quả đối chiếu theo ý về điểm CORRECTNESS 1-5 (port CorrectnessCalculator.java)."""
from decimal import ROUND_HALF_UP, Context, Decimal

# Java: CorrectnessCalculator.java:18-19
_HALF = Decimal("0.5")
_FOUR = Decimal(4)
_EXACT = Context(prec=60)  # phép cộng/nhân chính xác như BigDecimal của Java
_COVERAGE_SCALE = Decimal("1e-10")  # Java: divide(n, 10, HALF_UP)


def score(verdicts, error_count=0):
    """Java: CorrectnessCalculator.java:30-50 (score). verdicts: chuỗi COVERED|PARTIAL|INCORRECT|MISSING.

    coverage = (COVERED + 0.5*PARTIAL - 0.5*INCORRECT - 0.5*error_count) / số ý, chặn dưới 0;
    điểm = 1 + HALF_UP(4*coverage). Không dùng round() của Python (làm tròn chẵn).
    """
    verdicts = list(verdicts)
    if error_count < 0:  # Java: :31-33
        raise ValueError("Số lỗi kiến thức không được âm")
    if not verdicts:  # Java: :34-36
        raise ValueError("Không có ý nào để tính điểm CORRECTNESS")
    total = Decimal(0)
    for v in verdicts:  # Java: :38-45
        if v == "COVERED":
            total = _EXACT.add(total, Decimal(1))
        elif v == "PARTIAL":
            total = _EXACT.add(total, _HALF)
        elif v == "INCORRECT":
            total = _EXACT.subtract(total, _HALF)
        elif v == "MISSING":
            pass
        else:
            raise ValueError("Verdict không hợp lệ: %r" % (v,))
    total = _EXACT.subtract(total, _EXACT.multiply(_HALF, Decimal(error_count)))  # Java: :46
    coverage = _EXACT.divide(total, Decimal(len(verdicts))).quantize(  # Java: :47-48
        _COVERAGE_SCALE, rounding=ROUND_HALF_UP)
    coverage = max(coverage, Decimal(0))
    return 1 + int(_EXACT.multiply(coverage, _FOUR).quantize(Decimal(1), rounding=ROUND_HALF_UP))  # Java: :49
