"""Điểm vào dòng lệnh: python scripts/eval/cli.py <pilot|run|check-sync|report|synth> ...

Mã thoát: 0 ok, 2 tham số/khóa/thiếu --max-calls/lỗi vận hành, 3 bản port lệch, 4 chưa hoàn tất (hết ngân sách).
"""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import json  # noqa: E402

from evalkit import ablation, pacing, pilot, runner, safety, secrets, sync_check  # noqa: E402
from evalkit.budget import CallBudget  # noqa: E402
from evalkit.config import load_config  # noqa: E402
from evalkit.output import report as report_mod  # noqa: E402
from evalkit.providers import gemini, groq  # noqa: E402
from evalkit.synth import assemble, variants as synth_variants  # noqa: E402

REPO_ROOT = HERE.parent.parent
DEFAULT_GOLD = REPO_ROOT / "data" / "gold" / "gold_v1.jsonl"
DEFAULT_OUT = "data/eval"
SUBCOMMANDS = ("pilot", "run", "check-sync", "report", "synth")
EXIT_OK, EXIT_ERROR, EXIT_DRIFT = 0, 2, 3
_MODELS = {"gemini": gemini.models_from_env, "groq": groq.models_from_env}


def default_factory(names, keys, budget, cfg, env):
    """Dựng provider thật. Test tiêm hàm khác cùng chữ ký để không có mạng."""
    cls = {"gemini": gemini.GeminiProvider, "groq": groq.GroqProvider}
    return {n: {"port": cls[n](keys[n], budget, cfg.for_provider(n)), "models": _MODELS[n](env)} for n in names}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python scripts/eval/cli.py",
                                     description="Bộ đo hội đồng LLM (Gemini + Groq)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check-sync", help="So bản port với SOURCE_PIN.md (0 khớp, 3 lệch, 2 lỗi)")
    for name, helptext in (("pilot", "Chạy mẫu nhỏ, đo lượt gọi/token, ngoại suy"),
                           ("run", "Chạy toàn bộ mẫu vàng (--max-calls bắt buộc)")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--providers", default="gemini,groq")
        p.add_argument("--out-dir", default=DEFAULT_OUT)
        p.add_argument("--max-calls", type=int, default=None,
                       help="trần số lượt HTTP thật" + (" (bắt buộc)" if name == "run" else " (tùy chọn)"))
        p.add_argument("--config", default=None)
        p.add_argument("--allow-stale-port", action="store_true", help="BỎ QUA chặn khi port lệch (có cảnh báo)")
        if name == "run":
            p.add_argument("--repeat", type=int, default=1)
            p.add_argument("--refresh", action="store_true")
            p.add_argument("--limit", type=int, default=None, help="chỉ chạy N mẫu đầu (chạy thử)")
            p.add_argument("--ablation", default=None, choices=list(ablation.MODES) + ["all"],
                           help="ablation AC-17: direct=chấm thẳng, points=+đối chiếu ý, quote=+quote, check=+kiểm lỗi "
                           "(= chạy đầy đủ), all=cả 4 (check trước để nạp cache, 3 cấu hình còn lại đọc cache). "
                           "Kết quả vào <out-dir>/ablation/<cấu hình>; không đặt = chạy thường")
            p.add_argument("--subset", type=int, default=None, help="chạy tập con N mẫu tất định, phân tầng theo loại "
                           "câu (cùng tập cho mọi cấu hình); chọn N theo quota, không dùng chung với --limit")
            p.add_argument("--input", default=None, help="chấm file jsonl (vd bộ cấu tạo từ `synth`) thay cho gold; "
                           "kết quả/cache vào <out-dir>/%s để không đè kết quả gold" % report_mod.SYNTH_RUN_DIR)
    rp = sub.add_parser("report", help="Sinh report.md + CSV từ results/<provider>.jsonl đã có (không gọi API)")
    rp.add_argument("--out-dir", default=DEFAULT_OUT)
    rp.add_argument("--providers", default="gemini,groq")
    rp.add_argument("--config", default=None)
    rp.add_argument("--top-n", type=int, default=None, help="số câu lệch xuất cho người rà (mặc định theo config)")
    sp = sub.add_parser("synth", help="Sinh bộ kiểm thử cấu tạo vào <out-dir>/synthetic (không gọi API)")
    sp.add_argument("--out-dir", default=DEFAULT_OUT)
    sp.add_argument("--override", default=None, help="override.json {question_id: {point_index: text}}")
    sp.add_argument("--swaps", default=str(report_mod.DEFAULT_SWAPS))
    return parser


def main(argv=None, *, factory=None, env=None, check_sync=None, gold_path=None, env_path=".env") -> int:
    safety.setup_utf8_console()
    args = build_parser().parse_args(argv)
    sync = check_sync or sync_check.run_check
    if args.command == "check-sync":
        return sync()
    if args.command == "report":
        return _report(args, sync, gold_path or DEFAULT_GOLD, env, env_path)
    if args.command == "synth":
        return _synth(args, gold_path or DEFAULT_GOLD)
    return _run_like(args, factory or default_factory, env, sync, gold_path or DEFAULT_GOLD, env_path)


def _report(args, sync, gold_path, env, env_path) -> int:
    names = [n.strip() for n in args.providers.split(",") if n.strip()]
    if len(names) != 2 or any(n not in secrets.PROVIDER_KEYS for n in names):
        print("LỖI: --providers cần đúng 2 provider trong: %s." % ", ".join(secrets.PROVIDER_KEYS), file=sys.stderr)
        return EXIT_ERROR
    lines = []
    code = sync(out=lines.append)
    if code != EXIT_OK:
        print("CẢNH BÁO LỚN: check-sync mã %s; báo cáo vẫn được sinh kèm cảnh báo ở đầu." % code, file=sys.stderr)
    known = []
    try:
        env = env if env is not None else secrets.load_env(".env")
        known = [v for k, v in env.items() if k in secrets.PROVIDER_KEYS.values() and v]
        cfg = load_config(args.config)
        res = report_mod.generate(args.out_dir, cfg, names, gold_path=gold_path, sync_code=code,
                                  sync_lines=lines, top_n=args.top_n, secrets=known)
    except (OSError, ValueError) as e:
        print(secrets.redact("LỖI báo cáo: %s" % e, known), file=sys.stderr)
        return EXIT_ERROR
    print("report: đã ghi %s" % res["report"])
    return EXIT_OK


def _synth(args, gold_path) -> int:
    try:
        questions = synth_variants.load_technical_questions(gold_path)
        swaps = synth_variants.load_swaps(args.swaps)
        override = assemble.load_override(args.override)
        variants, rep = synth_variants.build_variants(questions, swaps, override)
        target = synth_variants.write_variants(variants, Path(args.out_dir) / report_mod.SYNTH_DIR)
        (target.parent / report_mod.SYNTH_REPORT_FILE).write_text(
            json.dumps(rep, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    except (OSError, ValueError, KeyError) as e:
        print("LỖI synth: %s" % e, file=sys.stderr)
        return EXIT_ERROR
    kinds = {k: sum(1 for v in variants if v["source"]["kind"] == k) for k in ("full", "drop", "swap")}
    print("synth: %d biến thể (full %d, drop %d, swap %d); ý hoán đổi kiểm được %d/%d ý; không kiểm được %d. Ghi %s" % (
        len(variants), kinds["full"], kinds["drop"], kinds["swap"], rep["swappable"], rep["total_points"],
        len(rep["not_checkable"]), target))
    for bad in rep["invalid_swap_entries"]:
        print("CẢNH BÁO: %s" % bad, file=sys.stderr)
    return EXIT_OK


def _ablation_modes(choice):
    """Danh sách cấu hình cần chạy. 'all': check trước (đủ lượt gọi, nạp cache), rồi các cấu hình đọc cache."""
    if choice == "all":
        return [ablation.CHECK, ablation.QUOTE, ablation.POINTS, ablation.DIRECT]
    return [choice]


def _run_like(args, factory, env, sync, gold_path, env_path) -> int:
    known = []  # khóa đã nạp, dùng để che mọi dòng in ra

    def say(msg, err=False):
        print(secrets.redact(msg, known), file=sys.stderr if err else sys.stdout)

    if args.command == "run" and args.max_calls is None:
        say("LỖI: `run` bắt buộc có --max-calls N (trần số lượt HTTP). Chạy `pilot` để lấy gợi ý.", err=True)
        return EXIT_ERROR
    if args.max_calls is not None and args.max_calls < 0:
        say("LỖI: --max-calls phải >= 0.", err=True)
        return EXIT_ERROR
    names = [n.strip() for n in args.providers.split(",") if n.strip()]
    bad = [n for n in names if n not in secrets.PROVIDER_KEYS]
    if not names or bad or (args.command == "run" and (args.repeat < 1 or (args.limit is not None and args.limit < 1)
                                                  or (args.subset is not None and (args.subset < 1 or args.limit)))):
        say("LỖI: tham số không hợp lệ (provider: %s; --repeat >= 1; --limit >= 1; --subset >= 1 và không đi cùng --limit)." % ", ".join(secrets.PROVIDER_KEYS), err=True)
        return EXIT_ERROR

    code = sync(out=lambda m: say(m, err=True))
    if code != EXIT_OK:
        if code == EXIT_DRIFT and args.allow_stale_port:
            say("!" * 70 + "\nCẢNH BÁO LỚN: bản port LỆCH nguồn Java; kết quả có thể KHÔNG đại diện cho "
                "backend. Chạy vì có --allow-stale-port.\n" + "!" * 70, err=True)
        else:
            return code

    env = env if env is not None else secrets.load_env(env_path)
    try:
        keys = secrets.require_keys(env, names)
    except secrets.MissingKeysError as e:
        say("LỖI: thiếu khóa API: %s (biến %s)." % (", ".join(e.providers),
            ", ".join(secrets.PROVIDER_KEYS[p] for p in e.providers)), err=True)
        return EXIT_ERROR
    known.extend(keys.values())

    try:
        cfg = load_config(args.config)
        gold = pilot.load_gold(gold_path)
        out_dir = args.out_dir
        if getattr(args, "input", None):
            gold = pilot.load_gold(args.input)
            out_dir = str(Path(args.out_dir) / report_mod.SYNTH_RUN_DIR)
        safety.ensure_cache_ignored(out_dir)
        if args.command == "pilot":
            samples = pilot.select_pilot_samples(gold, cfg.pilot_n, cfg.bootstrap_seed)
        else:
            samples = gold[:args.limit] if args.limit else gold
            if args.subset:
                samples = ablation.select_subset(gold, args.subset, cfg.bootstrap_seed)
        max_calls = args.max_calls if args.max_calls is not None else len(samples) * len(names) * 4
        budget = CallBudget(max_calls)
        providers = factory(names, keys, budget, cfg, env)
        pacers = pacing.build_pacers(cfg, names)
        if args.command == "pilot":
            return pilot.run_pilot(samples, providers, out_dir, budget, cfg, len(gold),
                                   sum(1 for s in gold if s["question_type"] == "TECHNICAL"), known, say,
                                   pacers=pacers)
        modes = _ablation_modes(args.ablation)
        if args.ablation or args.subset:
            say("ablation: %d mẫu, cấu hình: %s; cận trên lượt HTTP mới khi cache trống (chưa tính thử lại, 4 cấu "
                "hình dùng chung cache): %d; trần --max-calls: %s." % (
                    len(samples), ", ".join(m or "thường" for m in modes),
                    ablation.estimate_calls(samples, len(names)) * args.repeat, max_calls))
        for mode in modes:
            res = runner.run(samples, providers, out_dir, budget, cfg.concurrency, args.repeat, args.refresh, known,
                             limits=cfg.limits, pacers=pacers, ablation=mode or ablation.DEFAULT_MODE)
            if mode:
                say("ablation %s: %s" % (mode, ablation.LABELS[mode]))
            if res["exit_code"] != runner.EXIT_OK:
                break
    except (OSError, ValueError) as e:
        say("LỖI vận hành: %s" % e, err=True)
        return EXIT_ERROR
    st = res["state"]
    say("run: xong %d, còn %d, %d/%d lượt HTTP. Kết quả trong %s" % (
        st["done"], st["remaining"], st["http_calls"], st["max_calls"], out_dir))
    if res["exit_code"] == runner.EXIT_INCOMPLETE:
        reason = st.get("reason") or ""
        if "budget_exhausted" in reason:
            say("CHƯA HOÀN TẤT: hết ngân sách --max-calls (state.json). Chạy lại với --max-calls lớn hơn để tiếp tục từ cache.", err=True)
        if "daily_quota" in reason:
            say("CHƯA HOÀN TẤT: hạn mức ngày của nhà cung cấp có vẻ đã cạn (state.json: %s). Chạy lại sau để tiếp tục từ cache." % reason, err=True)
    if st.get("has_errors"):
        for n, k in sorted(st["error_counts"].items()):
            if not k:
                continue
            cn = st["counts"][n]
            codes = ", ".join("%s=%d" % kv for kv in cn["ERROR"].items())
            say("CẢNH BÁO: %s có %d mẫu ERROR (%s). ERROR không vào cache: chạy lại `run` để thử lại các mẫu này. "
                "Mã thoát 0 không có nghĩa mọi mẫu thành công; xem state.json." % (n, k, codes), err=True)
            if k == cn["OK"] + cn["INVALID"] + k:
                say("CẢNH BÁO MẠNH: MỌI mẫu của %s đều ERROR; nguyên nhân thường gặp: khóa sai/hết hạn, "
                    "hết hạn mức hoặc model không tồn tại. Kiểm tra trước khi dùng kết quả." % n, err=True)
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
