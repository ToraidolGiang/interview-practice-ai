"""So sánh bộ chấm với nhãn tham chiếu: QWK, MAE, Spearman, độ lệch trung bình, kèm CI theo cụm.

Dạng dữ liệu vào (hợp đồng nội bộ, design.md "Kết quả mẫu"):
  results: {provider: {sample_id: {status, criteria, offTopic, injectionSuspected,
            quoteInvalid, downgradedToTwo, ...}}}
    criteria: dict {code: điểm} HOẶC danh sách {"code","score"} HOẶC danh sách cặp (code, điểm).
  labels: {rater: {sample_id: {"scores": {code: điểm}, "off_topic": bool}}} (dạng metrics.load_labels).
  gold_items: danh sách dict có id, question_id, question_type (dạng metrics.load_gold).
Chỉ số lấy từ gold_bridge; CI từ bootstrap.cluster_bootstrap (cụm question_id).
"""

from .bootstrap import SMALL_N, cluster_bootstrap, is_small
from . import gold_bridge

CRITERIA = ("RELEVANCE", "STRUCTURE", "DEPTH", "CORRECTNESS")
CONTENT = "CONTENT_0_100"
ALL_TYPES = "ALL"
SMALL_NOTE = "mẫu nhỏ, không kết luận"
COUNCIL = "council"
REF_HUMAN = "nguoi_cham_1"
REF_CLAUDE = "claude_blind"
METRICS = ("qwk", "mae", "spearman", "bias")


def normalize_criteria(criteria):
    """Về dạng {code: int}; mục không hợp lệ bị bỏ."""
    out = {}
    if isinstance(criteria, dict):
        items = criteria.items()
    else:
        items = []
        for c in criteria or []:
            if isinstance(c, dict):
                items.append((c.get("code"), c.get("score")))
            else:
                items.append((c[0], c[1]))
    for code, score in items:
        if code is not None and isinstance(score, int) and 1 <= score <= 5:
            out[code] = score
    return out


def _flag(value):
    return bool(value) if not isinstance(value, (list, tuple, dict)) else len(value) > 0


