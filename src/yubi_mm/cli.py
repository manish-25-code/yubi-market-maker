from __future__ import annotations

import argparse
import csv
import os
import sys
import time

from .benchmark import CANDIDATE, run_benchmark, run_episode
from .charts import make_charts
from .exchange import Exchange
from .report import adversarial_gates, write_reports
from .scenarios import SCENARIOS, build_plan, plan_from_csv
from .types import MarketConfig


def _write_log(log, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader(); w.writerows(log)


def cmd_simulate(a):
    cfg = MarketConfig(horizon=a.horizon)
    plan = build_plan(SCENARIOS[a.scenario], cfg.horizon, a.seed)
    res = run_episode(plan, a.seed, cfg, record=CANDIDATE)
    _write_log(res.log, a.out)
    r = res.results[CANDIDATE]
    print(f"[{a.scenario} seed={a.seed}] PnL={r.pnl:.2f} maxDD={r.max_drawdown:.2f} max|pos|={r.max_abs_pos} fills={r.n_fills} -> {a.out}")


def cmd_replay(a):
    plan = plan_from_csv(a.data)
    cfg = MarketConfig(horizon=len(plan.value))
    res = run_episode(plan, 0, cfg)
    for nm, r in res.results.items():
        print(f"{nm:14s} PnL={r.pnl:9.2f} maxDD={r.max_drawdown:8.2f} max|pos|={r.max_abs_pos}")


def _benchmark(seeds, horizon, outdir, with_charts=True):
    t0 = time.time()
    cfg = MarketConfig(horizon=horizon)
    rep = run_benchmark(list(range(seeds)), cfg, keep_curves=True)
    logs = {}
    for sc in ("flash_crash",):
        logs[sc] = run_episode(build_plan(SCENARIOS[sc], horizon, 0), 0, cfg, record=CANDIDATE).log
    dt = time.time() - t0
    files = write_reports(rep, outdir, dt)
    if with_charts:
        files += make_charts(rep, logs, os.path.join(outdir, "charts"))
    return rep, files, dt, cfg


def cmd_benchmark(a):
    rep, files, dt, _ = _benchmark(a.seeds, a.horizon, a.out)
    print(f"benchmark done in {dt:.1f}s; wrote:\n  " + "\n  ".join(files))


def cmd_adversarial(a):
    rep, _, dt, cfg = _benchmark(a.seeds, a.horizon, a.out, with_charts=False)
    return _print_gates(rep, cfg)


def _print_gates(rep, cfg):
    ok = True
    for g in adversarial_gates(rep, cfg.position_limit):
        print(("PASS " if g["ok"] else "FAIL ") + g["name"])
        ok &= g["ok"]
    return 0 if ok else 1


def cmd_all(a):
    t0 = time.time()
    cfg = MarketConfig(horizon=a.horizon)
    # 1) sample market data (candidate tick log on the combined stress scenario)
    sample = os.path.join(a.data_dir, "sample_market_data.csv")
    res = run_episode(build_plan(SCENARIOS["combined_stress"], cfg.horizon, 0), 0, cfg, record=CANDIDATE)
    _write_log(res.log, sample)
    print(f"sample data -> {sample} ({len(res.log)} ticks)")
    # 2) benchmark + reports + charts
    rep, files, dt, _ = _benchmark(a.seeds, a.horizon, a.out)
    print(f"benchmark ({a.seeds} seeds x {len(SCENARIOS)} scenarios) in {dt:.1f}s")
    for f in files:
        print("  wrote", f)
    # 3) replay of the sample data
    plan = plan_from_csv(sample)
    rr = run_episode(plan, 0, MarketConfig(horizon=len(plan.value)))
    print("replay of sample data:", {k: round(v.pnl, 1) for k, v in rr.results.items()})
    # 4) adversarial gates
    print("adversarial gates:")
    code = _print_gates(rep, cfg)
    total = time.time() - t0
    print(f"TOTAL RUNTIME {total:.1f}s (budget 180s) -> {'OK' if total < 180 else 'OVER BUDGET'}")
    return code or (0 if total < 180 else 2)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="yubi-mm", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simulate"); s.add_argument("--scenario", default="calm", choices=list(SCENARIOS))
    s.add_argument("--seed", type=int, default=0); s.add_argument("--horizon", type=int, default=1500)
    s.add_argument("--out", default="data/episode.csv"); s.set_defaults(f=cmd_simulate)
    s = sub.add_parser("replay"); s.add_argument("--data", required=True); s.set_defaults(f=cmd_replay)
    for name, fn in (("benchmark", cmd_benchmark), ("adversarial", cmd_adversarial), ("all", cmd_all)):
        s = sub.add_parser(name); s.add_argument("--seeds", type=int, default=20)
        s.add_argument("--horizon", type=int, default=1500); s.add_argument("--out", default="reports")
        if name == "all":
            s.add_argument("--data-dir", default="data")
        s.set_defaults(f=fn)
    a = ap.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())
