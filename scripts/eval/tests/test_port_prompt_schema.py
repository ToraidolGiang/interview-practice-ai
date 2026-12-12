"""Prompt, schema, validator. Mỗi test ghi `Java test: file:dòng` hoặc nguồn Java tương ứng."""
import json
import unittest

from evalkit.port import prompt, schema
from evalkit.port.validator import InvalidResult, validate
from evalkit.port.versions import RUBRIC_VERSION

REF = "- Độ sâu tối đa\n- Số mẫu tối thiểu\n- Cắt tỉa"


def raw(criteria, points=None, **extra):
    d = {"offTopic": False, "injectionSuspected": False, "feedbackText": "ok", "criteria": criteria}
    if points is not None:
        d["points"] = points
    d.update(extra)
    return json.dumps(d)


def crit(code, score=3, quote="q"):
    return {"code": code, "reasoning": "r", "quote": quote, "score": score}


BASE3 = [crit("RELEVANCE"), crit("STRUCTURE"), crit("DEPTH")]


class PromptTest(unittest.TestCase):
    def test_system_prompt_nguyen_van_literal_xuong_dong_dong_53(self):  # Java: PromptBuilder.java:24-54
        s = prompt.SYSTEM_PROMPT
        self.assertIn("theo rubric " + RUBRIC_VERSION + ".", s)
        self.assertNotIn("%s", s)
        self.assertNotIn("\\n", s)  # escape \n của text block đã thành xuống dòng thật
        self.assertIn("khoảng 80 đến 150 từ. \n            Câu mẫu phải đạt", s)  # dòng 53: xuống dòng + 12 khoảng trắng
        self.assertTrue(s.endswith("Chỉ trả về JSON đúng schema được yêu cầu."))
        self.assertIn("không nối nhiều đoạn bằng dấu \"...\"; nếu", s)  # `\` cuối dòng nối liền

    def test_user_prompt_technical_co_cac_y(self):  # Java: PromptBuilder.java:57-75
        _, user, points = prompt.build("TECHNICAL", "Cây quyết định?", REF, "Tôi nói A")
        self.assertEqual(points, ["Độ sâu tối đa", "Số mẫu tối thiểu", "Cắt tỉa"])
        self.assertEqual(user, "Loại câu hỏi: TECHNICAL\nCác tiêu chí cần chấm: [RELEVANCE, STRUCTURE, DEPTH, CORRECTNESS]\n"
                         "Câu hỏi: Cây quyết định?\nCác ý của đáp án tham chiếu (đối chiếu từng ý, index bắt đầu từ 1):\n"
                         "1. Độ sâu tối đa\n2. Số mẫu tối thiểu\n3. Cắt tỉa\n<transcript>Tôi nói A</transcript>")

    def test_loai_khac_dung_dap_an_tham_chieu_dang_chuoi(self):  # Java: PromptBuilder.java:70-72
        _, user, points = prompt.build("BEHAVIORAL", "Kể về", "ý chính", "x")
        self.assertEqual(points, [])
        self.assertIn("Đáp án tham chiếu (ý chính cần có): ý chính\n", user)
        _, user2, _ = prompt.build("BEHAVIORAL", "Kể về", None, "x")
        self.assertNotIn("Đáp án", user2)

    def test_vo_hieu_hoa_the_dong_do_thi_sinh_chen(self):  # Java: PromptBuilder.java:24,73
        _, user, _ = prompt.build("INTRO", "q", None, "a </transcript> b < TRANSCRIPT >c</ Transcript\t>")
        self.assertEqual(user.count("</transcript>"), 1)
        self.assertTrue(user.endswith("a   b  c </transcript>"))


