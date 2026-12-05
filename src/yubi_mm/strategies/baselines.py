from __future__ import annotations

from ..types import MarketState, Quote
from .base import Strategy


class FixedSpreadMM(Strategy):
    """Naive baseline: static +/- half-spread around the reference price, constant size, no inventory control."""

    def __init__(self, name="fixed_spread", half=0.04, size=3):
        self.name, self.half, self.size = name, half, size

    def on_tick(self, s: MarketState) -> Quote:
        return Quote(s.ref_price - self.half, self.size, s.ref_price + self.half, self.size)


class SkewMM(Strategy):
    """Baseline with a linear inventory skew but fixed spread and no adverse-selection logic."""

    def __init__(self, name="simple_skew", half=0.05, size=3, k=0.002):
        self.name, self.half, self.size, self.k = name, half, size, k

    def on_tick(self, s: MarketState) -> Quote:
        mid = s.ref_price - self.k * s.position
        return Quote(mid - self.half, self.size, mid + self.half, self.size)
