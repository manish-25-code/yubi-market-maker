"""Scenario definitions.  Each scenario deterministically builds an exogenous
``EpisodePlan`` (true-value path, noisy reference feed, flow intensities) from a seed,
so every participant in an episode faces the identical market."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import numpy as np


@dataclass(frozen=True)
class Window:
    """Regime modifier over a fractional range [start, end) of the episode."""
    start: float
    end: float
    vol: float = 1.0                 # multiplier on per-tick sigma
    p_inf: Optional[float] = None    # override informed-arrival probability
    noise: float = 1.0               # multiplier on noise-flow rate
    freeze: bool = False             # reference feed frozen (outage)
    drift: float = 0.0               # extra drift per tick


@dataclass(frozen=True)
class ScenarioSpec:
    name: str
    description: str
    base_sigma: float = 0.02
    base_p_inf: float = 0.03
    base_noise: float = 0.7          # Poisson rate of noise takers per side per tick
    inf_size: int = 4
    ext_spread: float = 0.15         # half-spread of exogenous (non-participant) liquidity
    obs_noise: float = 0.005
    jump_prob: float = 0.0
    jump_sd: float = 0.0
    windows: Tuple[Window, ...] = ()
    crash: Optional[Tuple[float, float, int, float, int]] = None  # (at_frac, drop, ticks, recover_frac, recover_ticks)
    spoof: bool = False


@dataclass
class EpisodePlan:
    name: str
    value: np.ndarray
    ref: np.ndarray
    noise_rate: np.ndarray
    p_inf: np.ndarray
    inf_size: int
    ext_spread: float
    spoof: bool


def build_plan(spec: ScenarioSpec, horizon: int, seed: int, v0: float = 100.0) -> EpisodePlan:
    rng = np.random.default_rng([seed, 7919])
    T = horizon
    sigma = np.full(T, spec.base_sigma)
    p_inf = np.full(T, spec.base_p_inf)
    noise = np.full(T, spec.base_noise)
    drift = np.zeros(T)
    freeze = np.zeros(T, dtype=bool)
    for w in spec.windows:
        a, b = int(w.start * T), int(w.end * T)
        sigma[a:b] *= w.vol
        noise[a:b] *= w.noise
        drift[a:b] += w.drift
        if w.p_inf is not None:
            p_inf[a:b] = w.p_inf
        if w.freeze:
            freeze[a:b] = True
    if spec.crash:
        at, drop, ticks, rec_frac, rec_ticks = spec.crash
        a = int(at * T)
        drift[a:a + ticks] += -drop / ticks
        drift[a + ticks:a + ticks + rec_ticks] += rec_frac * drop / rec_ticks
    shocks = rng.standard_normal(T) * sigma
    if spec.jump_prob > 0:
        jumps = (rng.random(T) < spec.jump_prob) * rng.normal(0, spec.jump_sd, T)
        shocks = shocks + jumps
    inc = drift + shocks
    inc[0] = 0.0
    value = v0 + np.cumsum(inc)
    obs = rng.normal(0, spec.obs_noise, T)
    ref = np.empty(T)
    ref[0] = value[0]
    for t in range(1, T):
        ref[t] = ref[t - 1] if freeze[t] else value[t - 1] + obs[t]
    return EpisodePlan(spec.name, value, ref, noise, p_inf, spec.inf_size, spec.ext_spread, spec.spoof)


def plan_from_csv(path: str, ext_spread: float = 0.15, obs_noise: float = 0.005, seed: int = 0) -> EpisodePlan:
    """Replay a recorded true-value path (CSV with a ``true_value`` or ``value`` column)."""
    vals = []
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        col = "true_value" if "true_value" in r.fieldnames else "value"
        for row in r:
            vals.append(float(row[col]))
    value = np.asarray(vals)
    T = len(value)
    rng = np.random.default_rng([seed, 31337])
    ref = np.empty(T)
    ref[0] = value[0]
    ref[1:] = value[:-1] + rng.normal(0, obs_noise, T - 1)
    return EpisodePlan("replay", value, ref, np.full(T, 0.7), np.full(T, 0.03), 4, ext_spread, False)


SCENARIOS: Dict[str, ScenarioSpec] = {s.name: s for s in [
    ScenarioSpec("calm", "Quiet random walk; mostly uninformed flow."),
    ScenarioSpec("high_vol", "Volatility x4 for the middle third.",
                 windows=(Window(0.33, 0.66, vol=4.0),)),
    ScenarioSpec("toxic_flow", "Informed traders pick off stale quotes (25% arrival) for the middle half.",
                 windows=(Window(0.25, 0.75, p_inf=0.25),), inf_size=6),
    ScenarioSpec("flash_crash", "Value drops 6.00 in 8 ticks, partially recovers; vol x3 and heavy informed flow.",
                 windows=(Window(0.48, 0.60, vol=3.0, p_inf=0.30),),
                 crash=(0.50, 6.0, 8, 0.5, 100)),
    ScenarioSpec("trend", "Persistent drift up then down (momentum/one-sided flow).",
                 windows=(Window(0.2, 0.5, drift=0.006, p_inf=0.08), Window(0.5, 0.8, drift=-0.006, p_inf=0.08))),
    ScenarioSpec("jumps", "Random price jumps (news events).", jump_prob=0.01, jump_sd=0.6),
    ScenarioSpec("liquidity_drought", "Uninformed flow disappears for 40% of the episode, then bursts.",
                 windows=(Window(0.3, 0.7, noise=0.1, p_inf=0.06), Window(0.7, 0.8, noise=3.0))),
    ScenarioSpec("feed_outage", "Reference feed frozen for 20% of the episode while the market moves (vol x2).",
                 windows=(Window(0.4, 0.6, vol=2.0, freeze=True, p_inf=0.12),)),
    ScenarioSpec("spoofing", "Phantom size flashes on alternating sides to bait book-imbalance signals.",
                 spoof=True),
    ScenarioSpec("combined_stress", "Crash + toxic flow + feed outage + spoofing + jumps.",
                 windows=(Window(0.25, 0.45, p_inf=0.2, vol=1.5), Window(0.55, 0.7, freeze=True, vol=2.0, p_inf=0.15)),
                 crash=(0.5, 5.0, 8, 0.4, 80), jump_prob=0.004, jump_sd=0.5, spoof=True, inf_size=5),
]}
