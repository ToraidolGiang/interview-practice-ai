"""Cache JSONL theo provider (cache/<provider>.jsonl): khóa tất định, ghi nối tiếp an toàn (AC-7, AC-14).

Không lưu header/khóa API; mọi dòng ghi ra đi qua redact. Lỗi hạ tầng không bao giờ được put vào đây.
"""

import hashlib
import json
import re
import threading
import time
from typing import Dict, Iterable, Optional

from . import safety
from .providers.base import CallSpec
from .secrets import redact


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def system_sha256(system: str) -> str:
    return _sha256(system)


def make_key(spec: CallSpec, prompt_version: str, rubric_version: str) -> str:
    """sha256 của JSON chuẩn hóa (sorted) của bộ khóa trong design 'Hợp đồng nội bộ'."""
    payload = {
        "provider": spec.provider, "model": spec.model, "kind": spec.kind,
        "system": spec.system, "user": spec.user, "schema": spec.schema,
        "temperature": spec.temperature, "prompt_version": prompt_version,
        "rubric_version": rubric_version, "attempt": spec.attempt, "repeat": spec.repeat,
    }
    return _sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


class Cache:
    def __init__(self, out_dir, provider: str, secrets: Iterable[str] = ()):
        self.out_dir = out_dir
        self.provider = provider
        self._secrets = [s for s in secrets if s]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", provider):
            raise ValueError("tên provider không hợp lệ")
        self._path = safety.resolve_inside(out_dir, "cache", provider + ".jsonl")
        self._lock = threading.Lock()
        self._index: Dict[str, dict] = {}
        self._session = set()  # khóa đã ghi trong phiên này (để --refresh không gọi lại hai lần)
        self._prepared = False
        self.skipped_lines = 0
        self._load()

    @property
    def path(self):
        return self._path

    def _load(self) -> None:
        if not self._path.exists():
            return
        with open(self._path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    self.skipped_lines += 1  # dòng cụt/hỏng (crash giữa chừng): bỏ qua
                    continue
                if isinstance(row, dict) and isinstance(row.get("key"), str) and "response_body" in row:
                    self._index[row["key"]] = row  # dòng sau đè dòng trước (refresh)
                else:
                    self.skipped_lines += 1

    def __len__(self):
        return len(self._index)

    def get(self, key: str, refresh: bool = False) -> Optional[dict]:
        with self._lock:
            if refresh and key not in self._session:
                return None
            return self._index.get(key)

    def put(self, key: str, spec: CallSpec, sample_id: str, prompt_version: str, rubric_version: str,
            response_body: str, usage: dict, http_calls: int) -> dict:
        row = {
            "key": key, "sample_id": sample_id, "provider": spec.provider, "model": spec.model,
            "kind": spec.kind, "prompt_version": prompt_version, "rubric_version": rubric_version,
            "system_sha256": system_sha256(spec.system), "attempt": spec.attempt, "repeat": spec.repeat,
            "http_calls": http_calls, "usage": usage, "response_body": response_body,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
        }
        text = redact(json.dumps(row, ensure_ascii=False), self._secrets)
        row = json.loads(text)
        with self._lock:
            self._append(text)
            self._index[key] = row
            self._session.add(key)
        return row

    def _append(self, text: str) -> None:
        if not self._prepared:
            safety.ensure_cache_ignored(self.out_dir)  # trước lần ghi đầu tiên
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._prepared = True
        with open(self._path, "ab+") as f:
            f.seek(0, 2)
            if f.tell() > 0:
                f.seek(-1, 2)
                if f.read(1) != b"\n":  # dòng cuối bị cụt: xuống dòng để không dính vào dòng mới
                    f.write(b"\n")
            f.write(text.encode("utf-8") + b"\n")
            f.flush()
