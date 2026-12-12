"""Danh sách mẫu lệch nhiều nhất giữa hai provider cho người IT rà (AC-30..32, G9).

Dạng dữ liệu vào ("Hợp đồng nội bộ"):
  samples: list[dict] mẫu gốc: id, question_id, question_type, question, reference_answer, transcript;
           tùy chọn: human (dict điểm người chấm), claude_blind (dict điểm).
  results: {sample_id: {provider: kết quả mẫu}}, kết quả mẫu = {status, criteria{tên: điểm}, points[{index, verdict}], errors}.
           points[].index đếm TỪ 1 (như đầu ra LLM), hợp lệ trong 1..n, n = số ý của reference_answer;
           ý có index ngoài khoảng đó bị bỏ qua. (point_index của swaps/biến thể tổng hợp mới đếm từ 0.)
Không tạo nhãn "đúng" nào do máy: các cột kết luận để trống cho người rà.
"""

import json
from typing import Dict, List, Optional, Sequence

from evalkit.output import csvio
from evalkit.port import reference_points

PROVIDERS = ("gemini", "groq")
DEFAULT_TOP_N = 30
NO_REFERENCE_LABEL = "không có reference_answer"
TRANSCRIPT_MAX = 400
COL_REF_VERDICT = "kết luận về reference_answer (đúng/sai/thiếu)"
COL_NOTE = "nhận xét người IT"

REVIEW_HEADER = [
    "rank", "id", "question_id", "loại câu", "ghi chú reference", "câu hỏi", "reference_answer",
    "transcript (rút gọn)", "điểm gemini", "điểm groq", "độ lệch", "verdict từng ý",
    "errors gemini", "errors groq", "nhãn người", "claude_blind", COL_REF_VERDICT, COL_NOTE,
]
QUESTION_HEADER = ["question_id", "loại câu", "số mẫu có cặp", "số mẫu vào top lệch", "tổng độ lệch", "ghi chú reference"]
POINT_HEADER = ["question_id", "ý (index, từ 1)", "nội dung ý trong reference_answer", "n cặp verdict", "n bất đồng", "tỷ lệ bất đồng"]
EXCLUDED_HEADER = ["id", "question_id", "trạng thái gemini", "trạng thái groq"]


def _status(res) -> str:
    return (res or {}).get("status", "MISSING")


def _crit(res: dict) -> dict:
    """criteria về {code: điểm}; chấp nhận dict hoặc danh sách (cặp (code, điểm) / {code, score})."""
    c = res.get("criteria") or {}
    if isinstance(c, dict):
        return c
    out = {}
    for x in c:
        code, score = (x.get("code"), x.get("score")) if isinstance(x, dict) else (x[0], x[1])
        if code is not None and score is not None:
            out[code] = score
    return out


def deviation(a: dict, b: dict) -> int:
    """Tổng |chênh điểm| qua các tiêu chí có ở cả hai bên."""
    ca, cb = _crit(a), _crit(b)
    return sum(abs(ca[k] - cb[k]) for k in ca if k in cb)


def _verdicts(res: dict, n: Optional[int] = None) -> Dict[int, str]:
    """{index từ 1: verdict}; nếu biết n (số ý reference) thì bỏ index ngoài 1..n."""
    return {p["index"]: p["verdict"] for p in (res.get("points") or [])
            if "index" in p and "verdict" in p and (n is None or 1 <= p["index"] <= n)}


def _fmt_scores(res: dict) -> str:
    return "; ".join(f"{k}={v}" for k, v in _crit(res).items())


def _fmt_errors(res: dict) -> str:
    errs = res.get("errors") or []
    return " | ".join(e if isinstance(e, str) else json.dumps(e, ensure_ascii=False, sort_keys=True) for e in errs)


def _fmt_human(d) -> str:
    return "; ".join(f"{k}={v}" for k, v in d.items()) if isinstance(d, dict) else ("" if d is None else str(d))


def _short(text: str, n: int = TRANSCRIPT_MAX) -> str:
    text = text or ""
    return text if len(text) <= n else text[:n] + "…"


