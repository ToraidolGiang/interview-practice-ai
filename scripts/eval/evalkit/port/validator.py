"""Kiểm schema đầu ra LLM (port LlmResultValidator.java). Thuần; sai schema thì ném InvalidResult."""
import json
from dataclasses import dataclass
from typing import List, Optional

from evalkit.port.prompt import llm_codes
from evalkit.port.quote import CriterionScore
from evalkit.port.schema import VERDICTS


class InvalidResult(Exception):
    """Java: LlmException(INVALID_RESULT, message), LlmResultValidator.java:165-167. Thông báo không chép nội dung LLM."""


@dataclass(frozen=True)
class PointScore:
    """Java: PointScore (position, pointText, verdict, quote, note, quoteInvalid), dùng tại :93-94."""
    position: int
    point_text: str
    verdict: str
    quote: Optional[str] = None
    note: Optional[str] = None
    quote_invalid: bool = False


@dataclass(frozen=True)
class LlmResult:
    """Java: LlmResult, LlmResultValidator.java:70."""
    off_topic: bool
    injection_suspected: bool
    criteria: List[CriterionScore]
    feedback_text: str
    sample_answer: Optional[str]
    points: List[PointScore]


def _is_int(node):
    # Java: isIntegralNumber (bool và float như 3.0 không phải số nguyên)
    return isinstance(node, int) and not isinstance(node, bool)


def _path(node, key):
    # Java: JsonNode.path() trên nút không phải object trả về nút "missing"
    return node.get(key) if isinstance(node, dict) else None


def _require_boolean(parent, field):
    """Java: LlmResultValidator.java:145-151."""
    node = _path(parent, field)
    if not isinstance(node, bool):
        raise InvalidResult(field + " phải là boolean")
    return node


def _require_text(parent, field):
    """Java: LlmResultValidator.java:153-159."""
    node = _path(parent, field)
    if not isinstance(node, str):
        raise InvalidResult(field + " phải là chuỗi")
    return node


def _opt_text(node):
    return node if isinstance(node, str) else None  # Java: quote.isString() ? ... : null


def validate(raw_json, question_type, reference_points=()):
    """Java: LlmResultValidator.java:44-71 (validate). reference_points không rỗng thì points bắt buộc."""
    try:  # Java: :46-51
        root = json.loads(raw_json)
    except (ValueError, TypeError):
        raise InvalidResult("Kết quả LLM không phải JSON hợp lệ") from None
    if not isinstance(root, dict):
        raise InvalidResult("Kết quả LLM không phải đối tượng JSON")
    off_topic = _require_boolean(root, "offTopic")  # Java: :58
    injection = _require_boolean(root, "injectionSuspected")  # Java: :59
    feedback = _require_text(root, "feedbackText")  # Java: :60
    sample = _opt_text(root.get("sampleAnswer"))  # Java: :61-62
    criteria = _parse_criteria(root.get("criteria"), question_type)  # Java: :64
    points = _parse_points(root.get("points"), list(reference_points)) if reference_points else []  # Java: :65-66
    return LlmResult(off_topic, injection, criteria, feedback, sample, points)


def _parse_points(node, reference_points):
    """Java: LlmResultValidator.java:73-107 (parsePoints)."""
    n = len(reference_points)
    if not isinstance(node, list) or len(node) != n:  # Java: :74-76
        raise InvalidResult("points phải là mảng đúng %d phần tử" % n)
    by_position = [None] * n
    for item in node:
        if not isinstance(item, dict):  # Java: :80-82
            raise InvalidResult("Phần tử points không phải đối tượng")
        index = item.get("index")
        if not _is_int(index) or index < 1 or index > n:  # Java: :84-88
            raise InvalidResult("index của points ngoài khoảng 1-%d" % n)
        if by_position[index - 1] is not None:  # Java: :90-92
            raise InvalidResult("Trùng index points %d" % index)
        verdict = item.get("verdict")
        if not isinstance(verdict, str):  # Java: :94-96
            raise InvalidResult("Thiếu verdict của points")
        if verdict not in VERDICTS:  # Java: :97-102 (Verdict.valueOf phân biệt hoa/thường)
            raise InvalidResult("verdict của points không hợp lệ")
        by_position[index - 1] = PointScore(index, reference_points[index - 1], verdict,
                                            _opt_text(item.get("quote")), _opt_text(item.get("note")), False)
    return by_position  # đủ n phần tử khác nhau nên không còn None


def _parse_criteria(node, question_type):
    """Java: LlmResultValidator.java:109-143 (parseCriteria)."""
    if not isinstance(node, list):  # Java: :110-112
        raise InvalidResult("criteria phải là mảng")
    expected = set(llm_codes(question_type))  # Java: :113
    seen = set()
    result = []
    for item in node:
        if not isinstance(item, dict):  # Java: :117-119
            raise InvalidResult("Phần tử criteria không phải đối tượng")
        code = item.get("code")  # Java: :120, 131-141 (parseCode)
        if not isinstance(code, str):
            raise InvalidResult("Thiếu mã tiêu chí")
        if code not in ("RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS"):
            raise InvalidResult("Mã tiêu chí không hợp lệ")
        if code not in expected:  # Java: :121-123
            raise InvalidResult("Tiêu chí %s không thuộc loại câu hỏi %s" % (code, question_type))
        if code in seen:  # Java: :124-126
            raise InvalidResult("Trùng tiêu chí " + code)
        seen.add(code)
        score = item.get("score")  # Java: :127-132 (chỉ nhận số nguyên 1-5)
        if not _is_int(score) or score < 1 or score > 5:
            raise InvalidResult("Điểm tiêu chí %s phải là số nguyên 1-5" % code)
        reasoning = _require_text(item, "reasoning")  # Java: :133
        result.append(CriterionScore(code, score, reasoning, _opt_text(item.get("quote")), False))  # Java: :134-136
    if seen != expected:  # Java: :138-140
        raise InvalidResult("Thiếu tiêu chí so với loại câu hỏi " + question_type)
    return result
