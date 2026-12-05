"""Tournament benchmark: candidate vs baselines on identical seeded markets."""
from __future__ import annotations

import time
from typing import Dict, List, Optional

import numpy as np

from .exchange import EpisodeResult, Exchange, Participant
from .scenarios import SCENARIOS, EpisodePlan, build_plan
from .strategies import AdaptiveMM, FixedSpreadMM, SkewMM, Spoofer
from .types import MarketConfig

CANDIDATE = "adaptive_mm"


def make_participants(spoof: bool, candidate_factory=AdaptiveMM) -> List[Participant]:
    parts = [
        Participant(CANDIDATE, candidate_factory()),
        Participant("fixed_spread", FixedSpreadMM("fixed_spread", 0.04, 3)),
        Participant("simple_skew", SkewMM("simple_skew", 0.05, 3, 0.002)),
        Participant("bg_mm_tight", FixedSpreadMM("bg_mm_tight", 0.08, 3)),
        Participant("bg_mm_wide", FixedSpreadMM("bg_mm_wide", 0.12, 3)),
    ]
    if spoof:
        parts.append(Participant("spoofer", Spoofer(), phantom=True))
    return parts


def run_episode(plan: EpisodePlan, seed: int, cfg: MarketConfig, record: Optional[str] = None,
                candidate_factory=AdaptiveMM) -> EpisodeResult:
    return Exchange(plan, make_participants(plan.spoof, candidate_factory), seed, cfg, record).run()


def run_benchmark(seeds: List[int], cfg: MarketConfig = MarketConfig(), scenarios: Optional[List[str]] = None,
                  candidate_factory=AdaptiveMM, keep_curves: bool = False) -> dict:
    names = scenarios or list(SCENARIOS)
    out: Dict[str, dict] = {}
    rows: List[dict] = []
    curves: Dict[str, Dict[str, np.ndarray]] = {}
    for sc in names:
        spec = SCENARIOS[sc]
        per: Dict[str, List] = {}
        for sd in seeds:
            plan = build_plan(spec, cfg.horizon, sd)
            res = run_episode(plan, sd, cfg, candidate_factory=candidate_factory)
            for nm, r in res.results.items():
                per.setdefault(nm, []).append(r)
                rows.append(dict(scenario=sc, seed=sd, participant=nm, pnl=r.pnl, max_drawdown=r.max_drawdown,
                                 max_abs_pos=r.max_abs_pos, final_pos=r.final_pos, fills=r.n_fills,
                                 volume=r.volume, edge=r.edge, rejected=r.rejected_quotes))
            if keep_curves and sd == seeds[0]:
                curves[sc] = {nm: r.equity for nm, r in res.results.items()}
        summ = {}
        for nm, rs in per.items():
            pnl = np.array([r.pnl for r in rs])
            summ[nm] = dict(
                mean_pnl=float(pnl.mean()), std_pnl=float(pnl.std(ddof=0)), worst_pnl=float(pnl.min()),
                score=float(pnl.mean() / pnl.std()) if pnl.std() > 1e-9 else 0.0,
                mean_max_dd=float(np.mean([r.max_drawdown for r in rs])),
                worst_max_dd=float(np.max([r.max_drawdown for r in rs])),
                max_abs_pos=int(np.max([r.max_abs_pos for r in rs])),
                mean_fills=float(np.mean([r.n_fills for r in rs])),
                edge_per_unit=float(np.sum([r.edge for r in rs]) / max(1, np.sum([r.volume for r in rs]))),
                mean_abs_final_pos=float(np.mean([abs(r.final_pos) for r in rs])),
            )
        # tournament placement within each seed
        wins = {nm: 0 for nm in per}
        for k in range(len(seeds)):
            best = max(per, key=lambda nm: per[nm][k].pnl)
            wins[best] += 1
        for nm in summ:
            summ[nm]["wins"] = wins[nm]
        out[sc] = summ
    return dict(seeds=list(seeds), horizon=cfg.horizon, position_limit=cfg.position_limit,
                scenarios=out, rows=rows, curves=curves if keep_curves else None)


def total_score(report: dict, nm: str = CANDIDATE) -> float:
    return float(np.mean([report["scenarios"][s][nm]["mean_pnl"] for s in report["scenarios"]]))
