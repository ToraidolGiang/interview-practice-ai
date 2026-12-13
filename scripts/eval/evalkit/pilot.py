"""Pilot: chạy mẫu nhỏ để đo lượt gọi/token thật, ngoại suy cho toàn bộ bộ mẫu (AC-1, D2).

Giá trị chưa xác minh: định dạng `config.prices` giả định là
{provider: {"input_per_1m": số, "output_per_1m": số}} (đơn giá theo 1 triệu token); không có thì không in tiền.
"""

import json
import math
import random
import threading
import time
from collections import defaultdict
from typing import Callable, Dict, Iterable, List, Optional

from . import runner
from .budget import BudgetExhausted, CallBudget
from .config import Config
from .providers.http import HttpError

SAFETY_FACTOR = 1.3   # biên an toàn trên trần lượt gọi ngoại suy (giả định, Giang chỉnh nếu cần)
SAFETY_EXTRA = 10     # cộng thêm lượt cố định cho tổng trần


def load_gold(path) -> List[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def select_pilot_samples(gold: List[dict], n: int, seed: int) -> List[dict]:
    """n-1 mẫu TECHNICAL có question_id khác nhau + 1 mẫu loại khác (random.Random(seed))."""
    rng = random.Random(seed)
    by_q: Dict[str, List[dict]] = defaultdict(list)
    for s in gold:
        if s["question_type"] == "TECHNICAL":
            by_q[s["question_id"]].append(s)
    others = sorted((s for s in gold if s["question_type"] != "TECHNICAL"), key=lambda s: s["id"])
    n_tech = max(0, n - 1) if others else n
    qids = sorted(by_q)
    if len(qids) < n_tech:
        raise ValueError("Không đủ question_id TECHNICAL khác nhau cho pilot (%d < %d)" % (len(qids), n_tech))
    picked = [rng.choice(sorted(by_q[q], key=lambda s: s["id"])) for q in rng.sample(qids, n_tech)]
    if others and n > n_tech:
        picked.append(rng.choice(others))
    return picked


class UsageRecorder:
    """Bọc LlmPort: ghi lượt HTTP và token vào/ra thật theo kind; thấy 404 model thì chặn các lượt sau.

    http = tổng lượt HTTP; http_base = một lượt cho mỗi complete(); http_retry = lượt thừa do 429/503/timeout.
    latency = tổng giây thực của các complete() (gồm backoff/pacing trong http, không gồm chờ reserve).
    """

    def __init__(self, name: str, port, stop: threading.Event, not_found: list, clock=time.monotonic):
        self.name, self._port, self._stop, self._nf, self._clock = name, port, stop, not_found, clock
        self._lock = threading.Lock()
        self.stats = {k: {"http": 0, "http_base": 0, "http_retry": 0, "in": 0, "out": 0, "latency": 0.0}
                      for k in ("grade", "check")}

    def complete(self, call):
        if self._stop.is_set():
            raise BudgetExhausted(0)
        t0 = self._clock()
        try:
            raw = self._port.complete(call)
        except HttpError as e:
            with self._lock:
                st = self.stats[call.kind]
                st["http"] += e.http_calls
                st["http_base"] += 1
                st["http_retry"] += max(0, e.http_calls - 1)
                st["latency"] += self._clock() - t0
                if e.code == "HTTP_404":
                    self._nf.append((self.name, call.model, call.kind))
                    self._stop.set()
            raise
        with self._lock:
            st = self.stats[call.kind]
            st["http"] += raw.http_calls
            st["http_base"] += 1
            st["http_retry"] += max(0, raw.http_calls - 1)
            st["latency"] += self._clock() - t0
            st["in"] += int((raw.usage or {}).get("in", 0))
            st["out"] += int((raw.usage or {}).get("out", 0))
        return raw


def extrapolate(stats: dict, n_pilot: int, n_tech_pilot: int, total: int, total_tech: int) -> dict:
    """Ngoại suy theo từng kind: lượt chấm chia theo mọi mẫu, lượt kiểm lỗi chia theo mẫu TECHNICAL."""
    out = {"http": 0.0, "in": 0.0, "out": 0.0, "latency": 0.0}
    for kind, scale_n, scale_total in (("grade", n_pilot, total), ("check", n_tech_pilot, total_tech)):
        if scale_n <= 0:
            continue
        st = stats[kind]
        # chỉ ngoại suy lượt gốc: retry 429/503 không đưa vào (T15); stats cũ không có http_base thì dùng http
        out["http"] += st.get("http_base", st["http"]) / scale_n * scale_total
        for f in ("in", "out", "latency"):
            out[f] += st.get(f, 0) / scale_n * scale_total
    return out


def min_seconds(e: dict, lim, concurrency: int) -> Optional[float]:
    """Thời gian tối thiểu cho một provider: max(token/tpm, lượt/rpm, độ trễ quan sát/concurrency); chỉ đại lượng có số."""
    parts = []
    if lim.tokens_per_minute:
        parts.append((e["in"] + e["out"]) / lim.tokens_per_minute * 60.0)
    if lim.requests_per_minute:
        parts.append(e["http"] / lim.requests_per_minute * 60.0)
    if e.get("latency", 0) > 0:
        parts.append(e["latency"] / max(1, concurrency))
    return max(parts) if parts else None


def fmt_duration(sec: float) -> str:
    m, s = divmod(int(math.ceil(sec)), 60)
    h, m = divmod(m, 60)
    return "%d giờ %d phút %d giây" % (h, m, s) if h else "%d phút %d giây" % (m, s)


def run_pilot(samples: List[dict], providers: Dict[str, dict], out_dir, budget: CallBudget, cfg: Config,
              total: int, total_tech: int, secrets: Iterable[str] = (), say: Callable = print, pacers=None) -> int:
    """Trả mã thoát: 0 ok, 2 phát hiện 404 model, 4 hết ngân sách giữa chừng."""
    stop, not_found = threading.Event(), []
    recs = {n: UsageRecorder(n, p["port"], stop, not_found) for n, p in providers.items()}
    wrapped = {n: dict(p, port=recs[n]) for n, p in providers.items()}
    res = runner.run(samples, wrapped, out_dir, budget, cfg.concurrency, 1, True, secrets,
                     limits=cfg.limits if pacers is not None else None, pacers=pacers)
    state = res["state"]
    n, n_tech = len(samples), sum(1 for s in samples if s["question_type"] == "TECHNICAL")

    say("PILOT: %d mẫu (%d TECHNICAL), %d lượt HTTP thật đã dùng / trần %d" % (n, n_tech, budget.used, budget.max_calls))
    if not_found:
        for name, model, kind in not_found:
            say("LỖI: model '%s' (%s, lượt %s) trả 404 - dừng pilot. KHÔNG tự đổi model; "
                "kiểm biến môi trường model hoặc tên model." % (model, name, kind))
        return 2

    est_total = 0.0
    retry_seen = 0
    secs = []
    for name, rec in recs.items():
        s = rec.stats
        c = state["counts"][name]
        err = sum(c["ERROR"].values())
        say("[%s] lượt HTTP: chấm %d, kiểm lỗi %d | token vào %d, ra %d | INVALID %.0f%%, ERROR %.0f%% (%d mẫu)" % (
            name, s["grade"]["http"], s["check"]["http"], s["grade"]["in"] + s["check"]["in"],
            s["grade"]["out"] + s["check"]["out"], 100.0 * c["INVALID"] / n, 100.0 * err / n, n))
        if not state["complete"]:
            continue
        e = extrapolate(s, n, n_tech, total, total_tech)
        est_total += e["http"]
        retry_seen += s["grade"].get("http_retry", 0) + s["check"].get("http_retry", 0)
        sec = min_seconds(e, cfg.limits_for(name), cfg.limits_for(name).concurrency if pacers is not None else cfg.concurrency)
        if sec is not None:
            secs.append(sec)
        say("[%s] ngoại suy %d mẫu (%d TECHNICAL): ~%d lượt HTTP, ~%d token vào, ~%d token ra" % (
            name, total, total_tech, math.ceil(e["http"]), math.ceil(e["in"]), math.ceil(e["out"])))
        price = cfg.prices.get(name)
        if price and "input_per_1m" in price and "output_per_1m" in price:
            cost = e["in"] / 1e6 * price["input_per_1m"] + e["out"] / 1e6 * price["output_per_1m"]
            say("[%s] chi phí ước lượng ~%.4f (theo config.prices; chưa xác minh bảng giá)" % (name, cost))
        else:
            say("[%s] chưa có đơn giá trong config.prices: chỉ báo token, chưa xác minh bảng giá." % name)

    if not state["complete"]:
        say("Pilot chưa hoàn tất: hết ngân sách --max-calls; không ngoại suy. Tăng --max-calls rồi chạy lại.")
        return runner.EXIT_INCOMPLETE
    say("retry quan sát: %d lượt (không đưa vào ngoại suy)" % retry_seen)
    if secs:
        say("thời gian ước tính tối thiểu cho %d mẫu: %s (hai provider chạy song song; chưa tính chờ Retry-After/hạn mức ngày)"
            % (total, fmt_duration(max(secs))))
    else:
        say("thời gian ước tính tối thiểu cho %d mẫu: không xác định (chưa có hạn mức)" % total)
    allowance = math.ceil(est_total * cfg.retry_allowance)
    ceiling = math.ceil(est_total * SAFETY_FACTOR) + SAFETY_EXTRA + allowance
    say("GỢI Ý --max-calls cho `run` (--repeat 1, mọi provider; lượt gốc ngoại suy x%.1f + %d + phụ cấp retry %.0f%% = %d): %d. "
        "Với --repeat K nhân K. Ngoại suy thô từ %d mẫu." % (
            SAFETY_FACTOR, SAFETY_EXTRA, 100 * cfg.retry_allowance, allowance, ceiling, n))
    return 0
