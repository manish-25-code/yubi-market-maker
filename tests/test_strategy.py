import math
import random

import pytest

from yubi_mm.strategies import AdaptiveMM, AdaptiveParams
from yubi_mm.types import Fill, MarketConfig, MarketState, Quote

CFG = MarketConfig()


def st(t=0, pos=0, cash=0.0, ref=100.0, trades=(), fills=(), bb=99.85, ba=100.15, bs=0, as_=0):
    return MarketState(t, pos, cash, ref, bb, ba, bs, as_, tuple(trades), tuple(fills))


def warm(m, n=50, ref=100.0):
    for t in range(n):
        m.on_tick(st(t, ref=ref + 0.001 * (t % 3)))
    return n


def fresh(**kw):
    m = AdaptiveMM(AdaptiveParams(**kw)); m.reset(CFG); return m


def test_quote_is_valid_and_straddles_value():
    m = fresh(); t = warm(m)
    q = m.on_tick(st(t))
    assert q.bid_px < 100.0 < q.ask_px and q.bid_sz > 0 and q.ask_sz > 0


def test_inventory_skews_quotes_away_from_position():
    m = fresh(); t = warm(m)
    flat = m.on_tick(st(t))
    m2 = fresh(); warm(m2)
    long_ = m2.on_tick(st(t, pos=15))
    assert long_.bid_px < flat.bid_px and long_.ask_px < flat.ask_px
    assert long_.bid_sz <= flat.bid_sz


def test_side_switched_off_at_soft_limit():
    m = fresh(soft_limit=10); t = warm(m)
    q = m.on_tick(st(t, pos=10))
    assert q.bid_sz == 0 and q.ask_sz > 0
    m = fresh(soft_limit=10); t = warm(m)
    q = m.on_tick(st(t, pos=-10))
    assert q.ask_sz == 0 and q.bid_sz > 0


def test_spread_widens_in_high_volatility():
    calm = fresh(); t = warm(calm)
    qc = calm.on_tick(st(t))
    wild = fresh(); r = 100.0
    for i in range(50):
        r += 0.15 * (1 if i % 2 else -1)
        wild.on_tick(st(i, ref=r))
    qw = wild.on_tick(st(50, ref=r))
    assert (qw.ask_px - qw.bid_px) > 2 * (qc.ask_px - qc.bid_px)


def test_stale_feed_widens_spread():
    m = fresh(); t = warm(m)
    base = m.on_tick(st(t, ref=100.0123))
    w0 = base.ask_px - base.bid_px
    for k in range(25):
        q = m.on_tick(st(t + 1 + k, ref=100.0123))
    assert (q.ask_px - q.bid_px) > 1.5 * w0


def test_adverse_fills_raise_toxicity_and_spread():
    m = fresh(); t = warm(m)
    base = m.on_tick(st(t)); w0 = base.ask_px - base.bid_px
    ref = 100.0
    for k in range(1, 12):                       # we keep selling, price keeps rising
        ref += 0.05
        m.on_tick(st(t + k, ref=ref, pos=-3 * k, fills=[Fill(t + k - 1, -1, ref - 0.02, 3)]))
    q = m.on_tick(st(t + 12, ref=ref + 0.05, pos=-33))
    assert m.tox > 0.0
    assert (q.ask_px - q.bid_px) > w0


def test_pulls_quotes_when_uncertainty_extreme():
    m = fresh(); warm(m)
    for k in range(400):
        q = m.on_tick(st(100 + k, ref=100.0123))    # feed frozen for ages
    assert q == Quote()


def test_kill_switch_widens_after_drawdown():
    m = fresh(dd_limit=5.0); t = warm(m)
    ok = m.on_tick(st(t, cash=0.0)); w0 = ok.ask_px - ok.bid_px
    bad = m.on_tick(st(t + 1, cash=-50.0))        # sudden estimated loss
    assert (bad.ask_px - bad.bid_px) > 1.5 * w0 and bad.bid_sz <= ok.bid_sz


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, 0.0])
def test_corrupt_reference_feed_stands_down(bad):
    m = fresh(); warm(m)
    assert m.on_tick(st(60, ref=bad)) == Quote()


