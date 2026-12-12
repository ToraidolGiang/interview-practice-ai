"""Chấm MỘT mẫu cho MỘT provider: prompt -> (cache|provider) -> validate -> hạ bậc quote -> CORRECTNESS -> tổng.

Logic tính điểm dùng nguyên port/ (HALF_UP). Lỗi hạ tầng (HttpError) -> ERROR_<mã>, không vào cache;
INVALID đầu thì thử lại đúng 1 lần (attempt 2, khóa cache khác). BudgetExhausted luôn lan ra ngoài.
"""

from typing import Dict

from . import ablation
from .budget import BudgetExhausted
from .cache import Cache, make_key
from .pacing import DailyQuotaExceeded
from .port import knowledge, prompt, schema, scorer
from .port.score import calculate
from .port.validator import InvalidResult, LlmResult, validate
from .port.versions import PROMPT_VERSION, RUBRIC_VERSION
from .providers.base import CallSpec
from .providers.http import HttpError

DEFAULT_TEMPERATURE = 0.2  # CallSpec.temperature mặc định cho lượt chấm (khớp providers/base.py)


class _Abort(BaseException):
    """Thoát khỏi scorer.score mà không bị `except Exception` của nó thử lại."""

    def __init__(self, error):
        self.error = error


class SampleGrader:
    def __init__(self, provider_name: str, port, models: Dict[str, str], cache: Cache,
                 repeat: int = 0, refresh: bool = False,
                 prompt_version: str = PROMPT_VERSION, rubric_version: str = RUBRIC_VERSION,
                 ablation_mode: str = ablation.DEFAULT_MODE):
        if ablation_mode not in ablation.MODES:
            raise ValueError("cấu hình ablation không hợp lệ: %r" % (ablation_mode,))
        self.ablation_mode = ablation_mode
        self.provider_name = provider_name
        self.port = port
        self.models = models
        self.cache = cache
        self.repeat = repeat
        self.refresh = refresh
        self.prompt_version = prompt_version
        self.rubric_version = rubric_version

    def _call(self, sample_id: str, spec: CallSpec) -> str:
        key = make_key(spec, self.prompt_version, self.rubric_version)
        hit = self.cache.get(key, self.refresh)
        if hit is not None:
            return hit["response_body"]
        raw = self.port.complete(spec)  # HttpError/BudgetExhausted lan ra, không ghi cache
        self.cache.put(key, spec, sample_id, self.prompt_version, self.rubric_version,
                       raw.body_text, raw.usage, raw.http_calls)
        return raw.body_text

    def _spec(self, kind, system, user, sch, temperature, attempt) -> CallSpec:
        return CallSpec(self.provider_name, self.models[kind], kind, system, user, sch,
                        temperature, attempt, self.repeat)

    def _score(self, fetch, qtype, points, transcript):
        """quote/check: luồng backend đầy đủ (scorer.score). direct/points: cùng schema và thử lại đúng 1 lần,
        nhưng bỏ bước hạ bậc quote; direct còn bỏ cả tính lại CORRECTNESS từ ý."""
        if self.ablation_mode in (ablation.QUOTE, ablation.CHECK):
            return scorer.score(fetch, qtype, points, transcript)

        def once(raw):
            parsed = validate(raw, qtype, points)
            if self.ablation_mode == ablation.DIRECT:
                return LlmResult(parsed.off_topic, parsed.injection_suspected, parsed.criteria,
                                 parsed.feedback_text, parsed.sample_answer, [])
            crit = scorer.apply_correctness(parsed.criteria, parsed.points, 0)
            return LlmResult(parsed.off_topic, parsed.injection_suspected, crit,
                             parsed.feedback_text, parsed.sample_answer, parsed.points)

        try:
            return once(fetch(1))
        except (BudgetExhausted, DailyQuotaExceeded):
            raise
        except Exception:  # như scorer.score: lượt 1 lỗi thì thử lại đúng 1 lần
            return once(fetch(2))

    def grade(self, sample: dict) -> dict:
        sid, qtype = sample["id"], sample["question_type"]
        question, transcript = sample.get("question") or "", sample.get("transcript") or ""
        system, user, points = prompt.build(qtype, question, sample.get("reference_answer"), transcript)
        sch = schema.gemini_response_schema(prompt.llm_codes(qtype), len(points))
        used = []

        def fetch(attempt):
            used.append(attempt)
            try:
                return self._call(sid, self._spec("grade", system, user, sch, DEFAULT_TEMPERATURE, attempt))
            except HttpError as e:
                raise _Abort(e)

        base = {"id": sid, "status": "OK", "criteria": [], "offTopic": False, "injectionSuspected": False,
                "points": [], "errors": [], "quoteInvalid": 0, "downgradedToTwo": 0,
                "correctness": None, "total": None, "attempts": 0, "checkFailed": False}
        try:
            result = self._score(fetch, qtype, points, transcript)
        except _Abort as a:
            return dict(base, status="ERROR_" + a.error.code, attempts=len(used))
        except InvalidResult:
            return dict(base, status="INVALID", attempts=len(used))
        except ValueError:  # JSON hỏng/kiểu sai từ LLM: validator coi là sai schema
            return dict(base, status="INVALID", attempts=len(used))

        errors, check_failed = [], False
        if self.ablation_mode == ablation.CHECK and qtype == "TECHNICAL" and points:
            try:
                body = self._call(sid, self._spec("check", knowledge.SYSTEM_PROMPT,
                                                  knowledge.user_prompt(question, points, transcript),
                                                  knowledge.response_schema(), knowledge.CHECK_TEMPERATURE, 1))
                errors = scorer.keep_supported(knowledge.parse(body), transcript)
            except (HttpError, ValueError):
                check_failed = True  # Java bỏ qua khi lỗi kiểm lỗi; mẫu vẫn hợp lệ
            if errors:
                result = scorer.penalize(result, errors)

        crit = result.criteria
        total = calculate(qtype, [(c.code, c.score) for c in crit], None, result.off_topic).total_score
        corr = next((c.score for c in crit if c.code == "CORRECTNESS"), None)
        return {
            "id": sid, "status": "OK",
            "criteria": [{"code": c.code, "score": c.score, "reasoning": c.reasoning, "quote": c.quote,
                          "quoteInvalid": c.quote_invalid} for c in crit],
            "offTopic": result.off_topic, "injectionSuspected": result.injection_suspected,
            "points": [{"index": p.position, "verdict": p.verdict, "quote": p.quote, "note": p.note,
                        "quoteInvalid": p.quote_invalid} for p in result.points],
            "errors": [{"index": e.index, "quote": e.quote, "explanation": e.explanation} for e in errors],
            "quoteInvalid": sum(1 for c in crit if c.quote_invalid),
            "downgradedToTwo": sum(1 for c in crit if c.quote_invalid),
            "correctness": corr, "total": float(total), "attempts": len(used), "checkFailed": check_failed,
        }
