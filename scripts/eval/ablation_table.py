"""Bảng so sánh 4 cấu hình ablation (AC-17, T33): mức khớp của Gemini với người chấm theo từng cấu hình.

Đọc kết quả đã có (không gọi API): data/eval/results (cấu hình `check`, đầy đủ) và data/eval/ablation/<cfg>/results.
Chạy: PYTHONUTF8=1 python scripts/eval/ablation_table.py   (cần cùng môi trường với cli.py)
Chỉ dùng từ "mức khớp"; chuẩn so sánh là MỘT người chấm không chuyên (xem khối Giới hạn của data/eval/report.md).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from evalkit.config import load_config  # noqa: E402
from evalkit.output import report as rep  # noqa: E402
from evalkit.stats import agreement  # noqa: E402

PROVIDER = "gemini"
ROOT = rep.REPO_ROOT / "data" / "eval"
CONFIGS = [("direct", "chấm thẳng", ROOT / "ablation" / "direct"),
           ("points", "+ đối chiếu ý", ROOT / "ablation" / "points"),
           ("quote", "+ quote", ROOT / "ablation" / "quote"),
           ("check", "+ kiểm lỗi (đầy đủ)", ROOT)]


def main():
    cfg = load_config(None)
    gold = [json.loads(l) for l in rep.DEFAULT_GOLD.read_text(encoding="utf-8").splitlines() if l.strip()]
    gold_by_id = {g["id"]: g for g in gold}
    labels = rep.load_labels(rep.DEFAULT_LABELS_DIR)
    human = labels[agreement.REF_HUMAN]
    lines = []
    for key, label, out_dir in CONFIGS:
        results, _ = rep.load_results(out_dir, [PROVIDER])
        res = results[PROVIDER]
        ok = sum(1 for r in res.values() if r.get("status") == "OK")
        qinv = sum(1 for r in res.values() if r.get("status") == "OK"
                   and any(c.get("quoteInvalid") for c in r.get("criteria", [])))
        pairs, excluded = agreement._build_pairs(
            lambda sid: agreement._side(agreement._ok(results, PROVIDER, sid)) if agreement._ok(results, PROVIDER, sid) else None,
            human, gold_by_id)
        rows = agreement.compare_pairs("%s vs %s" % (PROVIDER, agreement.REF_HUMAN), pairs, excluded, cfg, cfg.small_n)
        pick = lambda crit, qt, scale=None: next((r for r in rows if r["criterion"] == crit and r["question_type"] == qt), None)
        corr = pick("CORRECTNESS", "ALL")
        cont = pick("CONTENT_0_100", "ALL")
        tech = pick("CONTENT_0_100", "TECHNICAL")
        lines.append((key, label, ok, qinv, cont, tech, corr))
    out = ["| cấu hình | mẫu OK | mẫu có quote bị hạ | nội dung 0–100, mọi loại: MAE [CI] | Spearman | độ lệch TB | nội dung 0–100, TECHNICAL: MAE [CI] (n) | CORRECTNESS: QWK (n) |",
           "|---|---|---|---|---|---|---|---|"]
    for key, label, ok, qinv, cont, tech, corr in lines:
        f = rep.fmt_ci
        out.append("| `%s` %s | %d | %d | %s | %s | %s | %s (%d) | %s (%d) |" % (
            key, label, ok, qinv, f(cont["mae"]), f(cont["spearman"]), f(cont["bias"]),
            f(tech["mae"]) if tech else "—", tech["n"] if tech else 0,
            f(corr["qwk"]) if corr else "—", corr["n"] if corr else 0))
    text = "\n".join(out)
    (ROOT / "ablation" / "ablation_table.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
