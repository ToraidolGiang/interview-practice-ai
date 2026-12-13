"""Tách đáp án tham chiếu thành các ý (port ReferencePoints.java)."""
import re

# Java: ReferencePoints.java:13
MAX_POINTS = 10

# Java: ReferencePoints.java:15 (\s của Java là ASCII [ \t\n\x0B\f\r], \d là 0-9; không dùng \s/\d của Python)
_BULLET = re.compile(r"^[ \t\n\x0b\f\r]*(?:[-*•–]|[0-9]{1,2}[.)])[ \t\n\x0b\f\r]*")
# Java: ReferencePoints.java:26 (regex \R của Java)
_LINE_BREAK = re.compile("\r\n|[\n\r\x0b\x0c\x85\u2028\u2029]")

# Character.isWhitespace của Java: Zs/Zl/Zp trừ NBSP (U+00A0, U+2007, U+202F) và \t \n \x0B \f \r \x1C-\x1F
_JAVA_WS = frozenset(
    "\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f \u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006"
    "\u2008\u2009\u200a\u2028\u2029\u205f\u3000"
)


def java_strip(text):
    """Java: String.strip() (ReferencePoints.java:27), khác str.strip() ở chỗ không cắt NBSP."""
    start, end = 0, len(text)
    while start < end and text[start] in _JAVA_WS:
        start += 1
    while end > start and text[end - 1] in _JAVA_WS:
        end -= 1
    return text[start:end]


def parse(reference_answer):
    """Java: ReferencePoints.java:21-36 (parse). Mỗi dòng không rỗng là một ý, bỏ tiền tố gạch đầu dòng, tối đa 10."""
    if reference_answer is None or java_strip(reference_answer) == "":  # Java: :22 (isBlank)
        return []
    points = []
    for line in _LINE_BREAK.split(reference_answer):
        point = java_strip(_BULLET.sub("", line, count=1))
        if point:
            points.append(point)
            if len(points) == MAX_POINTS:
                break
    return points
