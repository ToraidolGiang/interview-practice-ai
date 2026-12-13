"""Đối chiếu nhãn kỳ vọng của bộ cấu tạo với kết quả chấm từng provider (AC-28, AC-29).

Đầu vào
- `variants`, `report`: kết quả của `evalkit.synth.variants.build_variants` (chỉ số ý tính từ 0).
- `results`: {provider: {variant_id: kết quả mẫu}} theo "Hợp đồng nội bộ" (design.md). Chỉ mẫu
  `status == "OK"` được tính; INVALID/ERROR_* và mẫu thiếu kết quả bị loại và đếm riêng.
  `points` là danh sách phần tử `{index, verdict, ...}` với `index` đếm từ 1 (như đầu ra LLM,
  validator.py); phần tử không có `index` được hiểu theo vị trí. `errors` là danh sách `{quote, ...}`.
- `swaps`: danh sách mục swaps.json (để biết đoạn `replacement`); thiếu thì tiêu chí lỗi-quote không dùng được.

Đơn vị đo là "ý trong một biến thể", cụm bootstrap là question_id.

Định nghĩa TP/FP/FN (mức ý)
- Phát hiện ý bị bỏ (biến thể drop_i; ý i là ý bị bỏ, các ý còn lại vẫn có trong transcript):
  TP = ý i có verdict MISSING; FN = ý i có verdict khác MISSING (hoặc không có verdict);
  FP = ý j != i trong cùng biến thể mà verdict là MISSING.
- Bắt lỗi hoán đổi (biến thể swap_i), hai đường báo hiệu, gộp bằng HOẶC cho ý i:
  ý i được báo khi verdict INCORRECT, hoặc có mục errors mà quote (đã chuẩn hóa khoảng trắng,
  không phân biệt hoa/thường) nằm trong đoạn `replacement`. Ý j != i chỉ được báo khi verdict
  INCORRECT (errors không gắn với ý cụ thể nên không dùng cho ý j).
  TP = ý i được báo; FN = ý i không được báo; FP = ý j != i có verdict INCORRECT.
  Bảng chi tiết đếm riêng số TP đến từ verdict và từ errors (một ý có thể thuộc cả hai).
- Báo động giả (biến thể full, mọi ý lẽ ra được nêu và không có lỗi): một mẫu full bị tính là báo
  khi có ý verdict MISSING hoặc INCORRECT, hoặc errors không rỗng. Tỷ lệ = số mẫu bị báo / số mẫu
  full hợp lệ. PARTIAL không được tính là báo (đếm riêng ở `partial_only`).

Giới hạn
- Chỉ đo khả năng phát hiện trên transcript do máy ghép từ reference_answer; không đo việc
  reference_answer có đúng hay không.
- Transcript máy ghép gần nguyên văn ý tham chiếu nên recall có thể cao hơn so với lời nói thật
  của thí sinh; không suy ra độ chính xác trên dữ liệu thật.
- Chỉ ý có mục trong swaps.json mới có biến thể swap; số ý không kiểm được lấy từ report của variants.
"""

from evalkit.stats.bootstrap import SMALL_N, cluster_bootstrap, is_small
from evalkit.stats.prf import counts, false_alarm_rate, prf_with_ci
import numpy as np

LIMITATIONS = (
    "Chỉ đo khả năng phát hiện trên transcript do máy ghép từ reference_answer; "
    "không đo việc reference_answer có đúng hay không.",
    "Transcript máy ghép gần nguyên văn ý tham chiếu nên recall có thể cao hơn so với lời nói thật.",
)


def _norm(text):
    return " ".join(str(text).split()).casefold()


def _verdicts(result):
    """{chỉ số ý từ 0: verdict}. `index` từ 1 như đầu ra LLM; thiếu `index` thì theo vị trí."""
    out = {}
    for pos, item in enumerate(result.get("points") or []):
        if not isinstance(item, dict):
            continue
        idx = item.get("index")
        key = idx - 1 if isinstance(idx, int) and not isinstance(idx, bool) else pos
        out[key] = item.get("verdict")
    return out


def _error_in_segment(result, segment):
    seg = _norm(segment) if segment else ""
    if not seg:
        return False
    for err in result.get("errors") or []:
        quote = _norm(err.get("quote") or "") if isinstance(err, dict) else ""
        if quote and quote in seg:
            return True
    return False


def _split(variants, provider_results):
    """Lọc biến thể theo trạng thái; trả (dùng được, số loại theo lý do)."""
    usable, skipped = [], {"missing_result": 0, "not_ok": 0}
    for v in variants:
        r = provider_results.get(v["id"])
        if r is None:
            skipped["missing_result"] += 1
        elif r.get("status") != "OK":
            skipped["not_ok"] += 1
        else:
            usable.append((v, r))
    return usable, skipped


