"""Dữ liệu và provider giả dùng chung cho test_cache/test_pipeline/test_runner_budget (không mạng, không khóa)."""
import json

from evalkit.budget import CallBudget
from evalkit.providers.base import RawResponse
from evalkit.providers.fake import FakeProvider
from evalkit.providers.http import HttpError

TRANSCRIPT = "Độ sâu tối đa của cây quyết định giới hạn số tầng. Số mẫu tối thiểu để chia nút giúp tránh quá khớp."
REF = "- Độ sâu tối đa\n- Số mẫu tối thiểu"
MODELS = {"grade": "m-grade", "check": "m-check"}
FAKE_KEY = "FAKE-SECRET-KEY-123"


def sample(sid="s1", qtype="TECHNICAL", ref=REF):
    return {"id": sid, "question_type": qtype, "question": "Giải thích cây quyết định " + sid,
            "reference_answer": ref, "transcript": TRANSCRIPT}


def grade_body(points=2, quote="Độ sâu tối đa của cây quyết định"):
    codes = ["RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS"]
    d = {"offTopic": False, "injectionSuspected": False, "feedbackText": "ok",
         "criteria": [{"code": c, "reasoning": "r", "quote": quote, "score": 4} for c in codes]}
    if points:
        d["points"] = [{"index": i, "verdict": "COVERED", "quote": quote, "note": "n"} for i in range(1, points + 1)]
    return json.dumps(d, ensure_ascii=False)


CHECK_EMPTY = json.dumps({"errors": []})


def router(grade=None, check=CHECK_EMPTY):
    """Hàm trả lời theo kind; grade có thể là chuỗi hoặc danh sách theo attempt."""
    grade = grade if grade is not None else grade_body()

    def f(call):
        if call.kind == "check":
            return check
        return grade[call.attempt - 1] if isinstance(grade, list) else grade
    return f


class BudgetedFake(FakeProvider):
    """Provider giả có đếm ngân sách như adapter thật; fail = số lượt HTTP lỗi hạ tầng trước khi thành công/thất bại."""

    def __init__(self, budget: CallBudget, responses, infra_calls=1, error_code=None):
        super().__init__(responses)
        self.budget, self.infra_calls, self.error_code = budget, infra_calls, error_code

    def complete(self, call):
        for _ in range(self.infra_calls):
            self.budget.acquire()
        if self.error_code:
            self.calls.append(call)
            raise HttpError(self.error_code, "lỗi giả", self.infra_calls)
        r = super().complete(call)
        return RawResponse(r.body_text, r.usage, self.infra_calls)
