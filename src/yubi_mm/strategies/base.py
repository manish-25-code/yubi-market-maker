from __future__ import annotations

from abc import ABC, abstractmethod

from ..types import MarketConfig, MarketState, Quote


class Strategy(ABC):
    """Interface every participant implements."""
    name = "strategy"

    def reset(self, cfg: MarketConfig) -> None:
        self.cfg = cfg

    @abstractmethod
    def on_tick(self, s: MarketState) -> Quote:
        ...
