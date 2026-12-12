"""Sinh biến thể full / drop_i / swap_i (D6, D7). Tất định; không bao giờ ghi vào data/gold."""
import json
from pathlib import Path

from evalkit.port import reference_points
from evalkit.synth.assemble import assemble


def load_technical_questions(gold_path):
    """Đọc (chỉ đọc) gold, lấy mỗi question_id TECHNICAL một lần theo thứ tự xuất hiện."""
    seen = {}
    for line in Path(gold_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("question_type") == "TECHNICAL" and row["question_id"] not in seen:
            seen[row["question_id"]] = {
                "question_id": row["question_id"],
                "question": row["question"],
                "reference_answer": row["reference_answer"],
            }
    return list(seen.values())


def load_swaps(path):
    """Đọc swaps.json; trùng (question_id, point_index) là lỗi cấu hình."""
    swaps = json.loads(Path(path).read_text(encoding="utf-8"))
    keys = [(s["question_id"], s["point_index"]) for s in swaps]
    if len(keys) != len(set(keys)):
        raise ValueError("swaps.json có hai mục cùng question_id và point_index")
    return swaps


def _record(question, transcript, kind, index, missing, swapped, full):
    qid = question["question_id"]
    suffix = "" if index is None else f"-{index}"
    return {
        "id": f"syn-{qid}-{kind}{suffix}",
        "question_id": qid,
        "question_type": "TECHNICAL",
        "question": question["question"],
        "reference_answer": question["reference_answer"],
        "transcript": transcript,
        "expected": {"missing": missing, "swapped": swapped, "full": full},
        "source": {"question_id": qid, "point_index": index, "kind": kind},
    }


def build_variants(questions, swaps, override=None, seed=0):
    """Trả (danh sách biến thể, báo cáo). Chỉ số ý tính từ 0.

    Báo cáo: `swappable` (số ý hoán đổi được), `total_points`, `not_checkable` (ý không kiểm được hoán đổi, kèm lý do).
    """
    swap_by_key = {(s["question_id"], s["point_index"]): s for s in swaps}
    variants, not_checkable, total_points, swappable = [], [], 0, 0
    known = {q["question_id"] for q in questions}
    unknown = sorted({qid for qid, _ in swap_by_key if qid not in known})
    for q in questions:
        qid = q["question_id"]
        points = reference_points.parse(q["reference_answer"])
        total_points += len(points)
        full = assemble(qid, points, override, seed)
        variants.append(_record(q, full, "full", None, [], [], True))
        for i in range(len(points)):
            variants.append(_record(q, assemble(qid, points, override, seed, skip={i}), "drop", i, [i], [], False))
            entry = swap_by_key.get((qid, i))
            if entry is None:
                not_checkable.append({"question_id": qid, "point_index": i, "reason": "chưa có mục trong swaps.json"})
            elif entry["original"] not in full:
                not_checkable.append(
                    {"question_id": qid, "point_index": i, "reason": "chuỗi original không có trong transcript ghép"}
                )
            else:
                swapped = full.replace(entry["original"], entry["replacement"], 1)
                variants.append(_record(q, swapped, "swap", i, [], [i], False))
                swappable += 1
    # Mục swaps trỏ ý ngoài phạm vi (câu hỏi lạ hoặc chỉ số vượt số ý) cũng bị báo, không bỏ im lặng.
    valid = {(q["question_id"], i) for q in questions for i in range(len(reference_points.parse(q["reference_answer"])))}
    invalid = [
        {"question_id": qid, "point_index": i, "reason": "mục swaps.json không khớp câu hỏi/ý nào"}
        for (qid, i) in sorted(swap_by_key, key=str)
        if (qid, i) not in valid
    ]
    report = {
        "swappable": swappable,
        "total_points": total_points,
        "not_checkable": not_checkable,
        "invalid_swap_entries": invalid,
        "unknown_question_ids": unknown,
    }
    return variants, report


def write_variants(variants, out_dir):
    """Ghi `out_dir/synthetic.jsonl` (UTF-8, thứ tự cố định). Từ chối thư mục nằm trong data/gold (AC-27)."""
    out = Path(out_dir).resolve()
    if "gold" in out.parts and "data" in out.parts:
        raise ValueError(f"không ghi bộ tổng hợp vào data/gold: {out}")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "synthetic.jsonl"
    with target.open("w", encoding="utf-8", newline="\n") as f:
        for v in variants:
            f.write(json.dumps(v, ensure_ascii=False, sort_keys=True) + "\n")
    return target
