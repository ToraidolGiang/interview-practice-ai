"""Báo cáo markdown `report.md` + CSV số liệu `metrics_*.csv` từ kết quả đã có (không gọi API).

Tất định (AC-16): thân báo cáo chỉ phụ thuộc dữ liệu vào; thời gian nằm ở MỘT dòng cuối `Tạo lúc: ...`.
Quét cụm cấm (AC-34): xem `find_forbidden`. Khối "Giới hạn" (AC-33) là hằng văn bản, không tắt được.
"""

import json
import re
from datetime import datetime
from pathlib import Path

from evalkit import safety, secrets as secrets_mod
from evalkit.cache import system_sha256
from evalkit.output import csvio, review_list
from evalkit.port import prompt as port_prompt
from evalkit.port.versions import PROMPT_VERSION, RUBRIC_VERSION
from evalkit.stats import agreement, gold_bridge
from evalkit.synth import evaluate as synth_evaluate
from evalkit.synth.variants import load_swaps

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_GOLD = REPO_ROOT / "data" / "gold" / "gold_v1.jsonl"
DEFAULT_LABELS_DIR = REPO_ROOT / "data" / "gold" / "labels"
DEFAULT_SWAPS = Path(__file__).resolve().parents[2] / "swaps.json"
SYNTH_DIR = "synthetic"      # <out>/synthetic/synthetic.jsonl + synthetic_report.json (lệnh `synth`)
SYNTH_RUN_DIR = "synth_run"  # <out>/synth_run/{cache,results,state.json} (lệnh `run --input`)
SYNTH_FILE, SYNTH_REPORT_FILE = "synthetic.jsonl", "synthetic_report.json"

# Cụm cấm mặc định, gộp với config.forbidden_phrases. Khớp theo từ nguyên (không dính "tốt nghiệp"...).
DEFAULT_FORBIDDEN = ("đúng theo chuyên gia", "đạt chuẩn", "chính xác tuyệt đối", "tốt", "kém")
FORBIDDEN_REGEX = (r"độ chính xác\s*[:=]?\s*\d",)  # "độ chính xác X%" không kèm định nghĩa
LIMITS_BEGIN, LIMITS_END = "<!-- GIOI-HAN:BEGIN -->", "<!-- GIOI-HAN:END -->"
# Phủ định hợp lệ chỉ được chấp nhận BÊN TRONG khối Giới hạn: "không phải [là] [dấu nháy]" ngay trước cụm.
_NEGATION = re.compile(r"(không phải|chưa phải|không được coi là)\s*(là\s*)?[\"“'‘«]?\s*$", re.IGNORECASE)
STAMP_PREFIX = "Tạo lúc: "


class ReportError(ValueError):
    """Thiếu kết quả hoặc báo cáo vi phạm quy tắc; CLI trả mã 2."""


LIMITS = (
    "Chuẩn so sánh gồm MỘT người chấm không chuyên (`nguoi_cham_1`); không có độ đồng thuận người–người "
    "nên không có mức trần tham chiếu, và báo cáo này không gắn nhãn chất lượng cho bộ chấm.",
    "`claude_blind` là LLM, không độc lập với hội đồng LLM (cùng kiểu thiên lệch), và Claude cũng là bên "
    "viết bộ gold; khớp với `claude_blind` không phải bằng chứng độc lập.",
    "Hội đồng Gemini + Groq đều là LLM: hai bên đồng thuận với nhau không chứng minh kết quả đúng.",
    "Kết quả chỉ nói về mức khớp với người chấm không chuyên và giữa các LLM với nhau; "
    "đây không phải \"đúng theo chuyên gia\".",
    "Bộ gold là gold tổng hợp (không phải dữ liệu thi thật được chuyên gia chấm).",
    "Cỡ mẫu nhỏ (theo thiết kế: 100/144 mẫu có nhãn người chấm; 36 câu TECHNICAL; khoảng 30 ý tham chiếu, "
    "13 ý hoán đổi được). Số n thật nằm trong từng bảng; nhóm n nhỏ hơn ngưỡng bị gắn cờ \"mẫu nhỏ, không kết luận\".",
    "Mọi chỉ số kèm n và CI 95% (bootstrap lấy lại mẫu theo cụm `question_id`); CI rộng nghĩa là chưa đủ dữ liệu.",
    "Transcript của bộ cấu tạo do máy ghép từ reference_answer nên recall có thể cao ảo so với lời nói thật.",
    "Bộ cấu tạo chỉ đo khả năng phát hiện thay đổi so với reference_answer; không đo reference_answer có đúng hay không. "
    "Nếu reference_answer sai thì phát hiện \"đúng\" vẫn phản ánh sai; không dùng làm bằng chứng reference_answer đúng.",
    "Port Python có thể lệch bản Java; `check-sync` chỉ băm file, không phát hiện sửa logic khi nội dung file không đổi.",
    "Giá và hạn mức của các nhà cung cấp chưa xác minh; báo cáo không đưa chi phí.",
    "Mẫu INVALID/ERROR bị loại khỏi so sánh và được đếm riêng; run có ERROR vẫn chỉ là kết quả một phần ở các mẫu đó.",
    "Một lần chạy (LLM không tất định): khi chạy 1 lần (repeat=1) thì chưa đo được độ lặp lại.",
    "Bước kế được khuyến nghị: người IT rà khoảng 30 câu lệch (`review_list.csv`) và rà reference_answer.",
)


