"""Discrete-time matching engine and episode runner.

Per tick:
  1. every participant sees the end-of-previous-tick state and posts one bid + one ask
     (cancel/replace; sizes clamped to max_size and to remaining position headroom);
  2. the exogenous true value moves (strategies never see it);
  3. noise takers (random side, size 1-3) and informed takers (who know the new value and
     sweep any quote priced on the wrong side of it) trade against the resting quotes plus
     an exogenous deep book at +/- ext_spread around the lagged value;
  4. fills are delivered; the public book/trade tape is updated.

Matching is price priority; equal prices are allocated pro-rata by displayed size
(largest remainder).  Phantom (spoofing) quotes are displayed but never matched.
Final PnL is marked to the true value."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from .scenarios import EpisodePlan
from .strategies.base import Strategy
from .types import Fill, MarketConfig, MarketState, Quote


@dataclass
class Participant:
    name: str
    strategy: Strategy
    phantom: bool = False


@dataclass
class ParticipantResult:
    name: str
    pnl: float
    max_drawdown: float
    max_abs_pos: int
    final_pos: int
    n_fills: int
    volume: int
    edge: float                 # sum(size * side*(true_value - price)) at fill time
    rejected_quotes: int
    equity: np.ndarray


@dataclass
class EpisodeResult:
    scenario: str
    seed: int
    results: Dict[str, ParticipantResult]
    log: Optional[List[dict]] = None


def _rt(x: float, tick: float, up: bool) -> float:
    n = x / tick
    n = math.ceil(n - 1e-9) if up else math.floor(n + 1e-9)
    return round(n * tick, 8)


def _allocate(levels: List[List], need: int) -> int:
    """levels: list of [idx, remaining]; allocate `need` units pro-rata; mutates remaining; returns filled and per-idx fills in level[2]."""
    total = sum(l[1] for l in levels)
    take = min(need, total)
    if take == total:
        for l in levels:
            l.append(l[1])
            l[1] = 0
        return take
    shares = [(l[1] * take / total) for l in levels]
    base = [int(s) for s in shares]
    left = take - sum(base)
    order = sorted(range(len(levels)), key=lambda i: (-(shares[i] - base[i]), levels[i][0]))
    for i in order[:left]:
        base[i] += 1
    for l, b in zip(levels, base):
        l.append(b)
        l[1] -= b
    return take


class Exchange:
    def __init__(self, plan: EpisodePlan, participants: List[Participant], seed: int,
                 cfg: MarketConfig = MarketConfig(), record: Optional[str] = None):
        self.plan, self.parts, self.cfg, self.seed, self.record = plan, participants, cfg, seed, record

    def run(self) -> EpisodeResult:
        plan, cfg, P = self.plan, self.cfg, self.parts
        T = len(plan.value)
        tick = cfg.tick_size
        rng = np.random.default_rng([self.seed, 104729])
        n = len(P)
        pos = [0] * n
        cash = [0.0] * n
        edge = [0.0] * n
        nfill = [0] * n
        vol = [0] * n
        rej = [0] * n
        maxpos = [0] * n
        eq = [np.zeros(T) for _ in range(n)]
        pending_fills: List[List[Fill]] = [[] for _ in range(n)]
        for p in P:
            p.strategy.reset(cfg)
        last_trades: Tuple[Tuple[float, int], ...] = ()
        v_prev = plan.value[0]
        # public book at the end of "tick -1": exogenous liquidity only
        best_bid = _rt(v_prev - plan.ext_spread, tick, False)
        best_ask = _rt(v_prev + plan.ext_spread, tick, True)
        bsz = asz = 0
        log: Optional[List[dict]] = [] if self.record else None
        rec_idx = next((i for i, p in enumerate(P) if p.name == self.record), None)

        for t in range(T):
            # 1) quotes
            quotes = []
            for i, p in enumerate(P):
                st = MarketState(t, pos[i], cash[i], float(plan.ref[t]), best_bid, best_ask, bsz, asz,
                                 last_trades, tuple(pending_fills[i]))
                pending_fills[i] = []
                q = p.strategy.on_tick(st)
                quotes.append(self._sanitize(q, pos[i], p.phantom, i, rej))
            # 2) value
            v = float(plan.value[t])
            # 3) flow
            ext_bid = _rt(v_prev - plan.ext_spread, tick, False)
            ext_ask = _rt(v_prev + plan.ext_spread, tick, True)
            rem_b = [0 if P[i].phantom else q.bid_sz for i, q in enumerate(quotes)]
            rem_a = [0 if P[i].phantom else q.ask_sz for i, q in enumerate(quotes)]
            prints: List[Tuple[float, int]] = []

            def take(side: int, size: int, limit: Optional[float]):
                # side=+1 taker buys (hits asks), -1 taker sells (hits bids)
                need = size
                px_list = sorted({(q.ask_px if side > 0 else q.bid_px)
                                  for i, q in enumerate(quotes)
                                  if (q.ask_px if side > 0 else q.bid_px) is not None
                                  and (rem_a[i] if side > 0 else rem_b[i]) > 0}, reverse=(side < 0))
                ext_px = ext_ask if side > 0 else ext_bid
                if limit is None or (side > 0 and ext_px < limit) or (side < 0 and ext_px > limit):
                    if ext_px not in px_list:
                        px_list.append(ext_px)
                        px_list.sort(reverse=(side < 0))
                for px in px_list:
                    if need <= 0:
                        break
                    if limit is not None and ((side > 0 and px >= limit) or (side < 0 and px <= limit)):
                        break
                    lv = [[i, (rem_a[i] if side > 0 else rem_b[i])] for i, q in enumerate(quotes)
                          if (q.ask_px if side > 0 else q.bid_px) == px and (rem_a[i] if side > 0 else rem_b[i]) > 0]
                    if lv:
                        filled = _allocate(lv, need)
                        for l in lv:
                            i, _, f = l
                            if f <= 0:
                                continue
                            if side > 0:
                                rem_a[i] -= f
                            else:
                                rem_b[i] -= f
                            sgn = -side           # we sold if taker bought
                            pos[i] += sgn * f
                            cash[i] -= sgn * f * px
                            edge[i] += f * sgn * (v - px)
                            nfill[i] += 1
                            vol[i] += f
                            pending_fills[i].append(Fill(t, sgn, px, f))
                        need -= filled
                        prints.append((px, side * filled))
                    if need > 0 and px == ext_px:
                        prints.append((px, side * need))
                        need = 0

            lam = float(plan.noise_rate[t])
            for side in (+1, -1):
                for _ in range(rng.poisson(lam)):
                    take(side, int(rng.integers(1, 4)), None)
            if rng.random() < plan.p_inf[t]:
                if v > v_prev:
                    take(+1, plan.inf_size, v)
                elif v < v_prev:
                    take(-1, plan.inf_size, v)
            # 4) bookkeeping + public book
            for i in range(n):
                eq[i][t] = cash[i] + pos[i] * v
                maxpos[i] = max(maxpos[i], abs(pos[i]))
            bids, asks = [], []
            for i in range(n):
                q = quotes[i]
                if q.bid_px is not None:
                    sz = q.bid_sz if P[i].phantom else rem_b[i]
                    if sz > 0:
                        bids.append((q.bid_px, sz))
                if q.ask_px is not None:
                    sz = q.ask_sz if P[i].phantom else rem_a[i]
                    if sz > 0:
                        asks.append((q.ask_px, sz))
            nb_px = max([ext_bid] + [p_ for p_, _ in bids])
            na_px = min([ext_ask] + [p_ for p_, _ in asks])
            bsz = sum(s_ for p_, s_ in bids if p_ == nb_px)
            asz = sum(s_ for p_, s_ in asks if p_ == na_px)
            best_bid, best_ask = nb_px, na_px
            last_trades = tuple(prints)
            v_prev = v
            if log is not None and rec_idx is not None:
                q = quotes[rec_idx]
                log.append(dict(tick=t, true_value=round(v, 4), ref_price=round(float(plan.ref[t]), 4),
                                best_bid=best_bid, best_ask=best_ask,
                                bid_px=q.bid_px, bid_sz=q.bid_sz, ask_px=q.ask_px, ask_sz=q.ask_sz,
                                position=pos[rec_idx], equity=round(float(eq[rec_idx][t]), 4)))

        res = {}
        for i, p in enumerate(P):
            if p.phantom:
                continue
            e = eq[i]
            peak = np.maximum.accumulate(np.maximum(e, 0.0))
            res[p.name] = ParticipantResult(p.name, float(e[-1]), float((peak - e).max()), maxpos[i], pos[i],
                                            nfill[i], vol[i], edge[i], rej[i], e)
        return EpisodeResult(plan.name, self.seed, res, log)

    def _sanitize(self, q: Quote, pos: int, phantom: bool, i: int, rej: List[int]) -> Quote:
        cfg = self.cfg
        tick = cfg.tick_size
        bp, bs, ap, as_ = q.bid_px, int(q.bid_sz or 0), q.ask_px, int(q.ask_sz or 0)
        if phantom:                       # displayed only; still tick-aligned
            return Quote(None if bp is None else _rt(bp, tick, False), bs,
                         None if ap is None else _rt(ap, tick, True), as_)
        if bp is None or bs <= 0 or not math.isfinite(bp):
            bp, bs = None, 0
        else:
            bp = _rt(bp, tick, False)
            bs = min(bs, cfg.max_size, cfg.position_limit - pos)
            if bs <= 0:
                bp, bs = None, 0
        if ap is None or as_ <= 0 or not math.isfinite(ap):
            ap, as_ = None, 0
        else:
            ap = _rt(ap, tick, True)
            as_ = min(as_, cfg.max_size, cfg.position_limit + pos)
            if as_ <= 0:
                ap, as_ = None, 0
        if bp is not None and ap is not None and bp >= ap:     # crossed own quote -> reject both
            rej[i] += 1
            return Quote()
        return Quote(bp, bs, ap, as_)
