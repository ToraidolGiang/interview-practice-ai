"""Kiểm trích dẫn có nằm trong transcript (port QuoteValidator.java)."""
import re
import unicodedata
from dataclasses import dataclass, replace
from typing import List, Optional

# Java: QuoteValidator.java:23
MIN_SCORE_REQUIRING_QUOTE = 3
# Java: QuoteValidator.java:25
DOWNGRADED_SCORE = 2
# Java: QuoteValidator.java:28
MIN_FRAGMENT_WORDS = 3

# Java: QuoteValidator.java:31 (\.{2,}|…)
_ELLIPSIS = re.compile("\\.{2,}|\u2026")


@dataclass(frozen=True)
class CriterionScore:
    """Java: CriterionScore (code, score, reasoning, quote, quoteInvalid); dùng tại QuoteValidator.java:59."""
    code: str
    score: int
    reasoning: Optional[str] = None
    quote: Optional[str] = None
    quote_invalid: bool = False


@dataclass(frozen=True)
class Checked:
    """Java: QuoteValidator.Checked, QuoteValidator.java:40-51."""
    criteria: List[CriterionScore]
    invalid_count: int

    def more_than_half_invalid(self):
        """Java: QuoteValidator.java:43-45 (đúng một nửa thì chưa tính)."""
        return self.invalid_count * 2 > len(self.criteria)


def normalize(text):
    """Java: QuoteValidator.java:100-106. NFC rồi lower, mọi ký tự không thuộc category L*/N* thành một khoảng trắng.

    Java dùng regex [^\\p{L}\\p{N}]+ ; Python không có \\p nên xét unicodedata.category theo từng code point.
    """
    if text is None:
        return ""
    nfc = unicodedata.normalize("NFC", text).lower()
    out = []
    in_gap = False
    for ch in nfc:
        if unicodedata.category(ch)[0] in ("L", "N"):
            out.append(ch)
            in_gap = False
        elif not in_gap:
            out.append(" ")
            in_gap = True
    return "".join(out).strip(" ")


def _word_count(normalized):
    """Java: QuoteValidator.java:96-98."""
    return len(normalized.split(" "))


def _is_valid(quote, normalized_transcript):
    """Java: QuoteValidator.java:74-94. Quote rỗng sau chuẩn hóa không phải bằng chứng; hợp lệ khi quá nửa mảnh khớp."""
    if quote is None:
        return False
    fragments = []
    for part in _ELLIPSIS.split(quote):
        n = normalize(part)
        if n:
            fragments.append(n)
    if not fragments:
        return False
    counted = [f for f in fragments if _word_count(f) >= MIN_FRAGMENT_WORDS]
    if not counted:
        counted = fragments
    valid = sum(1 for f in counted if f in normalized_transcript)
    return valid * 2 > len(counted)


def is_supported(quote, transcript):
    """Java: QuoteValidator.java:69-71."""
    return _is_valid(quote, normalize(transcript))


def check(criteria, transcript):
    """Java: QuoteValidator.java:53-66. Điểm >= 3 mà quote không hợp lệ bị hạ về 2 và gắn quote_invalid."""
    haystack = normalize(transcript)
    result = []
    invalid = 0
    for c in criteria:
        if c.score >= MIN_SCORE_REQUIRING_QUOTE and not _is_valid(c.quote, haystack):
            result.append(replace(c, score=DOWNGRADED_SCORE, quote_invalid=True))
            invalid += 1
        else:
            result.append(c)
    return Checked(result, invalid)
