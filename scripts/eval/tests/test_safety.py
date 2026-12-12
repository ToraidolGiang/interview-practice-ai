import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from evalkit.safety import ensure_cache_ignored, resolve_inside, setup_utf8_console


class EnsureCacheIgnoredTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_creates_gitignore_with_cache_and_state(self):
        gi = ensure_cache_ignored(self.tmp / "eval")
        lines = gi.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines, ["cache/", "state.json"])

    def test_idempotent(self):
        out = self.tmp / "eval"
        ensure_cache_ignored(out)
        first = (out / ".gitignore").read_bytes()
        ensure_cache_ignored(out)
        self.assertEqual((out / ".gitignore").read_bytes(), first)

    def test_keeps_existing_lines_and_appends_missing(self):
        out = self.tmp / "eval"
        out.mkdir()
        (out / ".gitignore").write_text("cache/\nfoo\n", encoding="utf-8")
        ensure_cache_ignored(out)
        self.assertEqual((out / ".gitignore").read_text(encoding="utf-8").splitlines(),
                         ["cache/", "foo", "state.json"])

    def test_raises_when_unwritable(self):
        blocker = self.tmp / "file"
        blocker.write_text("x")
        with self.assertRaises(OSError):
            ensure_cache_ignored(blocker / "sub")

    def test_git_check_ignore_when_git_available(self):
        if shutil.which("git") is None:
            self.skipTest("không có git")
        out = self.tmp / "eval"
        subprocess.run(["git", "init", "-q", str(self.tmp)], check=True)
        ensure_cache_ignored(out)
        r = subprocess.run(["git", "-C", str(self.tmp), "check-ignore", "eval/cache/x.jsonl"],
                           capture_output=True)
        self.assertEqual(r.returncode, 0)


class PathAndConsoleTest(unittest.TestCase):
    def test_resolve_inside_rejects_traversal(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        with self.assertRaises(ValueError):
            resolve_inside(base, "..", "x")
        self.assertTrue(str(resolve_inside(base, "cache", "a.jsonl")).startswith(str(base.resolve())))

    def test_setup_utf8_console_reconfigures_streams(self):
        import sys
        old = sys.stdout
        buf = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        sys.stdout = buf
        try:
            setup_utf8_console()
            self.assertEqual(buf.encoding.lower().replace("-", ""), "utf8")
        finally:
            sys.stdout = old


if __name__ == "__main__":
    unittest.main()
