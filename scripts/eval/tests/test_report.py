import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import cli
from evalkit.config import Config
from evalkit.output import report
from evalkit.port.versions import PROMPT_VERSION, RUBRIC_VERSION

REF = "- Ý một về cây\n- Ý hai về nút\n- Ý ba về lá"
CODES4 = ("RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS")
CODES3 = CODES4[:3]
CFG = Config(bootstrap_n=40, small_n=30)


def gold_rows():
    rows = []
    for i in range(1, 7):
        tech = i <= 4
        rows.append({"id": "G%d" % i, "split": "holdout", "rating_set": True, "question_id": "q%d" % i,
                     "question_type": "TECHNICAL" if tech else "INTRO", "question": "Câu %d" % i,
                     "reference_answer": REF if tech else None, "transcript": "Em trả lời câu %d." % i})
    return rows


def scores(i, base=3, constant=False):
    d = {c: (base if constant else 1 + (i + k) % 5) for k, c in enumerate(CODES4 if i <= 4 else CODES3)}
    return {"scores": d, "off_topic": False}


def result(i, shift=0, status="OK", verdict="COVERED"):
    codes = CODES4 if i <= 4 else CODES3
    row = {"id": "G%d" % i, "status": status, "repeat": 0, "offTopic": False, "injectionSuspected": False,
           "quoteInvalid": 0, "downgradedToTwo": 0, "errors": [], "attempts": 1,
           "criteria": [{"code": c, "score": min(5, max(1, 1 + (i + k + shift) % 5))} for k, c in enumerate(codes)],
           "points": [{"index": n, "verdict": verdict} for n in (1, 2, 3)] if i <= 4 else []}
    return row


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def make_env(tmp, constant_ref=False, error_on_groq=True, complete=False):
    tmp = Path(tmp)
    gold, labels, out = tmp / "gold.jsonl", tmp / "labels", tmp / "out"
    write_jsonl(gold, gold_rows())
    write_jsonl(labels / "nguoi_cham_1.jsonl", [dict(scores(i, constant=constant_ref), id="G%d" % i) for i in range(1, 7)])
    write_jsonl(labels / "claude_blind.jsonl", [dict(scores(i, 4), id="G%d" % i) for i in range(1, 7)])
    write_jsonl(out / "results" / "gemini.jsonl", [result(i) for i in range(1, 7)])
    groq = [result(i, shift=1 if i % 2 else 0, verdict="MISSING" if i == 2 else "COVERED") for i in range(1, 6)]
    groq.append(result(6, status="ERROR_HTTP_429" if error_on_groq else "OK"))
    write_jsonl(out / "results" / "groq.jsonl", groq)
    write_jsonl(out / "cache" / "gemini.jsonl", [{"key": "k", "kind": "grade", "model": "gem-model-x", "system_sha256": "ab" * 32,
                                                  "prompt_version": PROMPT_VERSION, "rubric_version": RUBRIC_VERSION}])
    write_jsonl(out / "cache" / "groq.jsonl", [{"key": "k2", "kind": "check", "model": "groq-model-y", "system_sha256": "cd" * 32}])
    (out / "state.json").write_text(json.dumps({"complete": complete, "reason": None if complete else "budget_exhausted",
                                               "done": 11, "remaining": 1, "http_calls": 30, "max_calls": 30}), encoding="utf-8")
    return {"gold": gold, "labels": labels, "out": out, "swaps": tmp / "swaps.json"}


def gen(env, sync_code=0, now=datetime(2026, 12, 4, 10, 0, 0), cfg=CFG, **kw):
    return report.generate(env["out"], cfg, ("gemini", "groq"), gold_path=env["gold"], labels_dir=env["labels"],
                           swaps_path=env["swaps"], sync_code=sync_code, now=now, **kw)


