"""Ablation 4 cấu hình tích lũy (AC-17): chấm thẳng -> + đối chiếu ý -> + quote -> + kiểm lỗi.

Cả 4 cấu hình dùng CÙNG lượt gọi chấm (cùng prompt, cùng khóa cache) và chỉ khác bước xử lý sau đó, nên chạy cấu hình
đầy đủ (`check`) một lần là 3 cấu hình còn lại đọc từ cache, không tốn thêm lượt HTTP.
"""

import random
from pathlib import Path
from typing import List

DIRECT, POINTS, QUOTE, CHECK = "direct", "points", "quote", "check"
MODES = (DIRECT, POINTS, QUOTE, CHECK)  # thứ tự tích lũy
DEFAULT_MODE = CHECK  # hành vi chạy bình thường (backend đầy đủ)
LABELS = {
    DIRECT: "chấm thẳng: điểm các tiêu chí đúng như LLM trả, không đối chiếu ý, không kiểm quote, không kiểm lỗi",
    POINTS: "+ đối chiếu ý: CORRECTNESS tính lại từ verdict từng ý (chưa kiểm quote)",
    QUOTE: "+ quote: hạ bậc ý/tiêu chí có quote không nằm trong transcript, quá nửa quote sai là INVALID",
    CHECK: "+ kiểm lỗi: thêm lượt kiểm lỗi kiến thức (chỉ TECHNICAL có ý), mỗi lỗi có căn cứ trừ điểm",
}
SUBDIR = "ablation"


def results_dir(out_dir, mode: str) -> Path:
    """Thư mục kết quả riêng của một cấu hình ablation (cache vẫn dùng chung ở <out_dir>/cache)."""
    if mode not in MODES:
        raise ValueError("cấu hình ablation không hợp lệ: %r (chọn: %s)" % (mode, ", ".join(MODES)))
    return Path(out_dir) / SUBDIR / mode


def select_subset(samples: List[dict], n: int, seed: int) -> List[dict]:
    """Tập con tất định, phân tầng theo question_type (vòng tròn qua các loại), giữ thứ tự gốc. Cùng seed -> cùng tập,
    nên mọi cấu hình và mọi lần chạy lại thấy đúng cùng mẫu (điều kiện của AC-17)."""
    if n >= len(samples):
        return list(samples)
    groups = {}
    for s in samples:
        groups.setdefault(s["question_type"], []).append(s["id"])
    rng = random.Random(seed)
    queues = {}
    for t in sorted(groups):
        ids = sorted(groups[t])
        rng.shuffle(ids)
        queues[t] = ids
    chosen = set()
    while len(chosen) < n:
        for t in sorted(queues):
            if queues[t] and len(chosen) < n:
                chosen.add(queues[t].pop())
    return [s for s in samples if s["id"] in chosen]


def estimate_calls(samples: List[dict], n_providers: int) -> int:
    """Cận trên số lượt HTTP mới khi cache trống, chưa tính thử lại: 1 lượt chấm/mẫu + 1 lượt kiểm lỗi/mẫu TECHNICAL
    có ý. Dùng để chọn --subset theo quota; 4 cấu hình dùng chung cache nên chỉ tính một lần."""
    from .port import reference_points
    per = sum(1 + (1 if s["question_type"] == "TECHNICAL" and reference_points.parse(s.get("reference_answer")) else 0)
              for s in samples)
    return per * n_providers
