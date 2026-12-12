"""Luồng chấm thuần của LlmScorer.java: hạ bậc ý, tính lại CORRECTNESS, kiểm quote, giữ lỗi có căn cứ, trừ điểm."""
from dataclasses import dataclass, replace
from typing import List

from evalkit.budget import BudgetExhausted
from evalkit.pacing import DailyQuotaExceeded
from evalkit.port import correctness, quote
from evalkit.port.validator import InvalidResult, LlmResult, PointScore, validate


@dataclass(frozen=True)
class KnowledgeError:
    """Java: KnowledgeError (index, quote, explanation); đánh số từ 1."""
    index: int
    quote: str
    explanation: str


def check_points(points, transcript):
    """Java: LlmScorer.java:91-104 (checkPoints). Khen mà quote không có trong transcript thì hạ bậc:
    COVERED -> PARTIAL, PARTIAL -> MISSING, gắn quote_invalid."""
    result = []
    for p in points:
        praised = p.verdict in ("COVERED", "PARTIAL")  # Java: :95
        if praised and not quote.is_supported(p.quote, transcript):  # Java: :96
            lowered = "PARTIAL" if p.verdict == "COVERED" else "MISSING"  # Java: :97
            result.append(replace(p, verdict=lowered, quote_invalid=True))
        else:
            result.append(p)
    return result


def apply_correctness(criteria, points, error_count):
    """Java: LlmScorer.java:107-122 (applyCorrectness). Không có ý thì giữ nguyên tiêu chí.

    CORRECTNESS = điểm từ các ý (đã trừ error_count); quote = quote đầu tiên hợp lệ của ý COVERED/PARTIAL.
    """
    if not points:  # Java: :110-112
        return list(criteria)
    score = correctness.score([p.verdict for p in points], error_count)  # Java: :113
    chosen = None  # Java: :114-118 (findFirst().orElse(null))
    for p in points:
        if not p.quote_invalid and p.verdict in ("COVERED", "PARTIAL"):
            chosen = p.quote
            break
    return [  # Java: :119-121
        quote.CriterionScore(c.code, score, c.reasoning, chosen, False) if c.code == "CORRECTNESS" else c
        for c in criteria
    ]


def score_once(raw_json, question_type, reference_points, transcript):
    """Java: LlmScorer.java:51-64 (scoreOnce). Quá nửa quote tiêu chí sai thì ném InvalidResult."""
    parsed = validate(raw_json, question_type, reference_points)  # Java: :52-53
    points = check_points(parsed.points, transcript)  # Java: :54
    criteria = apply_correctness(parsed.criteria, points, 0)  # Java: :55
    checked = quote.check(criteria, transcript)  # Java: :56
    if checked.more_than_half_invalid():  # Java: :57-59
        raise InvalidResult("Quá nửa trích dẫn không có trong transcript")
    return LlmResult(parsed.off_topic, parsed.injection_suspected, checked.criteria,
                     parsed.feedback_text, parsed.sample_answer, points)  # Java: :60-61


def score(fetch, question_type, reference_points, transcript):
    """Java: LlmScorer.java:41-49 + OneRetry.java:14-20. Thử lại đúng 1 lần nếu lần đầu lỗi (tối đa 2 lần gọi),
    lần hai lỗi thì ném lỗi lần hai. fetch(attempt) (attempt = 1|2) trả về chuỗi JSON thô của LLM."""
    try:
        return score_once(fetch(1), question_type, reference_points, transcript)
    except (BudgetExhausted, DailyQuotaExceeded):  # dừng hạ tầng: không thử lại lượt 2
        raise
    except Exception:  # Java: RuntimeException ở OneRetry.java:15
        return score_once(fetch(2), question_type, reference_points, transcript)


def keep_supported(errors, transcript):
    """Java: LlmScorer.java:70-78 (keepSupported). Bỏ lỗi có quote không nằm trong transcript, đánh số lại từ 1."""
    kept = []
    for e in errors:
        if quote.is_supported(e.quote, transcript):
            kept.append(KnowledgeError(len(kept) + 1, e.quote, e.explanation))
    return kept


def penalize(result, errors):
    """Java: LlmScorer.java:85-92 (penalize). Không lỗi hoặc không có ý đối chiếu thì giữ nguyên."""
    if not errors or not result.points:  # Java: :86-88
        return result
    criteria = apply_correctness(result.criteria, result.points, len(errors))  # Java: :89
    return replace(result, criteria=criteria)  # Java: :90-91
