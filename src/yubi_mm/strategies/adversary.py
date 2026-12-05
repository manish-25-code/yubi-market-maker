from __future__ import annotations

from ..types import MarketState, Quote
from .base import Strategy


class Spoofer(Strategy):
    """Adversarial phantom participant: flashes large size just inside the spread on alternating
    sides (never matched by the exchange) to bait order-book-imbalance signals."""
    name = "spoofer"

    def __init__(self, period=7, size=100):
        self.period, self.size = period, size

    def on_tick(self, s: MarketState) -> Quote:
        bid_phase = (s.tick // self.period) % 2 == 0
        if bid_phase:
            return Quote(s.ref_price - 0.01, self.size, None, 0)
        return Quote(None, 0, s.ref_price + 0.01, self.size)
