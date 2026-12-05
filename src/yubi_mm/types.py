"""Shared data types.  This module is the *adapter boundary*: if the official
assignment defines a different strategy interface, only these types and
``strategies/base.py`` need to change (see README, "Adapting to the official spec")."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class MarketConfig:
    tick_size: float = 0.01
    position_limit: int = 50      # hard inventory limit (units), enforced by the exchange
    max_size: int = 10            # max displayed size per side
    horizon: int = 1500           # ticks per episode


@dataclass(frozen=True)
class Quote:
    """One bid and one ask, re-posted every tick (cancel/replace). None/0 = no quote."""
    bid_px: Optional[float] = None
    bid_sz: int = 0
    ask_px: Optional[float] = None
    ask_sz: int = 0


@dataclass(frozen=True)
class Fill:
    tick: int
    side: int        # +1: we bought, -1: we sold
    price: float
    size: int


@dataclass(frozen=True)
class MarketState:
    tick: int
    position: int
    cash: float
    ref_price: float                 # noisy, 1-tick-lagged external reference feed
    best_bid: float                  # public book at end of previous tick
    best_ask: float
    bid_size: int                    # displayed participant size at best bid (0 if only exogenous liquidity)
    ask_size: int
    trades: Tuple[Tuple[float, int], ...] = ()   # public prints last tick: (price, +size taker-buy / -size taker-sell)
    fills: Tuple[Fill, ...] = ()                 # our own fills last tick