def council_result(res_a, res_b):
    """Hội đồng (G4): trung bình hai bên từng tiêu chí, HALF_UP về số nguyên.

    Chỉ gọi khi cả hai OK. Với số nguyên dương, HALF_UP của (a+b)/2 = (a+b+1)//2.
    off_topic của hội đồng = một trong hai bên báo lạc đề.
    """
    ca, cb = normalize_criteria(res_a["criteria"]), normalize_criteria(res_b["criteria"])
    merged = {code: (ca[code] + cb[code] + 1) // 2 for code in ca if code in cb}
    return {"status": "OK", "criteria": merged,
            "offTopic": _flag(res_a.get("offTopic")) or _flag(res_b.get("offTopic"))}


def _side(result):
    return {"scores": normalize_criteria(result["criteria"]), "off_topic": _flag(result.get("offTopic"))}


def _label_side(label):
    return {"scores": dict(label["scores"]), "off_topic": bool(label.get("off_topic"))}


def invalid_rates(results, ids=None):
    """Đếm theo provider: tổng, OK, INVALID, ERROR_*, tỷ lệ; cờ phụ trên mẫu OK (AC-23, AC-24)."""
    out = {}
    for provider, rows in results.items():
        sel = [r for sid, r in rows.items() if ids is None or sid in ids]
        n = len(sel)
        ok = [r for r in sel if r.get("status") == "OK"]
        invalid = sum(1 for r in sel if r.get("status") == "INVALID")
        error = sum(1 for r in sel if str(r.get("status", "")).startswith("ERROR"))

        def rate(x, d=n):
            return x / d if d else None

        inj = sum(1 for r in ok if _flag(r.get("injectionSuspected")))
        quote = sum(1 for r in ok if _flag(r.get("quoteInvalid")))
        down = sum(1 for r in ok if _flag(r.get("downgradedToTwo")))
        out[provider] = {
            "n": n, "ok": len(ok), "invalid": invalid, "error": error,
            "invalid_rate": rate(invalid), "error_rate": rate(error),
            "excluded_rate": rate(invalid + error),
            "injection_suspected": inj, "quote_invalid": quote, "downgraded_to_two": down,
            "injection_rate": rate(inj, len(ok)), "quote_invalid_rate": rate(quote, len(ok)),
            "downgraded_rate": rate(down, len(ok)),
        }
    return out


def _stat_fns(a, b, scale):
    def sub(idx):
        return [a[i] for i in idx], [b[i] for i in idx]

    def qwk(idx):
        x, y = sub(idx)
        return gold_bridge.qwk(x, y) if len(x) else None

    def mae(idx):
        x, y = sub(idx)
        return gold_bridge.mae(x, y) if len(x) else None

    def spearman(idx):
        x, y = sub(idx)
        return gold_bridge.spearman(x, y) if len(x) else None

    def bias(idx):
        x, y = sub(idx)
        return sum(p - q for p, q in zip(x, y)) / len(x) if len(x) else None

    fns = {"mae": mae, "spearman": spearman, "bias": bias}
    if scale == "1-5":
        fns["qwk"] = qwk  # QWK chỉ trên thang nhãn nguyên 1-5
    return fns


def _row(pair, scale, criterion, qtype, a, b, clusters, excluded, cfg, threshold):
    n = len(a)
    row = {"pair": pair, "scale": scale, "criterion": criterion, "question_type": qtype,
           "n": n, "n_excluded_invalid": excluded,
           "small": is_small(n, threshold), "note": SMALL_NOTE if is_small(n, threshold) else ""}
    fns = _stat_fns(a, b, scale)
    for name in METRICS:
        if name not in fns:
            row[name] = None
            continue
        row[name] = cluster_bootstrap(clusters, fns[name], n_boot=cfg.bootstrap_n,
                                      seed=cfg.bootstrap_seed, small_threshold=threshold)
    return row


def _has_all(p):
    need = gold_bridge.metrics.WEIGHTS[p["qtype"]]
    return all(c in p["pred"]["scores"] and c in p["ref"]["scores"] for c in need)


def compare_pairs(pair_name, pairs, excluded, cfg, threshold=None):
    """pairs: [{id, qid, qtype, pred:{scores,off_topic}, ref:{...}}] -> hàng theo tiêu chí x loại x thang."""
    threshold = SMALL_N if threshold is None else threshold
    types = sorted({p["qtype"] for p in pairs})
    rows = []
    for qtype in [ALL_TYPES] + types:
        sel = [p for p in pairs if qtype == ALL_TYPES or p["qtype"] == qtype]
        clusters_all = [p["qid"] for p in sel]
        for code in CRITERIA:
            keep = [p for p in sel if code in p["pred"]["scores"] and code in p["ref"]["scores"]]
            if not keep:
                continue
            rows.append(_row(pair_name, "1-5", code, qtype,
                             [p["pred"]["scores"][code] for p in keep],
                             [p["ref"]["scores"][code] for p in keep],
                             [p["qid"] for p in keep], excluded, cfg, threshold))
        full = [p for p in sel if _has_all(p)]  # F10: cặp thiếu tiêu chí không được làm hỏng báo cáo
        if full:
            a = [gold_bridge.content_score(p["qtype"], p["pred"]) for p in full]
            b = [gold_bridge.content_score(p["qtype"], p["ref"]) for p in full]
            rows.append(_row(pair_name, "0-100", CONTENT, qtype, a, b, [p["qid"] for p in full], excluded, cfg, threshold))
    return rows


def off_topic_table(pairs):
    """Đếm off_topic tham chiếu vs bộ chấm (AC-23): tp, fp, fn, tn trên mẫu cặp."""
    tp = sum(1 for p in pairs if p["ref"]["off_topic"] and p["pred"]["off_topic"])
    fn = sum(1 for p in pairs if p["ref"]["off_topic"] and not p["pred"]["off_topic"])
    fp = sum(1 for p in pairs if not p["ref"]["off_topic"] and p["pred"]["off_topic"])
    tn = len(pairs) - tp - fn - fp
    return {"n": len(pairs), "ref_off_topic": tp + fn, "tp": tp, "fn": fn, "fp": fp, "tn": tn}


def _build_pairs(pred_of, ref_labels, gold_by_id, ids_filter=None):
    """pred_of(sid) -> side dict hoặc None (loại do INVALID/ERROR hoặc thiếu). Trả (pairs, loại_do_không_OK)."""
    pairs, excluded = [], 0
    for sid, label in ref_labels.items():
        if sid not in gold_by_id or (ids_filter is not None and sid not in ids_filter):
            continue
        pred = pred_of(sid)
        if pred is None:
            excluded += 1
            continue
        g = gold_by_id[sid]
        pairs.append({"id": sid, "qid": g["question_id"], "qtype": g["question_type"],
                      "pred": pred, "ref": _label_side(label)})
    return pairs, excluded


def _ok(results, provider, sid):
    r = results.get(provider, {}).get(sid)
    return r if r is not None and r.get("status") == "OK" else None


def analyze(results, labels, gold_items, cfg, threshold=None,
            providers=("gemini", "groq"), refs=(REF_HUMAN, REF_CLAUDE)):
    """Chạy toàn bộ so sánh. Trả {"rows": [...], "off_topic": {...}, "rates": {...}}.

    cfg: Config (bootstrap_n, bootstrap_seed). threshold: ngưỡng mẫu nhỏ (None -> SMALL_N của bootstrap).
    """
    gold_by_id = {g["id"]: g for g in gold_items}
    a, b = providers
    rows, off_topic = [], {}

    for ref in refs:
        ref_labels = labels.get(ref, {})
        preds = {
            a: lambda sid: _side(_ok(results, a, sid)) if _ok(results, a, sid) else None,
            b: lambda sid: _side(_ok(results, b, sid)) if _ok(results, b, sid) else None,
            COUNCIL: lambda sid: (_side(council_result(_ok(results, a, sid), _ok(results, b, sid)))
                                  if _ok(results, a, sid) and _ok(results, b, sid) else None),
        }
        for name, fn in preds.items():
            pairs, excluded = _build_pairs(fn, ref_labels, gold_by_id)
            key = "%s vs %s" % (name, ref)
            rows += compare_pairs(key, pairs, excluded, cfg, threshold)
            off_topic[key] = off_topic_table(pairs)

    # hai provider với nhau: a là "pred", b là "ref"; độ lệch = a - b; mẫu = cả hai OK
    both = set(results.get(a, {})) | set(results.get(b, {}))
    ids = {sid for sid in both if sid in gold_by_id}
    pairs = []
    excluded = 0
    for sid in sorted(ids):
        ra, rb = _ok(results, a, sid), _ok(results, b, sid)
        if ra is None or rb is None:
            excluded += 1
            continue
        g = gold_by_id[sid]
        pairs.append({"id": sid, "qid": g["question_id"], "qtype": g["question_type"],
                      "pred": _side(ra), "ref": _side(rb)})
    rows += compare_pairs("%s vs %s" % (a, b), pairs, excluded, cfg, threshold)

    # claude_blind vs nguoi_cham_1 trên mẫu chung
    human, claude = labels.get(REF_HUMAN, {}), labels.get(REF_CLAUDE, {})
    common = set(human) & set(claude)
    pairs, _ = _build_pairs(lambda sid: _label_side(claude[sid]), human, gold_by_id, common)
    key = "%s vs %s" % (REF_CLAUDE, REF_HUMAN)
    rows += compare_pairs(key, pairs, 0, cfg, threshold)
    off_topic[key] = off_topic_table(pairs)

    return {"rows": rows, "off_topic": off_topic, "rates": invalid_rates(results)}
