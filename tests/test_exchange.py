import math

import numpy as np
import pytest

from yubi_mm.exchange import Exchange, Participant, _allocate, _rt
from yubi_mm.strategies.base import Strategy
from yubi_mm.types import MarketConfig, Quote


class Const(Strategy):
    def __init__(self, q): self.q = q; self.name = "c"
    def on_tick(self, s): return self.q


def run(plan, parts, seed=0, cfg=MarketConfig()):
    return Exchange(plan, parts, seed, cfg).run()


def test_tick_rounding():
    assert _rt(100.004, 0.01, False) == 100.00
    assert _rt(100.004, 0.01, True) == 100.01
    assert _rt(100.01, 0.01, True) == 100.01


def test_allocate_pro_rata_conserves_size():
    lv = [[0, 3], [1, 1]]
    filled = _allocate(lv, 2)
    assert filled == 2 and sum(l[2] for l in lv) == 2
    assert all(l[2] <= 3 for l in lv) and lv[0][2] >= lv[1][2]
    lv = [[0, 2], [1, 2]]
    assert _allocate(lv, 10) == 4 and [l[2] for l in lv] == [2, 2]


def test_informed_taker_picks_off_stale_ask_and_accounting_is_exact(flat_plan):
    plan = flat_plan([100, 101])
    res = run(plan, [Participant("c", Const(Quote(99.9, 5, 100.1, 5)))])
    r = res.results["c"]
    # sold 4 @100.10, value then 101 -> PnL = 4*(100.10-101) = -3.6
    assert r.final_pos == -4 and r.volume == 4
    assert r.pnl == pytest.approx(-3.6)
    assert r.edge == pytest.approx(-3.6)


def test_price_priority_better_quote_fills_first(flat_plan):
    plan = flat_plan([100, 101], inf_size=3)
    res = run(plan, [Participant("tight", Const(Quote(99.9, 5, 100.1, 5))),
                     Participant("wide", Const(Quote(99.8, 5, 100.3, 5)))])
    assert res.results["tight"].volume == 3 and res.results["wide"].volume == 0


def test_position_limit_clamps_sizes(flat_plan):
    cfg = MarketConfig(position_limit=2, max_size=10)
    plan = flat_plan([100, 101, 102, 103], inf_size=10)
    res = run(plan, [Participant("c", Const(Quote(99.9, 10, 100.1, 10)))], cfg=cfg)
    assert res.results["c"].max_abs_pos <= 2


def test_crossed_quote_rejected(flat_plan):
    plan = flat_plan([100, 101])
    res = run(plan, [Participant("c", Const(Quote(100.2, 3, 100.1, 3)))])
    assert res.results["c"].rejected_quotes >= 1 and res.results["c"].volume == 0


@pytest.mark.parametrize("q", [Quote(float("nan"), 3, float("inf"), 3), Quote(None, 0, None, 0), Quote(100.0, -5, 100.1, 0)])
def test_garbage_quotes_do_not_crash_or_fill(flat_plan, q):
    res = run(flat_plan([100, 101, 99]), [Participant("c", Const(q))])
    assert res.results["c"].volume == 0


def test_phantom_quotes_are_displayed_but_never_matched(flat_plan):
    plan = flat_plan([100, 101])
    seen = {}

    class Watch(Strategy):
        name = "w"
        def on_tick(self, s):
            seen[s.tick] = (s.best_bid, s.bid_size)
            return Quote()

    res = run(plan, [Participant("w", Watch()),
                     Participant("ghost", Const(Quote(99.99, 100, None, 0)), phantom=True)])
    assert "ghost" not in res.results
    assert seen[1] == (99.99, 100)           # displayed on the public book


def test_exogenous_book_fills_remaining_size(flat_plan):
    plan = flat_plan([100, 100], p_inf=0.0, noise=5.0, ext=0.2)
    res = run(plan, [Participant("c", Const(Quote(99.0, 1, 101.0, 1)))])   # quotes far outside ext
    assert res.results["c"].volume == 0


def test_determinism_same_seed_same_result():
    from yubi_mm.benchmark import run_episode
    from yubi_mm.scenarios import SCENARIOS, build_plan
    cfg = MarketConfig(horizon=400)
    a = run_episode(build_plan(SCENARIOS["combined_stress"], 400, 3), 3, cfg)
    b = run_episode(build_plan(SCENARIOS["combined_stress"], 400, 3), 3, cfg)
    assert {k: v.pnl for k, v in a.results.items()} == {k: v.pnl for k, v in b.results.items()}


def test_phantom_quotes_are_tick_aligned(flat_plan):
    seen = {}

    class Watch(Strategy):
        name = "w"
        def on_tick(self, s):
            seen[s.tick] = s.best_bid
            return Quote()

    run(flat_plan([100, 101]), [Participant("w", Watch()),
                                Participant("g", Const(Quote(99.9961, 5, None, 0)), phantom=True)])
    assert seen[1] == 99.99
