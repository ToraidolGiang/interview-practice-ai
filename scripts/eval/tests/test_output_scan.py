import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from evalkit.output import report
from tests.test_report import CFG, gen, make_env, read

FAKE = "FAKE-SECRET-KEY-123"
B, E = report.LIMITS_BEGIN, report.LIMITS_END


def scan_dir(root, secret):
    return [str(p) for p in Path(root).rglob("*") if p.is_file() and secret.encode() in p.read_bytes()]


class ForbiddenPhraseScanTest(unittest.TestCase):
    def test_affirmative_and_default_phrases_blocked(self):
        for text in ("Bộ chấm đạt chuẩn.", "Kết quả rất tốt.", "Chấm kém ở câu 3.", "độ chính xác 90%",
                     "Đúng theo chuyên gia."):
            self.assertTrue(report.find_forbidden(text), text)

    def test_word_boundary_does_not_hit_substrings(self):
        self.assertEqual(report.find_forbidden("đi kèm n và CI; chưa tốtnghiệp"), [])

    def test_config_phrases_are_merged(self):
        self.assertTrue(report.find_forbidden("có cụm riêng ở đây", ["cụm riêng"]))

    def test_negated_phrase_allowed_only_inside_limits_block(self):
        neg = 'đây không phải "đúng theo chuyên gia".'
        self.assertEqual(report.find_forbidden("\n".join([B, neg, E])), [])
        self.assertTrue(report.find_forbidden(neg))  # ngoài khối Giới hạn vẫn bị chặn
        self.assertTrue(report.find_forbidden("\n".join([B, "đây là đúng theo chuyên gia.", E])))
        self.assertTrue(report.find_forbidden("\n".join([B, neg, E, "kết quả đúng theo chuyên gia"])))

    def test_real_report_passes_scan_and_limits_mentions_phrase_negated(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_env(tmp)
            gen(env)
            text = read(env)
        self.assertEqual(report.find_forbidden(text), [])
        self.assertIn('không phải "đúng theo chuyên gia"', text)

    def test_report_blocked_and_nothing_written_on_forbidden_phrase(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_env(tmp)
            with self.assertRaises(report.ReportError):
                gen(env, cfg=replace(CFG, forbidden_phrases=["council"]))
            self.assertFalse((env["out"] / "report.md").exists())
            self.assertFalse((env["out"] / "review_list.csv").exists())


class SecretScanTest(unittest.TestCase):
    def test_generated_files_do_not_contain_fake_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = make_env(tmp)
            rows = [json.loads(l) for l in env["gold"].read_text(encoding="utf-8").splitlines()]
            rows[0]["question"] = "Câu có khóa " + FAKE
            env["gold"].write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            (env["out"] / "cache" / "gemini.jsonl").write_text(
                json.dumps({"kind": "grade", "model": "m-" + FAKE, "system_sha256": "ab"}) + "\n", encoding="utf-8")
            gen(env, secrets=[FAKE])
            generated = [p for p in env["out"].iterdir() if p.is_file() and p.name != "state.json"]
            self.assertTrue(generated)
            self.assertEqual([p for p in generated if FAKE.encode() in p.read_bytes()], [])
            # sanity: bộ quét thật sự phát hiện khi khóa lọt vào
            (env["out"] / "leak.txt").write_text(FAKE, encoding="utf-8")
            self.assertEqual(len(scan_dir(env["out"], FAKE)), 2)  # leak.txt + cache (nguồn, không phải đầu ra)


if __name__ == "__main__":
    unittest.main()
