"""Kiểm check-sync trên bản sao Java mini trong thư mục tạm (không phụ thuộc working tree thật)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from evalkit import sync_check as sc

FIX = Path(__file__).resolve().parent / "fixtures" / "java_mini"
FILES = ("service/scoring/RubricConfig.java", "service/scoring/QuoteValidator.java")
ALL = FILES + (sc.PROMPT_BUILDER,)


class SyncCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        shutil.copytree(FIX, self.repo)
        self.pin = self.tmp / "SOURCE_PIN.md"
        self.msgs = []

    def java(self, rel):
        return self.repo / sc.JAVA_BASE / rel

    def check(self, files=FILES):
        return sc.run_check(self.repo, self.pin, files, out=self.msgs.append)

    def test_write_pin_creates_file_with_hashes_and_versions(self):
        sc.write_pin(self.repo, self.pin, FILES)
        text = self.pin.read_text(encoding="utf-8")
        self.assertIn("- PROMPT_VERSION: prompt-v3", text)
        self.assertIn("- RUBRIC_VERSION: rubric-v1.0", text)
        for f in FILES:
            self.assertIn(f"- `{f}`: {sc.file_hash(self.java(f))}", text)
        self.assertEqual(sc.read_pin(self.pin)["files"], {f: sc.file_hash(self.java(f)) for f in FILES})

    def test_match_exits_0(self):
        sc.write_pin(self.repo, self.pin, FILES)
        self.assertEqual(self.check(), 0)

    def test_one_char_change_exits_3_and_names_file(self):
        sc.write_pin(self.repo, self.pin, FILES)
        p = self.java(FILES[0])
        p.write_bytes(p.read_bytes().replace(b"int a = 1", b"int a = 2"))
        self.assertEqual(self.check(), 3)
        joined = "\n".join(self.msgs)
        self.assertIn(FILES[0], joined)
        self.assertNotIn(FILES[1], joined)
        self.assertIn("không tự đổi theo Java", joined)

    def test_missing_java_file_is_clear_error(self):
        sc.write_pin(self.repo, self.pin, FILES)
        self.java(FILES[1]).unlink()
        self.assertEqual(self.check(), 2)
        self.assertIn("thiếu file Java nguồn", self.msgs[0])
        self.assertIn("QuoteValidator.java", self.msgs[0])

    def test_missing_pin_is_error_and_check_never_writes_it(self):
        self.assertEqual(self.check(), 2)
        self.assertFalse(self.pin.exists())

    def test_check_does_not_overwrite_pin_on_drift(self):
        sc.write_pin(self.repo, self.pin, FILES)
        before = self.pin.read_bytes()
        p = self.java(FILES[0])
        p.write_bytes(p.read_bytes() + b"// x\n")
        self.assertEqual(self.check(), 3)
        self.assertEqual(self.pin.read_bytes(), before)

    def test_crlf_vs_lf_does_not_drift(self):
        sc.write_pin(self.repo, self.pin, FILES)
        for f in FILES:
            p = self.java(f)
            p.write_bytes(p.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.check(), 0)

    def test_version_drift_exits_3(self):
        sc.write_pin(self.repo, self.pin, FILES)
        text = self.pin.read_text(encoding="utf-8").replace("prompt-v3", "prompt-v2")
        self.pin.write_text(text, encoding="utf-8")
        self.assertEqual(self.check(), 3)
        self.assertIn("PROMPT_VERSION lệch", "\n".join(self.msgs))

    def test_prompt_hash_drift_exits_3(self):
        sc.write_pin(self.repo, self.pin, FILES)
        text = self.pin.read_text(encoding="utf-8")
        old = sc.read_pin(self.pin)["SYSTEM_PROMPT_SHA256"]
        self.pin.write_text(text.replace(old, "0" * 64), encoding="utf-8")
        self.assertEqual(self.check(), 3)
        self.assertIn("SYSTEM_PROMPT_SHA256 lệch", "\n".join(self.msgs))

    def test_extract_simulates_text_block(self):
        text = self.java(sc.PROMPT_BUILDER).read_text(encoding="utf-8")
        got = sc.extract_java_system_prompt(text, "rubric-vX")
        self.assertEqual(got, 'Dong mot rubric-vX\n  Thut them "q"\nghep tiep\n\nXuong\n\nHet.')

    def test_extract_crlf_same_as_lf(self):
        text = self.java(sc.PROMPT_BUILDER).read_text(encoding="utf-8")
        self.assertEqual(sc.extract_java_system_prompt(text.replace("\n", "\r\n")),
                         sc.extract_java_system_prompt(text))

    def test_java_prompt_differing_from_python_exits_3(self):
        sc.write_pin(self.repo, self.pin, ALL)
        self.assertEqual(self.check(ALL), 3)
        self.assertIn("khác bản Python", "\n".join(self.msgs))

    def test_extract_returns_none_without_declaration(self):
        self.assertIsNone(sc.extract_java_system_prompt("class A {}"))


if __name__ == "__main__":
    unittest.main()