def test_fuzz_never_emits_invalid_quotes():
    rnd = random.Random(0)
    m = fresh(); ref = 100.0
    for t in range(3000):
        ref = max(1.0, ref + rnd.gauss(0, rnd.choice([0.01, 0.1, 1.0])))
        pos = rnd.randint(-50, 50)
        fills = [Fill(t, rnd.choice([-1, 1]), ref + rnd.gauss(0, .1), rnd.randint(1, 5))] if rnd.random() < .3 else []
        q = m.on_tick(st(t, pos=pos, cash=rnd.uniform(-500, 500), ref=ref,
                         trades=[(ref, rnd.randint(-8, 8))], fills=fills, bs=rnd.randint(0, 200), as_=rnd.randint(0, 200)))
        for px, sz in ((q.bid_px, q.bid_sz), (q.ask_px, q.ask_sz)):
            assert sz >= 0 and (px is None or math.isfinite(px))
        if q.bid_px is not None and q.ask_px is not None:
            assert q.bid_px < q.ask_px


def test_spoofed_imbalance_moves_fair_value_less_than_half_a_tick():
    m = fresh(); t = warm(m)
    a = m.on_tick(st(t, bs=0, as_=0))
    m2 = fresh(); warm(m2)
    b = m2.on_tick(st(t, bs=10_000, as_=1))
    assert abs(b.bid_px - a.bid_px) < 0.005


def test_large_price_jump_activates_cooldown():
    m = fresh()
    t = warm(m, n=50, ref=100.0)
    m.on_tick(st(t, ref=101.0))
    assert m.jump_left > 0



def test_jump_cooldown_widens_spread():
    m = fresh(max_half=2.0)
    t = warm(m, n=50, ref=100.0)

    normal = m.on_tick(st(t, ref=100.0))
    normal_spread = normal.ask_px - normal.bid_px

    jump = m.on_tick(st(t + 1, ref=101.0))
    jump_spread = jump.ask_px - jump.bid_px

    assert jump_spread > normal_spread
    assert m.jump_left == 14


def test_extreme_jump_pulls_quotes():
    m = fresh()
    t = warm(m, n=50, ref=100.0)

    q = m.on_tick(st(t, ref=100.0))
    assert q.bid_px is not None and q.ask_px is not None

    q = m.on_tick(st(t + 1, ref=105.0))

    assert q == Quote()

def test_toxicity_decays_without_new_adverse_fills():
    m = fresh()
    m.tox = 1.0

    t = warm(m, n=50, ref=100.0)
    m.tox = 1.0

    m.on_tick(st(t, ref=100.0))
    first = m.tox

    m.on_tick(st(t + 1, ref=100.0))
    second = m.tox

    assert first < 1.0
    assert second < first

def test_kill_switch_cooldown_expires():
    m = fresh(dd_limit=5.0, dd_cool=3)
    t = warm(m, n=50, ref=100.0)

    normal = m.on_tick(st(t, cash=0.0))
    assert normal.bid_px is not None

    m.on_tick(st(t + 1, cash=-50.0))
    assert m.cool_left == 2

    m.on_tick(st(t + 2, cash=-50.0))
    assert m.cool_left == 1

    m.on_tick(st(t + 3, cash=-50.0))
    assert m.cool_left == 0

    resumed = m.on_tick(st(t + 4, cash=-50.0))
    assert resumed.bid_px is not None

def test_inventory_hard_boundaries():
    m = fresh(soft_limit=18)
    t = warm(m, n=50)

    long_quote = m.on_tick(st(t, pos=18))
    assert long_quote.bid_sz == 0
    assert long_quote.ask_sz > 0

    m = fresh(soft_limit=18)
    t = warm(m, n=50)

    short_quote = m.on_tick(st(t, pos=-18))
    assert short_quote.ask_sz == 0
    assert short_quote.bid_sz > 0