def build(samples: Sequence[dict], results: Dict[str, Dict[str, dict]], top_n: int = DEFAULT_TOP_N,
          providers: Sequence[str] = PROVIDERS) -> dict:
    """Trả {top, excluded, by_question, by_point}. Chỉ mẫu cả hai bên status OK vào xếp hạng; còn lại vào excluded."""
    pa, pb = providers
    pairs, excluded = [], []
    for s in samples:
        r = results.get(s["id"], {})
        if _status(r.get(pa)) == "OK" and _status(r.get(pb)) == "OK":
            pairs.append((s, r[pa], r[pb], deviation(r[pa], r[pb])))
        else:
            excluded.append({"id": s["id"], "question_id": s.get("question_id", ""),
                             "status": {pa: _status(r.get(pa)), pb: _status(r.get(pb))}})
    # giảm dần theo lệch; hòa -> TECHNICAL trước (G9), rồi theo id
    pairs.sort(key=lambda t: (-t[3], 0 if t[0].get("question_type") == "TECHNICAL" else 1, t[0]["id"]))
    top = [{"rank": i + 1, "sample": s, "a": a, "b": b, "deviation": d}
           for i, (s, a, b, d) in enumerate(pairs[:max(top_n, 0)])]
    top_ids = {t["sample"]["id"] for t in top}

    by_question: Dict[str, dict] = {}
    by_point: Dict[tuple, dict] = {}
    for s, a, b, d in pairs:
        q = by_question.setdefault(s.get("question_id", ""), {
            "question_id": s.get("question_id", ""), "question_type": s.get("question_type", ""),
            "n": 0, "n_top": 0, "total_deviation": 0, "has_reference": bool(s.get("reference_answer"))})
        q["n"] += 1
        q["n_top"] += s["id"] in top_ids
        q["total_deviation"] += d
        if s.get("question_type") != "TECHNICAL" or not s.get("reference_answer"):
            continue
        pts = reference_points.parse(s["reference_answer"])
        va, vb = _verdicts(a, len(pts)), _verdicts(b, len(pts))
        for idx in sorted(set(va) & set(vb)):
            pt = by_point.setdefault((s["question_id"], idx), {
                "question_id": s["question_id"], "index": idx,
                "text": pts[idx - 1], "n": 0, "n_disagree": 0})
            pt["n"] += 1
            pt["n_disagree"] += va[idx] != vb[idx]
    for p in by_point.values():
        p["rate"] = p["n_disagree"] / p["n"]
    q_rows = sorted(by_question.values(), key=lambda q: (-q["n_top"], -q["total_deviation"], q["question_id"]))
    p_rows = sorted(by_point.values(), key=lambda p: (-p["rate"], -p["n_disagree"], p["question_id"], p["index"]))
    return {"top": top, "excluded": excluded, "by_question": q_rows, "by_point": p_rows}


def _review_row(t: dict, providers) -> List:
    s, a, b = t["sample"], t["a"], t["b"]
    has_ref = s.get("question_type") == "TECHNICAL" and bool(s.get("reference_answer"))
    n = len(reference_points.parse(s["reference_answer"])) if has_ref else None
    va, vb = _verdicts(a, n), _verdicts(b, n)
    verdicts = " | ".join(f"ý{i}: {providers[0]}={va[i]} / {providers[1]}={vb[i]}" for i in sorted(set(va) & set(vb)))
    return [t["rank"], s["id"], s.get("question_id", ""), s.get("question_type", ""),
            "" if has_ref else NO_REFERENCE_LABEL, s.get("question", ""), s.get("reference_answer") or "",
            _short(s.get("transcript", "")), _fmt_scores(a), _fmt_scores(b), t["deviation"], verdicts,
            _fmt_errors(a), _fmt_errors(b), _fmt_human(s.get("human")), _fmt_human(s.get("claude_blind")), "", ""]


def write(out_dir, samples, results, top_n: Optional[int] = None, providers: Sequence[str] = PROVIDERS,
          secrets: Sequence[str] = ()) -> dict:
    """Ghi review_list.csv, review_by_question.csv, review_by_point.csv, review_excluded.csv (utf-8-sig)."""
    from pathlib import Path
    out = Path(out_dir)
    data = build(samples, results, DEFAULT_TOP_N if top_n is None else top_n, providers)
    csvio.write_csv(out / "review_list.csv", REVIEW_HEADER, [_review_row(t, providers) for t in data["top"]], secrets)
    csvio.write_csv(out / "review_by_question.csv", QUESTION_HEADER, [
        [q["question_id"], q["question_type"], q["n"], q["n_top"], q["total_deviation"],
         "" if q["has_reference"] and q["question_type"] == "TECHNICAL" else NO_REFERENCE_LABEL]
        for q in data["by_question"]], secrets)
    csvio.write_csv(out / "review_by_point.csv", POINT_HEADER, [
        [p["question_id"], p["index"], p["text"], p["n"], p["n_disagree"], f"{p['rate']:.3f}"]
        for p in data["by_point"]], secrets)
    csvio.write_csv(out / "review_excluded.csv", EXCLUDED_HEADER, [
        [e["id"], e["question_id"], e["status"][providers[0]], e["status"][providers[1]]]
        for e in data["excluded"]], secrets)
    return data
