import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from evalkit.output import report
from tests.test_report import gen, make_env, read


class DeterministicReportTest(unittest.TestCase):
    def test_two_runs_identical_except_single_timestamp_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_env(tmp)
            gen(env, now=datetime(2026, 12, 4, 10, 0, 0))
            first = {p.name: p.read_bytes() for p in env["out"].glob("*") if p.is_file()}
            gen(env, now=datetime(2027, 1, 2, 3, 4, 5))
            second = {p.name: p.read_bytes() for p in env["out"].glob("*") if p.is_file()}
        self.assertEqual(first.keys(), second.keys())
        for name in first:
            if name == "report.md":
                continue
            self.assertEqual(first[name], second[name], name)
        a, b = first["report.md"].decode("utf-8").split("\n"), second["report.md"].decode("utf-8").split("\n")
        self.assertEqual(len(a), len(b))
        diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        self.assertEqual(len(diff), 1)
        self.assertTrue(a[diff[0]].startswith(report.STAMP_PREFIX))
        self.assertEqual(a[diff[0] + 1:], [""])  # dòng thời gian là dòng nội dung cuối

    def test_report_is_utf8_with_lf_and_no_stamp_in_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_env(tmp)
            gen(env)
            raw = (env["out"] / "report.md").read_bytes()
            text = read(env)
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(text.count(report.STAMP_PREFIX), 1)
        self.assertIn("Giới hạn", text)


if __name__ == "__main__":
    unittest.main()
