from __future__ import annotations

import os
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .benchmark import CANDIDATE

COLORS = {"adaptive_mm": "#0a7", "fixed_spread": "#d55", "simple_skew": "#58c", "bg_mm_tight": "#999", "bg_mm_wide": "#bbb"}


def _grouped(report: dict, key: str, err: str | None, title: str, ylabel: str, path: str):
    sc = list(report["scenarios"])
    names = list(report["scenarios"][sc[0]])
    w = 0.8 / len(names)
    fig, ax = plt.subplots(figsize=(13, 5))
    for k, nm in enumerate(names):
        vals = [report["scenarios"][s][nm][key] for s in sc]
        errs = [report["scenarios"][s][nm][err] for s in sc] if err else None
        ax.bar(np.arange(len(sc)) + k * w, vals, w, yerr=errs, capsize=2, label=nm, color=COLORS.get(nm))
    ax.set_xticks(np.arange(len(sc)) + 0.4 - w / 2)
    ax.set_xticklabels(sc, rotation=25, ha="right")
    ax.set_title(title); ax.set_ylabel(ylabel); ax.axhline(0, color="k", lw=0.6); ax.legend(ncol=5, fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


def make_charts(report: dict, logs: Dict[str, List[dict]], outdir: str) -> List[str]:
    os.makedirs(outdir, exist_ok=True)
    paths = []
    p = os.path.join(outdir, "pnl_by_scenario.png")
    _grouped(report, "mean_pnl", "std_pnl", "Mean final PnL by scenario (error bars = std across seeds)", "PnL", p); paths.append(p)
    p = os.path.join(outdir, "drawdown_by_scenario.png")
    _grouped(report, "mean_max_dd", None, "Mean max drawdown by scenario (lower is better)", "max drawdown", p); paths.append(p)

    curves = report.get("curves") or {}
    sel = [s for s in ("flash_crash", "combined_stress") if s in curves]
    if sel:
        fig, axs = plt.subplots(1, len(sel), figsize=(7 * len(sel), 4.5), squeeze=False)
        for ax, sc in zip(axs[0], sel):
            for nm, e in curves[sc].items():
                ax.plot(e, label=nm, color=COLORS.get(nm), lw=1.4 if nm == CANDIDATE else 0.9)
            ax.set_title(f"Equity curve - {sc} (seed {report['seeds'][0]})"); ax.set_xlabel("tick"); ax.legend(fontsize=7)
        fig.tight_layout(); p = os.path.join(outdir, "equity_curves_stress.png"); fig.savefig(p, dpi=110); plt.close(fig); paths.append(p)

    if "flash_crash" in logs:
        lg = logs["flash_crash"]
        T = len(lg); a, b = int(T * 0.46), int(T * 0.62)
        x = [r["tick"] for r in lg][a:b]
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
        ax1.plot(x, [r["true_value"] for r in lg][a:b], "k", lw=1.2, label="true value (hidden)")
        ax1.plot(x, [r["ref_price"] for r in lg][a:b], color="#aaa", lw=0.8, label="reference feed")
        ax1.step(x, [r["bid_px"] if r["bid_px"] is not None else np.nan for r in lg][a:b], color="#0a7", lw=0.9, label="our bid")
        ax1.step(x, [r["ask_px"] if r["ask_px"] is not None else np.nan for r in lg][a:b], color="#d55", lw=0.9, label="our ask")
        ax1.set_title("AdaptiveMM quoting through the flash crash"); ax1.legend(fontsize=8)
        ax2.plot(x, [r["position"] for r in lg][a:b], color="#058"); ax2.set_ylabel("position"); ax2.set_xlabel("tick")
        fig.tight_layout(); p = os.path.join(outdir, "flash_crash_quotes_inventory.png"); fig.savefig(p, dpi=110); plt.close(fig); paths.append(p)
    return paths
