"""Nạp khóa từ .env (không ghi đè os.environ), che khóa khi in (R-S1)."""

import os
from typing import Dict, Iterable, List
from urllib.parse import quote, quote_plus

PROVIDER_KEYS = {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}
MASK = "***"


class MissingKeysError(Exception):
    def __init__(self, providers: List[str]):
        self.providers = providers
        super().__init__("Thiếu khóa API cho provider: " + ", ".join(providers))


def load_env(path=".env") -> Dict[str, str]:
    """Trả dict từ tệp .env; biến môi trường thật được ưu tiên. Không in giá trị."""
    values: Dict[str, str] = {}
    try:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                values[k] = v
    except FileNotFoundError:
        pass
    for k in PROVIDER_KEYS.values():
        if os.environ.get(k):
            values[k] = os.environ[k]
    return values


def require_keys(env: Dict[str, str], providers: Iterable[str]) -> Dict[str, str]:
    """Trả {provider: khóa}; thiếu bất kỳ provider nào -> MissingKeysError nêu tên (AC-4)."""
    providers = list(providers)
    missing = [p for p in providers if not env.get(PROVIDER_KEYS[p])]
    if missing:
        raise MissingKeysError(missing)
    return {p: env[PROVIDER_KEYS[p]] for p in providers}


def redact(text, secrets: Iterable[str]) -> str:
    """Thay mọi giá trị khóa (thô và dạng URL-encode) bằng ***."""
    out = str(text)
    forms = set()
    for s in secrets:
        if not s:
            continue
        forms.update({s, quote(s, safe=""), quote_plus(s), quote(s)})
    for f in sorted(forms, key=len, reverse=True):
        out = out.replace(f, MASK)
    return out