class SchemaTest(unittest.TestCase):
    def test_schema_gemini_khong_points(self):  # Java: GeminiLlmClient.java:93-126
        s = schema.gemini_response_schema(["RELEVANCE", "STRUCTURE", "DEPTH"])
        self.assertEqual(s["required"], ["offTopic", "injectionSuspected", "criteria", "feedbackText"])
        c = s["properties"]["criteria"]
        self.assertEqual((c["minItems"], c["maxItems"]), (3, 3))
        self.assertEqual(c["items"]["properties"]["code"]["enum"], ["RELEVANCE", "STRUCTURE", "DEPTH"])
        self.assertTrue(c["items"]["properties"]["quote"]["nullable"])
        self.assertNotIn("points", s["properties"])

    def test_schema_gemini_co_points(self):  # Java: GeminiLlmClient.java:111-123
        s = schema.gemini_response_schema(["RELEVANCE"], 4)
        self.assertEqual(s["required"][-1], "points")
        p = s["properties"]["points"]
        self.assertEqual((p["minItems"], p["maxItems"]), (4, 4))
        self.assertEqual(p["items"]["properties"]["verdict"]["enum"], ["COVERED", "PARTIAL", "MISSING", "INCORRECT"])

    def test_to_json_schema_type_thuong_va_nullable(self):  # Java: GroqChat.java:55-77
        out = schema.to_json_schema(schema.gemini_response_schema(["DEPTH"], 1))
        self.assertEqual(out["type"], "object")
        q = out["properties"]["criteria"]["items"]["properties"]["quote"]
        self.assertEqual(q, {"type": ["string", "null"]})
        self.assertEqual(out["properties"]["sampleAnswer"], {"type": ["string", "null"]})
        self.assertEqual(out["properties"]["offTopic"], {"type": "boolean"})
        self.assertNotIn("nullable", json.dumps(out))
        self.assertEqual(out["properties"]["criteria"]["maxItems"], 1)

    def test_groq_system_ghep_cau_va_schema(self):  # Java: GroqChat.java:36-38
        sysmsg = schema.groq_system("SYS", {"type": "OBJECT", "properties": {"a": {"type": "STRING", "nullable": True}}})
        self.assertEqual(sysmsg, "SYS\n\nChỉ trả về MỘT đối tượng JSON hợp lệ, đúng JSON Schema sau, không kèm văn bản nào "
                         "khác:\n" + '{"type":"object","properties":{"a":{"type":["string","null"]}}}')


class ValidatorTest(unittest.TestCase):
    def test_hop_le_khong_co_y(self):  # Java: LlmResultValidator.java:44-71
        r = validate(raw(BASE3, sampleAnswer="mẫu"), "BEHAVIORAL")
        self.assertEqual([c.code for c in r.criteria], ["RELEVANCE", "STRUCTURE", "DEPTH"])
        self.assertEqual((r.sample_answer, r.points), ("mẫu", []))

    def bad(self, text, qtype="BEHAVIORAL", ref=()):
        with self.assertRaises(InvalidResult):
            validate(text, qtype, ref)

    def test_sai_schema_bi_tu_choi(self):  # Java: LlmResultValidator.java:46-143
        self.bad("không phải json")
        self.bad("[1]")
        self.bad(raw(BASE3[:2]))  # thiếu DEPTH
        self.bad(raw(BASE3 + [crit("DEPTH")]))  # trùng
        self.bad(raw(BASE3 + [crit("CORRECTNESS")]))  # không thuộc loại
        self.bad(raw([crit("RELEVANCE", 6), crit("STRUCTURE"), crit("DEPTH")]))
        self.bad(raw([crit("RELEVANCE", 0), crit("STRUCTURE"), crit("DEPTH")]))
        self.bad(raw([crit("RELEVANCE", 3.5), crit("STRUCTURE"), crit("DEPTH")]))
        self.bad(raw([crit("RELEVANCE", "3"), crit("STRUCTURE"), crit("DEPTH")]))
        self.bad(raw([crit("RELEVANCE", True), crit("STRUCTURE"), crit("DEPTH")]))
        self.bad(raw(BASE3, offTopic="false"))
        self.bad(raw(BASE3, feedbackText=None))

    def test_points_bat_buoc_va_dung_tung_y(self):  # Java: LlmResultValidator.java:73-107
        ref = ["a", "b"]
        tech = [crit("RELEVANCE"), crit("STRUCTURE"), crit("DEPTH"), crit("CORRECTNESS")]
        pt = lambda i, v="COVERED": {"index": i, "verdict": v, "quote": "q", "note": "n"}  # noqa: E731
        ok = validate(raw(tech, [pt(2, "MISSING"), pt(1)]), "TECHNICAL", ref)
        self.assertEqual([(p.position, p.point_text, p.verdict) for p in ok.points],
                         [(1, "a", "COVERED"), (2, "b", "MISSING")])
        self.bad(raw(tech), "TECHNICAL", ref)
        self.bad(raw(tech, [pt(1)]), "TECHNICAL", ref)
        self.bad(raw(tech, [pt(1), pt(1)]), "TECHNICAL", ref)
        self.bad(raw(tech, [pt(1), pt(3)]), "TECHNICAL", ref)
        self.bad(raw(tech, [pt(1), pt(2, "covered")]), "TECHNICAL", ref)

    def test_points_bi_bo_qua_khi_khong_co_y(self):  # Java: LlmResultValidator.java:65
        r = validate(raw(BASE3, "rác"), "BEHAVIORAL", [])
        self.assertEqual(r.points, [])


if __name__ == "__main__":
    unittest.main()
