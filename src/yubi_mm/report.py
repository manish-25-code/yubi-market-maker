from __future__ import annotations

import csv
import json
import os
from typing import List

from .benchmark import CANDIDATE


def write_reports(report: dict, outdir: str, runtime_s: float) -> List[str]:
    os.makedirs(outdir, exist_ok=True)
    jpath = os.path.join(outdir, "benchmark.json")
    slim = {k: v for k, v in report.items() if k not in ("rows", "curves")}
    with open(jpath, "w") as f:
        json.dump(slim, f, indent=2)
    cpath = os.path.join(outdir, "results_by_seed.csv")
    with open(cpath, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(report["rows"][0]))
        w.writeheader(); w.writerows(report["rows"])
    lines = [f"# Benchmark report", "",
             f"Seeds: {report['seeds'][0]}..{report['seeds'][-1]} ({len(report['seeds'])} episodes/scenario), "
             f"{report['horizon']} ticks/episode, position limit {report['position_limit']}, runtime {runtime_s:.1f}s.", "",
             "All numbers come from the **self-built simulator** (see README: assumptions). They are not official Yubi results.", ""]
    sc = report["scenarios"]
    names = list(next(iter(sc.values())))
    lines += ["## Average over scenarios", "", "| participant | mean PnL | mean max-DD | scenarios won (seed-wins) |", "|---|---:|---:|---:|"]
    for nm in names:
        mp = sum(sc[s][nm]["mean_pnl"] for s in sc) / len(sc)
        dd = sum(sc[s][nm]["mean_max_dd"] for s in sc) / len(sc)
        wn = sum(sc[s][nm]["wins"] for s in sc)
        lines.append(f"| {nm} | {mp:.1f} | {dd:.1f} | {wn} |")
    lines.append("")
    for s, d in sc.items():
        lines += [f"## {s}", "", "| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for nm, v in d.items():
            lines.append(f"| {nm} | {v['mean_pnl']:.1f} | {v['std_pnl']:.1f} | {v['worst_pnl']:.1f} | {v['score']:.2f} | "
                         f"{v['mean_max_dd']:.1f} | {v['worst_max_dd']:.1f} | {v['max_abs_pos']} | {v['mean_fills']:.0f} | "
                         f"{v['edge_per_unit']:.4f} | {v['wins']} |")
        lines.append("")
    mpath = os.path.join(outdir, "benchmark.md")
    with open(mpath, "w") as f:
        f.write("\n".join(lines))
    return [jpath, cpath, mpath]


def adversarial_gates(report: dict, limit: int) -> List[dict]:
    """Self-defined acceptance gates (regression guards, not independent validation)."""
    sc = report["scenarios"]
    gates = []
    gates.append(dict(name="position limit never exceeded (all scenarios/seeds)",
                      ok=all(sc[s][CANDIDATE]["max_abs_pos"] <= limit for s in sc)))
    gates.append(dict(name="positive mean PnL in every scenario",
                      ok=all(sc[s][CANDIDATE]["mean_pnl"] > 0 for s in sc),
                      detail={s: round(sc[s][CANDIDATE]["mean_pnl"], 1) for s in sc}))
    gates.append(dict(name="worst-seed max drawdown < 100 in every scenario",
                      ok=all(sc[s][CANDIDATE]["worst_max_dd"] < 100 for s in sc),
                      detail={s: round(sc[s][CANDIDATE]["worst_max_dd"], 1) for s in sc}))
    gates.append(dict(name="lower mean drawdown than fixed_spread in every scenario except calm-type ones",
                      ok=all(sc[s][CANDIDATE]["mean_max_dd"] < sc[s]["fixed_spread"]["mean_max_dd"]
                             for s in sc if s not in ("calm", "spoofing", "liquidity_drought"))))
    return gates
