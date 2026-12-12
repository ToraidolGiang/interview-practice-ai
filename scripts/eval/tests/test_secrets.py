import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock
from urllib.parse import quote

from evalkit.secrets import MissingKeysError, load_env, redact, require_keys

KEY_G = "AIza-fake/key+one=="
KEY_Q = "gsk_fake&key two"


class RedactTest(unittest.TestCase):
    def test_masks_raw_and_url_encoded(self):
        text = f"GET /x?key={quote(KEY_G, safe='')} hdr {KEY_G} Bearer {KEY_Q} {quote(KEY_Q)}"
        out = redact(text, [KEY_G, KEY_Q])
        for k in (KEY_G, KEY_Q, quote(KEY_G, safe=""), quote(KEY_Q)):
            self.assertNotIn(k, out)
        self.assertIn("***", out)

    def test_ignores_empty_secret(self):
        self.assertEqual(redact("abc", ["", None]), "abc")


class LoadEnvTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def _env(self, content):
        p = self.tmp / ".env"
        p.write_text(content, encoding="utf-8")
        return str(p)

    def test_parses_and_does_not_touch_os_environ(self):
        p = self._env("# c\nGEMINI_API_KEY=abc\nGROQ_API_KEY=\"q q\"\n")
        with mock.patch.dict(os.environ, {}, clear=True):
            env = load_env(p)
            self.assertNotIn("GEMINI_API_KEY", os.environ)
        self.assertEqual(env["GEMINI_API_KEY"], "abc")
        self.assertEqual(env["GROQ_API_KEY"], "q q")

    def test_real_environment_wins(self):
        p = self._env("GEMINI_API_KEY=fromfile\n")
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fromenv"}):
            self.assertEqual(load_env(p)["GEMINI_API_KEY"], "fromenv")

    def test_missing_file_ok_and_no_output(self):
        p = self._env("GEMINI_API_KEY=" + KEY_G + "\n")
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            load_env(p)
            load_env(str(self.tmp / "none.env"))
        self.assertNotIn(KEY_G, out.getvalue() + err.getvalue())
        self.assertEqual(out.getvalue() + err.getvalue(), "")


class RequireKeysTest(unittest.TestCase):
    def test_reports_missing_provider_by_name(self):
        with self.assertRaises(MissingKeysError) as cm:
            require_keys({"GEMINI_API_KEY": "a"}, ["gemini", "groq"])
        self.assertEqual(cm.exception.providers, ["groq"])
        self.assertIn("groq", str(cm.exception))
        self.assertNotIn("gemini", str(cm.exception))

    def test_reports_all_missing(self):
        with self.assertRaises(MissingKeysError) as cm:
            require_keys({}, ["gemini", "groq"])
        self.assertEqual(cm.exception.providers, ["gemini", "groq"])

    def test_returns_keys_when_present(self):
        self.assertEqual(require_keys({"GEMINI_API_KEY": "a", "GROQ_API_KEY": "b"}, ["gemini", "groq"]),
                         {"gemini": "a", "groq": "b"})


if __name__ == "__main__":
    unittest.main()
