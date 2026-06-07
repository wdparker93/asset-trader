from strategies.base import Strategy, Signal
from config import SHORT_MA_PERIODS, LONG_MA_PERIODS


class MovingAverageCrossover(Strategy):
    """Buy when short MA crosses above long MA, sell when it crosses below."""

    def signal(self, closes: list[float]) -> Signal:
        if len(closes) < LONG_MA_PERIODS:
            return "hold"

        short_ma = sum(closes[-SHORT_MA_PERIODS:]) / SHORT_MA_PERIODS
        long_ma = sum(closes[-LONG_MA_PERIODS:]) / LONG_MA_PERIODS

        if short_ma > long_ma:
            return "buy"
        elif short_ma < long_ma:
            return "sell"
        return "hold"
