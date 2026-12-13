import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from evalkit import cache as cache_mod
from evalkit.cache import Cache, make_key, system_sha256
from evalkit.providers.base import CallSpec

SPEC = CallSpec("fake", "m", "grade", "SYS", "USER", {"a": 1}, 0.2, 1, 0)


def put(c, spec=SPEC, body="{}", sid="s1"):
    key = make_key(spec, "pv", "rv")
    return key, c.put(key, spec, sid, "pv", "rv", body, {"in": 1, "out": 2}, 1)


class KeyTest(unittest.TestCase):
    def test_key_changes_with_every_component(self):
        base = make_key(SPEC, "pv", "rv")
        self.assertEqual(base, make_key(SPEC, "pv", "rv"))
        for kw in [dict(provider="x"), dict(model="x"), dict(kind="check"), dict(system="x"), dict(user="x"),
                   dict(schema={"b": 2}), dict(temperature=0.1), dict(attempt=2), dict(repeat=1)]:
            d = dict(SPEC.__dict__, **kw)
            self.assertNotEqual(base, make_key(CallSpec(**d), "pv", "rv"), kw)
        self.assertNotEqual(base, make_key(SPEC, "pv2", "rv"))
        self.assertNotEqual(base, make_key(SPEC, "pv", "rv2"))


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "out"
        self.addCleanup(self.tmp.cleanup)

    def test_row_format_has_versions_and_system_hash_and_persists(self):
        c = Cache(self.out, "fake")
        key, _ = put(c)
        line = json.loads((self.out / "cache" / "fake.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(set(line), {"key", "sample_id", "provider", "model", "kind", "prompt_version",
                                     "rubric_version", "system_sha256", "attempt", "repeat", "http_calls",
                                     "usage", "response_body", "ts"})
        self.assertEqual(line["system_sha256"], system_sha256("SYS"))
        self.assertEqual((line["prompt_version"], line["rubric_version"]), ("pv", "rv"))
        self.assertEqual(Cache(self.out, "fake").get(key)["response_body"], "{}")

    def test_ensure_cache_ignored_called_before_first_write(self):
        seen = []

        def fake_ensure(out):
            seen.append((Path(out) / "cache" / "fake.jsonl").exists())

        with mock.patch.object(cache_mod.safety, "ensure_cache_ignored", fake_ensure):
            c = Cache(self.out, "fake")
            self.assertEqual(seen, [])
            put(c)
            put(c, body="2")
        self.assertEqual(seen, [False])

    def test_gitignore_created(self):
        put(Cache(self.out, "fake"))
        self.assertIn("cache/", (self.out / ".gitignore").read_text(encoding="utf-8"))

    def test_corrupt_last_line_skipped_and_next_append_not_glued(self):
        c = Cache(self.out, "fake")
        key, _ = put(c)
        p = self.out / "cache" / "fake.jsonl"
        with open(p, "ab") as f:
            f.write(b'{"key": "abc", "response_bo')  # crash giữa chừng, không có \n
        c2 = Cache(self.out, "fake")
        self.assertEqual(c2.skipped_lines, 1)
        self.assertIsNotNone(c2.get(key))
        spec2 = CallSpec(**dict(SPEC.__dict__, attempt=2))
        key2, _ = put(c2, spec2)
        c3 = Cache(self.out, "fake")
        self.assertIsNotNone(c3.get(key))
        self.assertIsNotNone(c3.get(key2))

    def test_secret_redacted_in_written_line(self):
        c = Cache(self.out, "fake", ["SECRET-XYZ"])
        put(c, body="echo SECRET-XYZ")
        self.assertNotIn("SECRET-XYZ", (self.out / "cache" / "fake.jsonl").read_text(encoding="utf-8"))

    def test_refresh_skips_lookup_until_written_in_session(self):
        c = Cache(self.out, "fake")
        key, _ = put(c)
        c2 = Cache(self.out, "fake")
        self.assertIsNone(c2.get(key, refresh=True))
        put(c2, body="new")
        self.assertEqual(c2.get(key, refresh=True)["response_body"], "new")

    def test_provider_name_cannot_escape_out_dir(self):
        with self.assertRaises(ValueError):
            Cache(self.out, "../evil")


if __name__ == "__main__":
    unittest.main()