def find_forbidden(text, phrases=()):
    """Trả danh sách (số dòng, cụm, đoạn trích). Cụm ngoài khối Giới hạn luôn bị chặn; trong khối Giới hạn
    chỉ được phép khi đứng sau phủ định "không phải [là] [nháy]" ngay trước cụm (cùng dòng)."""
    pats = [(p, re.compile(r"(?<!\w)" + re.escape(p) + r"(?!\w)", re.IGNORECASE))
            for p in dict.fromkeys(list(DEFAULT_FORBIDDEN) + [p for p in phrases if p])]
    pats += [(r, re.compile(r, re.IGNORECASE)) for r in FORBIDDEN_REGEX]
    found, in_limits = [], False
    for no, line in enumerate(text.splitlines(), 1):
        if line.strip() == LIMITS_BEGIN:
            in_limits = True
        elif line.strip() == LIMITS_END:
            in_limits = False
        for name, rx in pats:
            for m in rx.finditer(line):
                if in_limits and _NEGATION.search(line[:m.start()]):
                    continue
                found.append((no, name, line[max(0, m.start() - 20):m.end() + 20].strip()))
    return found


# ---------- nạp dữ liệu ----------

def _read_jsonl(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def load_results(out_dir, providers, required=True):
    """({provider: {id: kết quả lần repeat 0}}, {provider: số lần repeat}). Thiếu file: ReportError nếu required."""
    results, repeats, missing = {}, {}, []
    for name in providers:
        path = safety.resolve_inside(out_dir, "results", name + ".jsonl")
        if not path.is_file():
            missing.append(name)
            continue
        rows = _read_jsonl(path)
        results[name] = {r["id"]: r for r in rows if r.get("repeat", 0) == 0 and "id" in r}
        repeats[name] = 1 + max([r.get("repeat", 0) for r in rows] or [0])
    if missing and required:
        raise ReportError("thiếu kết quả results/<provider>.jsonl cho: %s (chạy `run` trước; báo cáo không gọi API)"
                          % ", ".join(missing))
    return results, repeats


def cache_info(out_dir, name):
    models, hashes, vers, lines = {}, set(), set(), 0
    path = safety.resolve_inside(out_dir, "cache", name + ".jsonl")
    for row in (_read_jsonl(path) if path.is_file() else []):
        lines += 1
        models.setdefault(row.get("kind", "?"), set()).add(row.get("model", "?"))
        if row.get("kind") == "grade" and row.get("system_sha256"):
            hashes.add(row["system_sha256"])
        vers.add((row.get("prompt_version"), row.get("rubric_version")))
    return {"models": {k: sorted(v) for k, v in sorted(models.items())}, "hashes": sorted(hashes),
            "versions": sorted(vers, key=str), "lines": lines}


def load_labels(labels_dir):
    out = {}
    for rater in (agreement.REF_HUMAN, agreement.REF_CLAUDE):
        p = Path(labels_dir) / (rater + ".jsonl")
        out[rater] = gold_bridge.metrics.load_labels(p) if p.is_file() else {}
    return out


def _read_json(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


# ---------- định dạng ----------

def _n(x, nd=3):
    return "—" if x is None else f"{x:.{nd}f}"


def fmt_ci(d):
    """'điểm [lo; hi]' từ dict bootstrap; None -> '—'; nhãn hằng/không tính được -> 'không xác định'."""
    if d is None:
        return "—"
    if d.get("point") is None:
        return "không xác định"
    ci = "[%s; %s]" % (_n(d["lo"]), _n(d["hi"])) if d.get("lo") is not None else "[CI không tính được]"
    tail = " (CI suy biến)" if d.get("degenerate") else ""
    tail += " (1 cụm)" if d.get("single_cluster") else ""
    return "%s %s%s" % (_n(d["point"]), ci, tail)


def _pct(x):
    return "—" if x is None else "%.1f%%" % (100 * x)


def _table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


# ---------- các mục ----------

def _section_header(ctx):
    L = ["# Báo cáo đo hội đồng LLM (Gemini + Groq) so với nhãn người chấm", ""]
    sc = ctx["sync_code"]
    if sc not in (None, 0):
        L += ["> **CẢNH BÁO LỚN: bản port Python LỆCH nguồn Java hoặc check-sync lỗi (mã %s).** "
              "Kết quả dưới đây có thể KHÔNG đại diện cho backend." % sc]
        L += ["> " + m for m in ctx["sync_lines"]] + [""]
    L += ["## Thông tin lần chạy", "",
          "- PROMPT_VERSION đã port: `%s`; RUBRIC_VERSION: `%s`" % (PROMPT_VERSION, RUBRIC_VERSION),
          "- Hash system prompt của bản port (sha256): `%s`" % system_sha256(port_prompt.SYSTEM_PROMPT),
          "- check-sync: %s" % ("khớp SOURCE_PIN.md" if sc == 0 else
                                "không chạy" if sc is None else "LỆCH hoặc lỗi (mã %s), xem cảnh báo đầu báo cáo" % sc)]
    for name in ctx["providers"]:
        ci = ctx["cache"][name]
        models = "; ".join("%s: %s" % (k, ", ".join(v)) for k, v in ci["models"].items()) or "chưa có dòng cache"
        L.append("- %s: model đã dùng (từ cache, %d dòng) — %s; hash system prompt trong cache: %s; "
                 "số lần repeat trong kết quả: %d" % (name, ci["lines"], models,
                 ", ".join("`%s`" % h[:16] for h in ci["hashes"]) or "—", ctx["repeats"].get(name, 0)))
    st = ctx["state"]
    if st is None:
        L.append("- state.json: không thấy; không rõ lần chạy đã hoàn tất hay chưa")
    elif st.get("complete"):
        L.append("- state.json: đã xử lý hết mẫu (complete=true; %s lượt HTTP trên trần %s). "
                 "Lưu ý: \"hoàn tất\" không có nghĩa mọi mẫu thành công, xem số ERROR bên dưới." % (
                     st.get("http_calls"), st.get("max_calls")))
    else:
        L.append("- state.json: **CHƯA HOÀN TẤT** (lý do: %s; còn %s việc chưa chạy). Số liệu dưới đây là một phần."
                 % (st.get("reason"), st.get("remaining")))
    L += ["", "### Số mẫu theo trạng thái (AC-24)", ""]
    rows = []
    for name in ctx["providers"]:
        r = ctx["analysis"]["rates"][name]
        codes = {}
        for res in ctx["results"][name].values():
            s = str(res.get("status", ""))
            if s.startswith("ERROR"):
                codes[s] = codes.get(s, 0) + 1
        rows.append([name, r["n"], r["ok"], r["invalid"], r["error"],
                     ", ".join("%s=%d" % kv for kv in sorted(codes.items())) or "—",
                     _pct(r["excluded_rate"]), r["injection_suspected"], r["quote_invalid"], r["downgraded_to_two"]])
    L += _table(["provider", "n mẫu", "OK", "INVALID", "ERROR", "mã ERROR", "tỷ lệ bị loại",
                 "nghi injection (trên OK)", "quote lỗi (trên OK)", "hạ về 2 (trên OK)"], rows)
    return L + [""]


def _section_limits():
    return ["## Giới hạn (bắt buộc đọc trước khi dùng số liệu)", "", LIMITS_BEGIN] + \
           ["- " + t for t in LIMITS] + [LIMITS_END, ""]


def _section_compare(ctx):
    a = ctx["analysis"]
    L = ["## So sánh theo tiêu chí và loại câu", "",
         "Mỗi ô: điểm [CI 95%%]. `n` là số mẫu trong nhóm; `loại` là mẫu bị loại (INVALID/ERROR/thiếu kết quả). "
         "Độ lệch TB = trung bình (bên đầu − bên sau) của tên cặp. QWK chỉ tính trên thang 1–5. "
         "Ngưỡng mẫu nhỏ: n < %d." % ctx["cfg"].small_n, ""]
    pairs = list(dict.fromkeys(r["pair"] for r in a["rows"]))
    if not pairs:
        L += ["Chưa có cặp nào để so sánh (thiếu kết quả OK hoặc thiếu nhãn).", ""]
    for pair in pairs:
        rows = [r for r in a["rows"] if r["pair"] == pair]
        L += ["### %s" % pair, ""]
        body = []
        for r in rows:
            nclu = next((r[m]["n_clusters"] for m in agreement.METRICS if r.get(m)), 0)
            body.append([r["criterion"], r["scale"], r["question_type"], r["n"], nclu, r["n_excluded_invalid"]]
                        + [fmt_ci(r.get(m)) for m in agreement.METRICS] + [r["note"] or ""])
        L += _table(["tiêu chí", "thang", "loại câu", "n", "cụm", "loại", "QWK", "MAE", "Spearman",
                     "độ lệch TB", "ghi chú"], body) + [""]
        ot = a["off_topic"].get(pair)
        if ot:
            L += ["Lạc đề (bên sau là tham chiếu), n=%d: TP=%d, FP=%d, FN=%d, TN=%d; số mẫu tham chiếu lạc đề=%d. "
                  "Không có CI vì đây là số đếm thô." % (ot["n"], ot["tp"], ot["fp"], ot["fn"], ot["tn"], ot["ref_off_topic"]), ""]
    return L


def _section_synth(ctx):
    L = ["## Bộ kiểm thử cấu tạo (transcript do máy ghép)", ""]
    syn = ctx["synth"]
    if syn is None:
        return L + ["Chưa có kết quả bộ cấu tạo: chạy `synth` rồi `run --input <out>/synthetic/synthetic.jsonl "
                    "--max-calls N`, sau đó chạy lại `report`.", ""]
    info, provs = syn["synthetic"], syn["providers"]
    L += ["Số ý hoán đổi được: %s/%s ý tham chiếu; số ý không kiểm được hoán đổi: %d. "
          "Chỉ đo khả năng phát hiện thay đổi so với reference_answer; recall có thể cao ảo (xem khối Giới hạn)."
          % (info["swappable"], info["total_points"], info["not_checkable_count"]), ""]
    for name, p in provs.items():
        L += ["### %s" % name, "",
              "Biến thể bị loại: thiếu kết quả=%d, không OK=%d." % (p["skipped"]["missing_result"], p["skipped"]["not_ok"]), ""]
        rows = []
        for label, key in (("phát hiện ý bị bỏ (MISSING)", "drop_detection"), ("bắt hoán đổi (INCORRECT hoặc quote)", "swap_detection")):
            d = p[key]
            rows.append([label, d["n_variants"], d["n_points"], d["n_clusters"], d["tp"], d["fp"], d["fn"],
                         fmt_ci(d["precision"]), fmt_ci(d["recall"]), fmt_ci(d["f1"]),
                         "mẫu nhỏ, không kết luận" if d["small"] else ""])
        L += _table(["phép đo", "n biến thể", "n ý", "cụm", "TP", "FP", "FN", "precision", "recall", "F1", "ghi chú"], rows) + [""]
        sw = p["swap_detection"]
        fa = p["false_alarm_full"]
        L += ["Hoán đổi: TP đến từ verdict=%d, từ quote lỗi=%d (một ý có thể thuộc cả hai)." % (
              sw["hit_by_verdict"], sw["hit_by_error_quote"]),
              "Báo động giả trên bản đầy đủ: n=%d, bị báo=%d, tỷ lệ %s%s; PARTIAL không bị báo=%d." % (
              fa["n_full"], fa["flagged"], fmt_ci(fa["rate"]), " — mẫu nhỏ, không kết luận" if fa["small"] else "",
              fa["partial_only"]), ""]
    nc = info["not_checkable"]
    if nc:
        L += ["Ý không kiểm được hoán đổi (%d):" % len(nc), ""]
        L += _table(["question_id", "ý (từ 0)", "lý do"], [[x["question_id"], x["point_index"], x["reason"]] for x in nc]) + [""]
    return L


def _section_review(ctx):
    d, top_n = ctx["review"], ctx["top_n"]
    L = ["## Danh sách câu lệch giữa hai provider", "",
         "Độ lệch = tổng |chênh điểm| qua các tiêu chí; chỉ mẫu cả hai bên OK được xếp hạng (%d mẫu), %d mẫu bị loại. "
         "Các cột kết luận để trống cho người IT rà." % (len(d["top"]) + ctx["review_ranked_rest"], len(d["excluded"])), "",
         "- `review_list.csv`: %d câu lệch nhất (top %d)" % (len(d["top"]), top_n),
         "- `review_by_question.csv`: %d câu hỏi" % len(d["by_question"]),
         "- `review_by_point.csv`: %d ý" % len(d["by_point"]),
         "- `review_excluded.csv`: %d mẫu bị loại" % len(d["excluded"]),
         "- `metrics_agreement.csv`, `metrics_synthetic.csv`: số liệu bảng ở trên", ""]
    if d["top"]:
        L += _table(["hạng", "id", "question_id", "loại câu", "độ lệch"],
                    [[t["rank"], t["sample"]["id"], t["sample"].get("question_id", ""),
                      t["sample"].get("question_type", ""), t["deviation"]] for t in d["top"][:10]])
        L += ["", "(Bảng chỉ liệt kê 10 hạng đầu; đủ danh sách trong CSV.)", ""]
    return L


def render(ctx):
    L = _section_header(ctx) + _section_limits() + _section_compare(ctx) + _section_synth(ctx) + _section_review(ctx)
    return "\n".join(L).rstrip("\n") + "\n"


# ---------- CSV số liệu ----------

def _f(x):
    return None if x is None else round(float(x), 6)


def _write_metrics(out, analysis, synth, secrets):
    hdr = ["cặp", "thang", "tiêu chí", "loại câu", "n", "loại (INVALID/ERROR/thiếu)", "ghi chú"]
    for m in agreement.METRICS:
        hdr += [m, m + "_lo", m + "_hi"]
    rows = []
    for r in analysis["rows"]:
        row = [r["pair"], r["scale"], r["criterion"], r["question_type"], r["n"], r["n_excluded_invalid"], r["note"]]
        for m in agreement.METRICS:
            d = r.get(m) or {}
            row += [_f(d.get("point")), _f(d.get("lo")), _f(d.get("hi"))]
        rows.append(row)
    csvio.write_csv(out / "metrics_agreement.csv", hdr, rows, secrets)
    hdr = ["provider", "phép đo", "n biến thể", "n ý", "cụm", "TP", "FP", "FN"]
    for m in ("precision", "recall", "f1"):
        hdr += [m, m + "_lo", m + "_hi"]
    rows = []
    for name, p in ((synth or {}).get("providers") or {}).items():
        for key in ("drop_detection", "swap_detection"):
            d = p[key]
            row = [name, key, d["n_variants"], d["n_points"], d["n_clusters"], d["tp"], d["fp"], d["fn"]]
            for m in ("precision", "recall", "f1"):
                row += [_f(d[m]["point"]), _f(d[m]["lo"]), _f(d[m]["hi"])]
            rows.append(row)
        fa = p["false_alarm_full"]
        rows.append([name, "false_alarm_full", fa["n_full"], "", fa["rate"]["n_clusters"], fa["flagged"], "", "",
                     _f(fa["rate"]["point"]), _f(fa["rate"]["lo"]), _f(fa["rate"]["hi"]), "", "", "", "", ""])
    csvio.write_csv(out / "metrics_synthetic.csv", hdr, rows, secrets)


# ---------- điểm vào ----------

def _norm_results(results):
    """{id: {provider: kết quả}} với criteria về dict, cho review_list."""
    out = {}
    for name, rows in results.items():
        for sid, r in rows.items():
            out.setdefault(sid, {})[name] = dict(r, criteria=agreement.normalize_criteria(r.get("criteria")))
    return out


def _load_synth(out_dir, providers, cfg, swaps_path):
    base = safety.resolve_inside(out_dir, SYNTH_DIR)
    vfile = base / SYNTH_FILE
    rep = _read_json(base / SYNTH_REPORT_FILE)
    if not vfile.is_file() or rep is None:
        return None
    run_dir = safety.resolve_inside(out_dir, SYNTH_RUN_DIR)
    results, _ = load_results(run_dir, providers, required=False)
    if not results:
        return None
    swaps = load_swaps(swaps_path) if Path(swaps_path).is_file() else []
    return synth_evaluate.evaluate_synthetic(_read_jsonl(vfile), rep, results, swaps, cfg, small_threshold=cfg.small_n)


def generate(out_dir, cfg, providers=("gemini", "groq"), gold_path=DEFAULT_GOLD, labels_dir=DEFAULT_LABELS_DIR,
             swaps_path=DEFAULT_SWAPS, sync_code=None, sync_lines=(), now=None, top_n=None, secrets=()):
    """Sinh report.md và các CSV vào out_dir. Trả {"report": Path, "violations": []}.
    ReportError (không ghi gì) khi thiếu kết quả hoặc thân báo cáo có cụm cấm."""
    providers = tuple(providers)
    if len(providers) != 2:
        raise ReportError("báo cáo cần đúng 2 provider (hội đồng), nhận: %s" % ", ".join(providers))
    out = Path(out_dir)
    results, repeats = load_results(out, providers)
    gold = [json.loads(l) for l in Path(gold_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    ran = set().union(*(set(r) for r in results.values()))
    gold = [g for g in gold if g["id"] in ran]
    labels = load_labels(labels_dir)
    top_n = cfg.review_top_n if top_n is None else top_n
    samples = []
    for g in gold:
        s = dict(g)
        for key, rater in (("human", agreement.REF_HUMAN), ("claude_blind", agreement.REF_CLAUDE)):
            if g["id"] in labels[rater]:
                s[key] = labels[rater][g["id"]]["scores"]
        samples.append(s)
    analysis = agreement.analyze(results, labels, gold, cfg, cfg.small_n, providers)
    rl_results = _norm_results(results)
    review = review_list.build(samples, rl_results, top_n, providers)
    all_ranked = review_list.build(samples, rl_results, len(samples), providers)
    ctx = {"cfg": cfg, "providers": providers, "results": results, "repeats": repeats, "analysis": analysis,
           "cache": {n: cache_info(out, n) for n in providers}, "state": _read_json(out / "state.json"),
           "sync_code": sync_code, "sync_lines": list(sync_lines), "review": review, "top_n": top_n,
           "review_ranked_rest": len(all_ranked["top"]) - len(review["top"]),
           "synth": _load_synth(out, providers, cfg, swaps_path)}
    body = secrets_mod.redact(render(ctx), list(secrets))
    bad = find_forbidden(body, cfg.forbidden_phrases)
    if bad:
        raise ReportError("báo cáo chứa cụm cấm (dòng, cụm, đoạn): " + "; ".join("%d, %r, %r" % b for b in bad[:5]))
    out.mkdir(parents=True, exist_ok=True)
    review_list.write(out, samples, rl_results, top_n, providers, secrets)
    _write_metrics(out, analysis, ctx["synth"], secrets)
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    path = out / "report.md"
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(body + "\n" + STAMP_PREFIX + stamp + "\n")
    return {"report": path, "violations": []}