def read(env):
    return (env["out"] / "report.md").read_text(encoding="utf-8")


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = make_env(self.tmp.name)

    def test_header_versions_hash_models_counts_state(self):
        gen(self.env)
        text = read(self.env)
        for needle in (PROMPT_VERSION, RUBRIC_VERSION, "gem-model-x", "groq-model-y", "CHƯA HOÀN TẤT",
                       "ERROR_HTTP_429=1", "check-sync: khớp"):
            self.assertIn(needle, text)
        self.assertNotIn("CẢNH BÁO LỚN", text)

    def test_drift_puts_big_warning_before_everything(self):
        gen(self.env, sync_code=3, sync_lines=["lệch file X"])
        text = read(self.env)
        self.assertLess(text.index("CẢNH BÁO LỚN"), text.index("## Thông tin lần chạy"))
        self.assertIn("lệch file X", text)

    def test_complete_state_states_error_is_not_success(self):
        env = make_env(self.tmp.name + "/b", complete=True)
        gen(env)
        self.assertIn("không có nghĩa mọi mẫu thành công", read(env))

    def test_limits_block_has_all_mandatory_items(self):
        gen(self.env)
        text = read(self.env)
        block = text[text.index(report.LIMITS_BEGIN):text.index(report.LIMITS_END)]
        for needle in ("nguoi_cham_1", "không có độ đồng thuận người–người", "claude_blind", "không độc lập",
                       "Claude cũng là bên viết bộ gold", "không chứng minh", "không phải \"đúng theo chuyên gia\"",
                       "100/144", "36 câu TECHNICAL", "13 ý hoán đổi được", "cao ảo", "không đo reference_answer",
                       "check-sync", "băm file", "chưa xác minh", "repeat=1", "chưa đo được độ lặp lại", "người IT rà"):
            self.assertIn(needle, block)

    def test_tables_carry_n_ci_and_small_flag(self):
        gen(self.env)
        text = read(self.env)
        self.assertIn("mẫu nhỏ, không kết luận", text)
        self.assertRegex(text, r"\d\.\d{3} \[-?\d\.\d{3}; -?\d\.\d{3}\]")
        self.assertIn("| tiêu chí | thang | loại câu | n | cụm | loại |", text)
        self.assertIn("council vs nguoi_cham_1", text)

    def test_constant_labels_marked_undefined(self):
        env = make_env(self.tmp.name + "/c", constant_ref=True)
        gen(env)
        self.assertIn("không xác định", read(env))

    def test_review_summary_and_csv_written_utf8(self):
        gen(self.env)
        for name in ("review_list.csv", "review_by_question.csv", "review_by_point.csv", "review_excluded.csv",
                     "metrics_agreement.csv", "metrics_synthetic.csv"):
            raw = (self.env["out"] / name).read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), name)
            self.assertIn("review_list.csv", read(self.env))
        raw = (self.env["out"] / "report.md").read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        raw.decode("utf-8")
        self.assertEqual(sum(1 for r in (self.env["out"] / "review_excluded.csv").read_text(encoding="utf-8-sig").splitlines()), 2)

    def test_missing_results_raises_and_cli_exits_2(self):
        (self.env["out"] / "results" / "groq.jsonl").unlink()
        with self.assertRaises(report.ReportError):
            gen(self.env)
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(["report", "--out-dir", str(self.env["out"])], env={}, check_sync=lambda out=print: 0,
                            gold_path=self.env["gold"])
        self.assertEqual(code, 2)
        self.assertIn("results", e.getvalue())

    def test_cli_report_writes_and_does_not_need_keys(self):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(["report", "--out-dir", str(self.env["out"]), "--config", str(Path(self.tmp.name) / "cfg.json")],
                            env={}, check_sync=lambda out=print: 0, gold_path=self.env["gold"])
        self.assertEqual(code, 2)  # config không tồn tại -> lỗi vận hành rõ ràng
        (Path(self.tmp.name) / "cfg.json").write_text('{"bootstrap": {"n": 20}}', encoding="utf-8")
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(["report", "--out-dir", str(self.env["out"]), "--config", str(Path(self.tmp.name) / "cfg.json")],
                            env={}, check_sync=lambda out=print: 0, gold_path=self.env["gold"])
        self.assertEqual(code, 0)
        self.assertTrue((self.env["out"] / "report.md").is_file())


class SynthReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = make_env(self.tmp.name)
        self.env["swaps"].write_text(json.dumps([{"question_id": "q1", "point_index": 0, "original": "Ý một về cây",
                                                  "replacement": "Ý một sai về cây", "note": "n"}]), encoding="utf-8")

    def cli(self, argv, **kw):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
            code = cli.main(argv, env={}, check_sync=lambda out=print: 0, gold_path=self.env["gold"], **kw)
        return code, o.getvalue(), e.getvalue()

    def test_synth_writes_variants_and_counts_and_rejects_gold_dir(self):
        out = self.env["out"]
        code, so, _ = self.cli(["synth", "--out-dir", str(out), "--swaps", str(self.env["swaps"])])
        self.assertEqual(code, 0)
        self.assertIn("ý hoán đổi kiểm được 1/12", so)
        lines = (out / "synthetic" / "synthetic.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 4 * (1 + 3) + 1)
        gold_dir = Path(self.tmp.name) / "data" / "gold"
        code, _, err = self.cli(["synth", "--out-dir", str(gold_dir), "--swaps", str(self.env["swaps"])])
        self.assertEqual(code, 2)
        self.assertFalse(gold_dir.exists())

    def test_report_includes_synthetic_section_from_scored_variants(self):
        out = self.env["out"]
        self.cli(["synth", "--out-dir", str(out), "--swaps", str(self.env["swaps"])])
        variants = [json.loads(l) for l in (out / "synthetic" / "synthetic.jsonl").read_text(encoding="utf-8").splitlines()]
        rows = []
        for v in variants:
            pts = []
            for n in (1, 2, 3):
                bad = v["source"]["kind"] == "drop" and v["source"]["point_index"] == n - 1
                pts.append({"index": n, "verdict": "MISSING" if bad else "COVERED"})
            rows.append({"id": v["id"], "status": "OK", "repeat": 0, "criteria": [], "points": pts, "errors": []})
        write_jsonl(out / "synth_run" / "results" / "gemini.jsonl", rows)
        write_jsonl(out / "synth_run" / "results" / "groq.jsonl", rows)
        gen(self.env)
        text = read(self.env)
        self.assertIn("## Bộ kiểm thử cấu tạo", text)
        self.assertIn("phát hiện ý bị bỏ (MISSING)", text)
        self.assertIn("Số ý hoán đổi được: 1/12", text)
        self.assertIn("Ý không kiểm được hoán đổi (11)", text)
        self.assertIn("Báo động giả trên bản đầy đủ: n=4", text)
        self.assertIn("drop_detection", (out / "metrics_synthetic.csv").read_text(encoding="utf-8-sig"))

    def test_run_input_scores_file_into_synth_run_without_touching_gold_results(self):
        from tests.test_cli import Harness
        h = Harness()
        out = Path(self.tmp.name) / "o2"
        code, _, _ = h.main(["synth", "--out-dir", str(out), "--swaps", str(self.env["swaps"])])
        self.assertEqual(code, 0)
        syn = out / "synthetic" / "synthetic.jsonl"
        code, so, err = h.main(["run", "--max-calls", "400", "--input", str(syn), "--providers", "gemini", "--limit", "3",
                                "--out-dir", str(out)])
        self.assertEqual(code, 0, err)
        self.assertTrue((out / "synth_run" / "results" / "gemini.jsonl").is_file())
        self.assertFalse((out / "results").exists())


if __name__ == "__main__":
    unittest.main()
