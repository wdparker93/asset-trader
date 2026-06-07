from abc import ABC, abstractmethod
from typing import Literal

Signal = Literal["buy", "sell", "hold"]


class Strategy(ABC):
    @abstractmethod
    def signal(self, closes: list[float]) -> Signal:
        """Return a trading signal given a list of closing prices (oldest first)."""
        ...
