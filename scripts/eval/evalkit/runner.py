"""Chạy mẫu x provider x repeat với ThreadPool, ngân sách dùng chung, resume qua cache (AC-2, AC-14, AC-17, AC-24)."""

import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Iterable, List, Optional

from . import ablation as ablation_mod, safety
from .budget import BudgetExhausted, CallBudget
from .cache import Cache
from .pacing import DailyQuotaExceeded, PacedPort
from .pipeline import SampleGrader

EXIT_OK = 0
EXIT_INCOMPLETE = 4


def _write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class _CacheOnlyPort:
    """Cổng không mạng: chỉ để SampleGrader đọc cache khi provider đã dừng (hạn mức ngày)."""

    def __init__(self, name):
        self._name = name

    def complete(self, call):
        raise DailyQuotaExceeded(self._name)


def run(samples: List[dict], providers: Dict[str, dict], out_dir, budget: CallBudget,
        concurrency: int = 2, repeat: int = 1, refresh: bool = False, secrets: Iterable[str] = (),
        limits: Optional[dict] = None, pacers: Optional[dict] = None,
        ablation: str = ablation_mod.DEFAULT_MODE) -> dict:
    """providers: {tên: {"port": LlmPort, "models": {"grade":..., "check":...}}}.

    Trả {"exit_code", "state"}. Hết ngân sách: ngừng nhận việc mới, đợi lượt đang chạy, ghi state complete=false, mã 4.
    Không truyền limits/pacers: hành vi cũ (một pool, `concurrency` toàn cục). Có truyền (T15): mỗi provider một pool
    riêng, song song giữa các provider; limits {tên: ProviderLimits} cho concurrency (mặc định 1), pacers {tên: Pacer}
    bọc port bằng PacedPort. DailyQuotaExceeded chỉ dừng provider đó (reason "daily_quota:<tên>").
    """
    safety.ensure_cache_ignored(out_dir)
    # Ablation khác mặc định: kết quả/state vào <out_dir>/ablation/<cấu hình>, cache vẫn dùng chung ở out_dir.
    res_dir = out_dir if ablation == ablation_mod.DEFAULT_MODE else ablation_mod.results_dir(out_dir, ablation)
    secrets = list(secrets)
    caches = {n: Cache(out_dir, n, secrets) for n in providers}
    paced = limits is not None or pacers is not None
    ports = {n: (PacedPort(p["port"], pacers[n]) if pacers and n in pacers else p["port"]) for n, p in providers.items()}
    graders = {}
    tasks = []  # (provider, repeat_index, sample_index)
    for name, p in providers.items():
        for r in range(repeat):
            graders[(name, r)] = SampleGrader(name, ports[name], p["models"], caches[name], r, refresh,
                                              ablation_mode=ablation)
            for i in range(len(samples)):
                tasks.append((name, r, i))

    cache_only = {(n, r): SampleGrader(n, _CacheOnlyPort(n), providers[n]["models"], caches[n], r, refresh,
                            ablation_mode=ablation)
                  for (n, r) in graders}
    stop = threading.Event()
    daily_stopped: Dict[str, threading.Event] = {n: threading.Event() for n in providers}
    budget_hit = threading.Event()
    internal_stopped: List[str] = []  # provider gặp lỗi hạ tầng ghi file
    done: Dict[tuple, dict] = {}
    lock = threading.Lock()

    def internal_error(task, exc):
        # Chỉ ghi tên kiểu ngoại lệ: nội dung có thể chứa đường dẫn/khóa.
        name, _, i = task
        row = {"id": samples[i].get("id"), "status": "ERROR_INTERNAL", "error_type": type(exc).__name__,
               "criteria": [], "offTopic": False, "injectionSuspected": False, "points": [], "errors": [],
               "quoteInvalid": 0, "downgradedToTwo": 0, "correctness": None, "total": None,
               "attempts": 0, "checkFailed": False}
        with lock:
            done[task] = row
            if isinstance(exc, OSError):
                if name not in internal_stopped:
                    internal_stopped.append(name)
                stop.set()

    def work(task):
        name, r, i = task
        if stop.is_set():
            return
        try:
            if daily_stopped[name].is_set():
                # Provider đã dừng: vẫn lấy kết quả có sẵn trong cache (không gọi mạng), mẫu thiếu cache thì bỏ qua.
                res = cache_only[(name, r)].grade(samples[i])
            else:
                res = graders[(name, r)].grade(samples[i])
        except BudgetExhausted:
            budget_hit.set()
            stop.set()
            return
        except DailyQuotaExceeded:
            daily_stopped[name].set()
            return
        except (RecursionError, Exception) as e:  # lỗi ngoài dự kiến: không để run chết mà mất state/results
            internal_error(task, e)
            return
        with lock:
            done[task] = res

    if not paced:
        with ThreadPoolExecutor(max_workers=max(1, concurrency)) as ex:
            list(ex.map(work, tasks))
    else:
        pools = {n: ThreadPoolExecutor(max_workers=max(1, limits[n].concurrency if limits and n in limits else 1))
                 for n in providers}
        try:
            futures = [pools[t[0]].submit(work, t) for t in tasks]
            for f in futures:
                f.result()
        finally:
            for ex in pools.values():
                ex.shutdown(wait=True)

    counts = {}
    for name in providers:
        rows = []
        for r in range(repeat):
            for i in range(len(samples)):
                res = done.get((name, r, i))
                if res is not None:
                    rows.append(dict(res, provider=name, repeat=r, **({} if ablation == ablation_mod.DEFAULT_MODE else {"ablation": ablation})))
        _write_text(safety.resolve_inside(res_dir, "results", name + ".jsonl"),
                    "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
        c = Counter(x["status"] for x in rows)
        counts[name] = {"OK": c.get("OK", 0), "INVALID": c.get("INVALID", 0),
                        "ERROR": {k: v for k, v in sorted(c.items()) if k.startswith("ERROR_")},
                        "skipped_cache_lines": caches[name].skipped_lines}

    incomplete = len(done) < len(tasks)
    reasons = (["budget_exhausted"] if budget_hit.is_set() else [])         + ["daily_quota:" + n for n in providers if daily_stopped[n].is_set()]         + ["internal_error:" + n for n in internal_stopped]
    if incomplete and not reasons:
        reasons = ["budget_exhausted"]
    error_counts = {n: sum(counts[n]["ERROR"].values()) for n in providers}
    state = {"complete": not incomplete, "reason": ",".join(reasons) if incomplete else None,
             "done": len(done), "remaining": len(tasks) - len(done),
             "http_calls": budget.used, "max_calls": budget.max_calls, "counts": counts,
             "has_errors": any(error_counts.values()), "error_counts": error_counts}
    _write_text(safety.resolve_inside(res_dir, "state.json"),
                json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return {"exit_code": EXIT_INCOMPLETE if incomplete else EXIT_OK, "state": state}
