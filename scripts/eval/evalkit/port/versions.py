"""Phiên bản và trọng số rubric, sao chép từ RubricConfig.java (check-sync so với nguồn Java)."""
from decimal import Decimal

# Java: RubricConfig.java:18
RUBRIC_VERSION = "rubric-v1.0"
# Java: RubricConfig.java:19
PROMPT_VERSION = "prompt-v3"
# Java: RubricConfig.java:22
DELIVERY_WEIGHT = Decimal(10)

# Java: RubricConfig.java:28-31 (thứ tự khóa = thứ tự enum Code: RELEVANCE, STRUCTURE, DEPTH, CORRECTNESS;
# CORRECTNESS chỉ có ở TECHNICAL, RubricConfig.java:43-45)
LLM_WEIGHTS = {
    "BEHAVIORAL": {"RELEVANCE": 20, "STRUCTURE": 30, "DEPTH": 40},
    "SITUATIONAL": {"RELEVANCE": 25, "STRUCTURE": 25, "DEPTH": 40},
    "TECHNICAL": {"RELEVANCE": 15, "STRUCTURE": 15, "DEPTH": 25, "CORRECTNESS": 35},
    "INTRO": {"RELEVANCE": 25, "STRUCTURE": 30, "DEPTH": 35},
}


def llm_weights(question_type):
    """Java: RubricConfig.java:50-52 (llmWeights)."""
    return LLM_WEIGHTS[question_type]
