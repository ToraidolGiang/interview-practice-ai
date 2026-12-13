"""Schema đầu ra và cách Groq ghép schema vào system prompt (port GeminiLlmClient + GroqChat). Thuần."""
import json

VERDICTS = ["COVERED", "PARTIAL", "MISSING", "INCORRECT"]  # Java: ScorePoint.java:29 (thứ tự enum Verdict)


def gemini_response_schema(codes, point_count=0):
    """Java: GeminiLlmClient.java:93-126 (responseSchema). codes: danh sách mã tiêu chí của loại câu hỏi.

    point_count > 0 thì thêm mảng points đúng point_count phần tử (Java: :111-123).
    """
    codes = list(codes)
    criterion = {  # Java: :99-106
        "type": "OBJECT",
        "properties": {
            "code": {"type": "STRING", "enum": codes},
            "reasoning": {"type": "STRING"},
            "quote": {"type": "STRING", "nullable": True},
            "score": {"type": "INTEGER"},
        },
        "required": ["code", "reasoning", "quote", "score"],
    }
    properties = {  # Java: :107-114
        "questionType": {"type": "STRING"},
        "offTopic": {"type": "BOOLEAN"},
        "injectionSuspected": {"type": "BOOLEAN"},
        "criteria": {"type": "ARRAY", "items": criterion, "minItems": len(codes), "maxItems": len(codes)},
        "feedbackText": {"type": "STRING"},
        "sampleAnswer": {"type": "STRING", "nullable": True},
    }
    required = ["offTopic", "injectionSuspected", "criteria", "feedbackText"]  # Java: :115
    if point_count > 0:  # Java: :116-123
        point = {
            "type": "OBJECT",
            "properties": {
                "index": {"type": "INTEGER"},
                "verdict": {"type": "STRING", "enum": list(VERDICTS)},
                "quote": {"type": "STRING", "nullable": True},
                "note": {"type": "STRING"},
            },
            "required": ["index", "verdict", "quote", "note"],
        }
        properties["points"] = {"type": "ARRAY", "items": point, "minItems": point_count, "maxItems": point_count}
        required.append("points")
    return {"type": "OBJECT", "properties": properties, "required": required}  # Java: :125


def to_json_schema(node):
    """Java: GroqChat.java:55-77 (toJsonSchema). Type viết thường; nullable -> [type, 'null']; bỏ khóa nullable."""
    if isinstance(node, dict):
        nullable = node.get("nullable") is True  # Java: :59 (Boolean.TRUE.equals)
        out = {}
        for key, value in node.items():
            if key == "nullable":  # Java: :61-63
                continue
            if key == "type" and isinstance(value, str):  # Java: :64-66
                lower = value.lower()
                out["type"] = [lower, "null"] if nullable else lower
            else:
                out[key] = to_json_schema(value)
        return out
    if isinstance(node, list):  # Java: :71-73
        return [to_json_schema(x) for x in node]
    return node


# Java: GroqChat.java:37-38
_GROQ_SUFFIX_HEAD = "\n\nChỉ trả về MỘT đối tượng JSON hợp lệ, đúng JSON Schema sau, không kèm văn bản nào khác:\n"


def groq_system(system_prompt, gemini_schema):
    """Java: GroqChat.java:36-38. Schema JSON gọn (như Jackson), giữ nguyên Unicode, giữ thứ tự khóa."""
    schema_text = json.dumps(to_json_schema(gemini_schema), ensure_ascii=False, separators=(",", ":"))
    return system_prompt + _GROQ_SUFFIX_HEAD + schema_text