def _summarize(truth, pred, clusters, n_variants, cfg):
    ci = prf_with_ci(truth, pred, clusters, n_boot=cfg["n_boot"], seed=cfg["seed"])
    tp, fp, fn = counts(truth, pred)
    n = len(truth)
    return {
        "tp": tp, "fp": fp, "fn": fn, "n_points": n, "n_variants": n_variants,
        "n_clusters": ci["precision"]["n_clusters"],
        "small": is_small(n_variants, cfg["small_threshold"]),
        "precision": ci["precision"], "recall": ci["recall"], "f1": ci["f1"],
    }


def _drop_units(usable):
    truth, pred, clusters, n_var = [], [], [], 0
    for v, r in usable:
        if v["source"]["kind"] != "drop":
            continue
        n_var += 1
        target = v["source"]["point_index"]
        verd = _verdicts(r)
        for j in sorted(set(verd) | {target}):
            truth.append(j == target)
            pred.append(verd.get(j) == "MISSING")
            clusters.append(v["question_id"])
    return truth, pred, clusters, n_var


def _swap_units(usable, replacement_by_key):
    truth, pred, clusters, n_var = [], [], [], 0
    from_verdict = from_error = 0
    for v, r in usable:
        if v["source"]["kind"] != "swap":
            continue
        n_var += 1
        target = v["source"]["point_index"]
        verd = _verdicts(r)
        replacement = replacement_by_key.get((v["question_id"], target))
        for j in sorted(set(verd) | {target}):
            by_verdict = verd.get(j) == "INCORRECT"
            by_error = j == target and _error_in_segment(r, replacement)
            truth.append(j == target)
            pred.append(by_verdict or by_error)
            clusters.append(v["question_id"])
            if j == target:
                from_verdict += by_verdict
                from_error += by_error
    return truth, pred, clusters, n_var, {"hit_by_verdict": from_verdict, "hit_by_error_quote": from_error}


def _full_alarm(usable, cfg):
    flags, clusters, partial_only = [], [], 0
    for v, r in usable:
        if v["source"]["kind"] != "full":
            continue
        verd = set(_verdicts(r).values())
        flagged = bool(verd & {"MISSING", "INCORRECT"}) or bool(r.get("errors"))
        flags.append(flagged)
        clusters.append(v["question_id"])
        partial_only += (not flagged) and "PARTIAL" in verd
    arr = np.asarray(flags, dtype=bool)

    def stat(idx):
        return false_alarm_rate(arr[idx].tolist())

    ci = cluster_bootstrap(clusters, stat, n_boot=cfg["n_boot"], seed=cfg["seed"],
                           small_threshold=cfg["small_threshold"])
    return {"n_full": len(flags), "flagged": int(arr.sum()), "rate": ci, "partial_only": partial_only,
            "small": is_small(len(flags), cfg["small_threshold"])}


def evaluate_synthetic(variants, report, results, swaps=(), config=None, small_threshold=SMALL_N):
    """Trả {provider: {...}} kèm khối `limitations`. `config` là evalkit.config.Config (n_boot, seed)."""
    cfg = {
        "n_boot": getattr(config, "bootstrap_n", 2000) if config else 2000,
        "seed": getattr(config, "bootstrap_seed", 20261204) if config else 20261204,
        "small_threshold": small_threshold,
    }
    replacement_by_key = {(s["question_id"], s["point_index"]): s["replacement"] for s in swaps}
    not_checkable = report.get("not_checkable", [])
    synth_info = {
        "swappable": report.get("swappable"),
        "total_points": report.get("total_points"),
        "not_checkable_count": len(not_checkable),
        "not_checkable": list(not_checkable),
    }
    providers = {}
    for provider, provider_results in results.items():
        usable, skipped = _split(variants, provider_results)
        d_truth, d_pred, d_cl, d_n = _drop_units(usable)
        s_truth, s_pred, s_cl, s_n, s_detail = _swap_units(usable, replacement_by_key)
        providers[provider] = {
            "skipped": skipped,
            "drop_detection": _summarize(d_truth, d_pred, d_cl, d_n, cfg),
            "swap_detection": {**_summarize(s_truth, s_pred, s_cl, s_n, cfg), **s_detail},
            "false_alarm_full": _full_alarm(usable, cfg),
        }
    return {"providers": providers, "synthetic": synth_info, "limitations": list(LIMITATIONS)}
