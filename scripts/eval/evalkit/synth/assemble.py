"""Ghép transcript tổng hợp từ các ý gốc (D5). Chỉ chuỗi/JSON, không gọi mạng."""
import json
import random
from pathlib import Path

# Mẫu câu nối cố định (D5; Giang có thể sửa tại đây hoặc viết đè bằng file override).
# Mỗi ý được chèn NGUYÊN VĂN để các chuỗi `original` trong swaps.json còn khớp.
CONNECTORS = (
    "Đầu tiên",
    "Tiếp theo",
    "Ngoài ra",
    "Bên cạnh đó",
    "Cuối cùng",
    "Thêm nữa",
    "Một điểm nữa",
    "Em xin bổ sung",
    "Về phần tiếp theo",
    "Sau cùng",
)


def load_override(path):
    """Đọc override.json `{question_id: {point_index: text}}` (point_index tính từ 0). Không có đường dẫn/tệp -> {}."""
    if path is None or not Path(path).is_file():
        return {}
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {qid: {int(i): text for i, text in items.items()} for qid, items in raw.items()}


def _connectors(question_id, seed):
    """Xoay vòng danh sách mẫu câu theo (seed, question_id): tất định, mỗi câu hỏi một kiểu mở đầu."""
    offset = random.Random(f"{seed}:{question_id}").randrange(len(CONNECTORS))
    return CONNECTORS[offset:] + CONNECTORS[:offset]


def point_sentence(question_id, index, point, override=None, seed=0):
    """Câu nói cho ý `index`: override thắng; nếu không thì mẫu ghép + ý gốc nguyên văn."""
    custom = (override or {}).get(question_id, {}).get(index)
    if custom is not None:
        return custom
    connector = _connectors(question_id, seed)[index % len(CONNECTORS)]
    return f"{connector}, {point}."


def assemble(question_id, points, override=None, seed=0, skip=()):
    """Ghép transcript; `skip` là tập chỉ số ý bị bỏ (biến thể 'bỏ ý k')."""
    return " ".join(
        point_sentence(question_id, i, p, override, seed) for i, p in enumerate(points) if i not in skip
    )
