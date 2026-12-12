import json
import tempfile
import unittest
from pathlib import Path

from evalkit.cache import Cache, system_sha256
from evalkit.pipeline import SampleGrader
from evalkit.providers.fake import FakeProvider
from evalkit.providers.http import HttpError

from tests.support_t5 import CHECK_EMPTY, MODELS, grade_body, router, sample


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def grader(self, provider, **kw):
        return SampleGrader("fake", provider, MODELS, Cache(self.out, "fake"), **kw)

    def test_ok_points_index_from_one_and_total(self):
        p = FakeProvider(router())
        r = self.grader(p).grade(sample())
        self.assertEqual(r["status"], "OK")
        self.assertEqual([x["index"] for x in r["points"]], [1, 2])
        self.assertEqual(r["correctness"], 5)
        self.assertEqual(r["attempts"], 1)
        self.assertIsNotNone(r["total"])
        self.assertEqual([c.kind for c in p.calls], ["grade", "check"])

    def test_cache_hit_makes_no_call(self):
        p = FakeProvider(router())
        r1 = self.grader(p).grade(sample())
        n = len(p.calls)
        r2 = self.grader(p).grade(sample())
        self.assertEqual(len(p.calls), n)
        self.assertEqual(r1, r2)

    def test_invalid_retried_exactly_once_with_distinct_keys(self):
        p = FakeProvider(router(grade="khong phai json"))
        r = self.grader(p).grade(sample())
        self.assertEqual(r["status"], "INVALID")
        self.assertEqual(r["attempts"], 2)
        grades = [c for c in p.calls if c.kind == "grade"]
        self.assertEqual([c.attempt for c in grades], [1, 2])
        rows = [json.loads(l) for l in (self.out / "cache" / "fake.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len({x["key"] for x in rows}), 2)

    def test_second_attempt_can_succeed(self):
        p = FakeProvider(router(grade=["bad", grade_body()]))
        r = self.grader(p).grade(sample())
        self.assertEqual((r["status"], r["attempts"]), ("OK", 2))

    def test_http_error_is_error_status_not_cached_and_not_retried(self):
        class Boom:
            calls = 0

            def complete(self, call):
                Boom.calls += 1
                raise HttpError("HTTP_429", "x", 4)

        r = self.grader(Boom()).grade(sample())
        self.assertEqual(r["status"], "ERROR_HTTP_429")
        self.assertEqual(Boom.calls, 1)
        self.assertFalse((self.out / "cache" / "fake.jsonl").exists())

    def test_check_failure_does_not_break_sample(self):
        for check in ["not json", '{"errors": 5}']:
            r = self.grader(FakeProvider(router(check=check))).grade(sample("c" + str(len(check))))
            self.assertEqual(r["status"], "OK")
            self.assertEqual(r["errors"], [])
            self.assertTrue(r["checkFailed"])

    def test_check_http_error_sets_flag(self):
        base = router()

        class P:
            def complete(self, call):
                if call.kind == "check":
                    raise HttpError("TIMEOUT", "t", 4)
                return FakeProvider(base).complete(call)

        r = self.grader(P()).grade(sample())
        self.assertEqual((r["status"], r["checkFailed"]), ("OK", True))

    def test_check_error_with_supported_quote_penalizes_correctness(self):
        err = json.dumps({"errors": [{"quote": "Độ sâu tối đa của cây quyết định", "explanation": "e"}]})
        r = self.grader(FakeProvider(router(check=err))).grade(sample())
        self.assertEqual(len(r["errors"]), 1)
        self.assertEqual(r["errors"][0]["index"], 1)
        self.assertLess(r["correctness"], 5)

    def test_check_not_called_for_non_technical_or_no_reference(self):
        for s in (sample("a", "BEHAVIORAL"), sample("b", "TECHNICAL", ref=None)):
            p = FakeProvider(router(grade=grade_body(points=0)))
            if s["question_type"] == "BEHAVIORAL":
                body = json.loads(grade_body(0))
                body["criteria"] = body["criteria"][:3]
                p = FakeProvider(router(grade=json.dumps(body, ensure_ascii=False)))
            self.grader(p).grade(s)
            self.assertEqual([c.kind for c in p.calls], ["grade"], s["id"])

    def test_cache_rows_carry_versions_and_system_hash(self):
        p = FakeProvider(router())
        self.grader(p).grade(sample())
        rows = [json.loads(l) for l in (self.out / "cache" / "fake.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({x["kind"] for x in rows}, {"grade", "check"})
        for x in rows:
            self.assertTrue(x["prompt_version"] and x["rubric_version"])
            sys_prompt = next(c.system for c in p.calls if c.kind == x["kind"])
            self.assertEqual(x["system_sha256"], system_sha256(sys_prompt))

    def test_repeat_uses_different_cache_key(self):
        p = FakeProvider(router())
        self.grader(p, repeat=0).grade(sample())
        n = len(p.calls)
        self.grader(p, repeat=1).grade(sample())
        self.assertEqual(len(p.calls), 2 * n)


if __name__ == "__main__":
    unittest.main()
