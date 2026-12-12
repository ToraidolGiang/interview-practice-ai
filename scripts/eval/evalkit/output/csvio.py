"""Ghi/đọc CSV UTF-8 có BOM (Excel đọc được tiếng Việt), chống CSV injection, che khóa (AC-35)."""

import csv
from pathlib import Path
from typing import Iterable, List, Sequence

from evalkit.secrets import redact

ENCODING = "utf-8-sig"
_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
SAFE_PREFIX = "'"


def safe_cell(value, secrets: Iterable[str] = ()) -> str:
    """Ô văn bản bắt đầu bằng = + - @ (hoặc tab/CR) được thêm tiền tố ' để Excel không chạy công thức."""
    if value is None:
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)  # số thật (kể cả âm) không phải văn bản do người dùng cung cấp
    text = redact(str(value), list(secrets))
    if text.startswith(_DANGEROUS_PREFIXES):
        return SAFE_PREFIX + text
    return text


def write_csv(path, header: Sequence[str], rows: Iterable[Sequence], secrets: Iterable[str] = ()) -> Path:
    """Ghi CSV utf-8-sig; mọi ô qua safe_cell. Tạo thư mục cha nếu thiếu."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    secrets = list(secrets)
    with open(path, "w", encoding=ENCODING, newline="") as f:
        w = csv.writer(f)
        w.writerow([safe_cell(h, secrets) for h in header])
        for row in rows:
            w.writerow([safe_cell(c, secrets) for c in row])
    return path


def read_csv(path) -> List[List[str]]:
    """Đọc CSV utf-8-sig thành danh sách dòng (dòng đầu là tiêu đề). Không bỏ tiền tố ' đã thêm."""
    with open(path, encoding=ENCODING, newline="") as f:
        return [row for row in csv.reader(f)]
