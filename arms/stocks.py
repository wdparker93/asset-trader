from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime, timedelta, timezone

import config
import risk
from logger import get_logger, audit
from strategies.momentum import MovingAverageCrossover

log = get_logger("stocks")
ARM = "stocks"


class StocksArm:
    def __init__(self):
        self.symbol = config.STOCK_SYMBOL
        self.trading = TradingClient(
            config.ALPACA_API_KEY,
            config.ALPACA_API_SECRET,
            paper=config.ALPACA_PAPER,
        )
        self.data = StockHistoricalDataClient(
            config.ALPACA_API_KEY,
            config.ALPACA_API_SECRET,
        )
        self.strategy = MovingAverageCrossover()

    def _get_closes(self) -> list[float]:
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=config.LONG_MA_PERIODS + 5)
        bars = self.data.get_stock_bars(
            StockBarsRequest(
                symbol_or_symbols=self.symbol,
                timeframe=TimeFrame.Day,
                start=start,
                end=end,
            )
        )
        return [bar.close for bar in bars[self.symbol]]

    def _has_position(self) -> bool:
        try:
            pos = self.trading.get_open_position(self.symbol)
            return float(pos.qty) > 0
        except Exception:
            return False

    def run(self):
        budget = risk.remaining_budget(ARM)
        log.info(f"[stocks] budget remaining today: ${budget:.2f}")

        closes = self._get_closes()
        if not closes:
            log.warning("[stocks] no price data returned")
            return

        sig = self.strategy.signal(closes)
        price = closes[-1]
        has_pos = self._has_position()

        log.info(f"[stocks] {self.symbol} @ ${price:.2f} | signal={sig} | position={has_pos}")
        audit(ARM, "signal", symbol=self.symbol, price=price, signal=sig, has_position=has_pos)

        if sig == "buy" and not has_pos:
            if budget <= 0:
                log.info("[stocks] buy signal but daily budget exhausted")
                audit(ARM, "skipped", reason="budget_exhausted")
                return
            self._place_buy(min(budget, config.DAILY_BUDGET_USD))

        elif sig == "sell" and has_pos:
            self._place_sell()

    def _place_buy(self, notional: float):
        log.info(f"[stocks] BUY ${notional:.2f} of {self.symbol}")
        order = self.trading.submit_order(
            MarketOrderRequest(
                symbol=self.symbol,
                notional=round(notional, 2),
                side=OrderSide.BUY,
                time_in_force=TimeInForce.DAY,
            )
        )
        risk.record_spend(ARM, notional)
        audit(ARM, "buy", symbol=self.symbol, notional=notional, order_id=str(order.id))

    def _place_sell(self):
        log.info(f"[stocks] SELL all {self.symbol}")
        try:
            pos = self.trading.get_open_position(self.symbol)
            market_value = float(pos.market_value)
            cost_basis = float(pos.cost_basis)
            pnl = market_value - cost_basis
        except Exception:
            market_value, pnl = 0.0, 0.0

        order = self.trading.close_position(self.symbol)
        risk.record_pnl(ARM, pnl)
        audit(ARM, "sell", symbol=self.symbol, market_value=market_value, pnl=pnl, order_id=str(order.id))
