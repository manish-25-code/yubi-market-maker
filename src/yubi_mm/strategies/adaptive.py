"""AdaptiveMM - volatility-, toxicity- and inventory-aware passive market maker.

Components
  * fair value   : external reference feed, nudged by signed public flow and a *capped* book
                   imbalance term (so spoofed size can move it only a fraction of a tick).
  * volatility   : asymmetric EWMA (reacts fast to spikes, decays slowly).
  * toxicity     : EWMA of adverse post-fill markouts; widens spread after being picked off.
  * inventory    : linear reservation-price skew + size taper (Avellaneda-Stoikov flavour);
                   a side is switched off at the position limit.
  * feed health  : exact-repeat reference prices => stale feed => uncertainty grows ~ sqrt(age); quotes pulled after `stale_pull` ticks.
  * regime shift : large reference jump => snap fair value, temporarily widen.
  * kill switch  : drawdown (estimated equity vs peak) beyond a limit => wide quotes, small size
                   for a cooldown, then resume.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

from ..types import MarketConfig, MarketState, Quote
from .base import Strategy


@dataclass
class AdaptiveParams:
    base_half: float = 0.005         # floor on half-spread added to vol term
    vol_mult: float = 0.8           # half-spread per unit sigma_eff
    tox_mult: float = 0.5            # half-spread per unit toxicity
    inv_skew: float = 0.001         # price shift per unit of inventory
    base_size: int = 3
    sig_up: float = 0.2
    sig_down: float = 0.06 
    sig_init: float = 0.02
    flow_kappa: float = 0.003        # fair-value nudge per signed unit of public flow
    imb_beta: float = 0.002          # max fair-value nudge from imbalance (hard-capped)
    markout_h: int = 3
    tox_decay: float = 0.985
    tox_alpha: float = 0.25
    stale_pull: int = 120            # pull all quotes after this many consecutive frozen reference ticks
    jump_z: float = 6.0
    jump_cool: int = 15
    dd_limit: float = 30.0
    dd_cool: int = 60
    soft_limit: int = 18             # inventory at which a side is switched off (<= hard limit)
    max_half: float = 0.60           # beyond this we simply pull quotes


class AdaptiveMM(Strategy):
    name = "adaptive_mm"

    def __init__(self, params: AdaptiveParams | None = None, name: str = "adaptive_mm"):
        self.p = params or AdaptiveParams()
        self.name = name

    def reset(self, cfg: MarketConfig) -> None:
        super().reset(cfg)
        p = self.p
        self.fv = None
        self.prev_ref = None
        self.sigma = p.sig_init
        self.tox = 0.0
        self.stale = 0
        self.jump_left = 0
        self.cool_left = 0
        self.peak_eq = 0.0
        self.pending: deque = deque()   # (due_tick, side, price)

    # ------------------------------------------------------------------ helpers
    def _update_markouts(self, t: int):
        p = self.p
        while self.pending and self.pending[0][0] <= t:
            _, side, px = self.pending.popleft()
            m = side * (self.fv - px)          # >0: price moved in our favour after the fill
            adverse = max(-m, 0.0)
            self.tox += p.tox_alpha * (adverse - self.tox)

    def on_tick(self, s: MarketState) -> Quote:
        p, cfg = self.p, self.cfg
        t = s.tick
        ref = s.ref_price
        if not math.isfinite(ref) or ref <= 0:      # corrupt feed -> stand down, keep state
            return Quote()
        if self.fv is None:
            self.fv, self.prev_ref = ref, ref

        # --- feed health
        if ref == self.prev_ref and t > 0:
            self.stale += 1
        else:
            self.stale = 0
        r = ref - self.prev_ref
        self.prev_ref = ref

        # --- volatility (asymmetric EWMA on variance)
        

        # --- volatility (asymmetric EWMA on variance)
        sigma_before = self.sigma

        if self.stale == 0:
            v2 = r * r
            var = self.sigma ** 2
            a = p.sig_up if v2 > var else p.sig_down
            self.sigma = math.sqrt(max(var + a * (v2 - var), 1e-10))

        # --- regime shift / jump
        if self.stale == 0 and abs(r) > p.jump_z * max(sigma_before / 1.5, 0.01) and abs(r) > 0.15:
            self.jump_left = p.jump_cool


        # --- fair value
        flow = sum(sz for _, sz in s.trades)
        if self.stale == 0:
            self.fv = ref
        # public flow is a (weak) signal of informed pressure
        self.fv += p.flow_kappa * max(-10, min(10, flow))
        tot = s.bid_size + s.ask_size
        if tot > 0:
            imb = (s.bid_size - s.ask_size) / tot
            self.fv += p.imb_beta * max(-1.0, min(1.0, imb))

        # --- markouts of our own fills
        for f in s.fills:
            self.pending.append((t + p.markout_h, f.side, f.price))
        self._update_markouts(t)
        self.tox *= p.tox_decay

        # --- kill switch on estimated drawdown
        equity = s.cash + s.position * self.fv
        self.peak_eq = max(self.peak_eq, equity)
        if self.peak_eq - equity > p.dd_limit and self.cool_left == 0:
            self.cool_left = p.dd_cool
            self.peak_eq = equity
        killed = self.cool_left > 0
        if killed:
            self.cool_left -= 1

        if self.stale >= p.stale_pull:
            return Quote()
        # --- spread
        sigma_eff = self.sigma * math.sqrt(1 + self.stale)
        if self.jump_left > 0:
            sigma_eff *= 1 + 2.0 * self.jump_left / p.jump_cool
            self.jump_left -= 1
        half = p.base_half + p.vol_mult * sigma_eff + p.tox_mult * self.tox
        size = p.base_size
        if killed:
            half = half * 2.0 + 0.05
            size = max(1, size // 2)
        if half > p.max_half:
            return Quote()

        # --- inventory (soft limit < hard limit; skew grows nonlinearly with exposure)
        inv = s.position
        lim = min(p.soft_limit, cfg.position_limit)
        frac = inv / lim
        res = self.fv - p.inv_skew * inv * (1 + abs(frac))
        bid_sz = 0 if frac >= 1.0 else max(1, round(size * (1 - max(frac, 0.0) ** 2)))
        ask_sz = 0 if frac <= -1.0 else max(1, round(size * (1 - max(-frac, 0.0) ** 2)))
        return Quote(res - half, bid_sz, res + half, ask_sz)
