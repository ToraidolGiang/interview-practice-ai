"""An toàn đầu ra: ignore cache (R-I1), console UTF-8 (AC-35), đường dẫn trong out_dir."""

import sys
from pathlib import Path

IGNORE_LINES = ["cache/", "state.json"]


def ensure_cache_ignored(out_dir) -> Path:
    """Tạo/bổ sung out_dir/.gitignore chứa cache/ và state.json; idempotent.
    Ném OSError nếu không ghi được (runner phải thoát lỗi)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    gi = out / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    missing = [l for l in IGNORE_LINES if l not in (e.strip() for e in existing)]
    if missing or not gi.exists():
        gi.write_text("\n".join(existing + missing) + "\n", encoding="utf-8", newline="\n")
    return gi


def setup_utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf:
            reconf(encoding="utf-8", errors="replace")


def resolve_inside(out_dir, *parts) -> Path:
    """Chuẩn hóa đường dẫn và từ chối thoát khỏi out_dir (path traversal)."""
    base = Path(out_dir).resolve()
    target = base.joinpath(*parts).resolve()
    if target != base and base not in target.parents:
        raise ValueError("đường dẫn nằm ngoài thư mục đầu ra")
    return target
