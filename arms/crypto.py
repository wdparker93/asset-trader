"""
Crypto arm — PAPER TRADING ONLY.

Pulls live BTC price data from the public Coinbase Exchange API (no auth needed).
All orders are simulated; no real money moves regardless of ENABLE_CRYPTO.
Set ENABLE_CRYPTO=true in .env to activate this arm in the main loop.
"""

import json
import requests
from datetime import date
from pathlib import Path

import config
import risk
from logger import get_logger, audit
from strategies.momentum import MovingAverageCrossover

log = get_logger("crypto")
ARM = "crypto"

PAPER_STATE_FILE = Path("crypto_paper.json")
COINBASE_CANDLES_URL = "https://api.exchange.coinbase.com/products/{product}/candles"


def _load_paper() -> dict:
    if not PAPER_STATE_FILE.exists():
        return {"cash": config.DAILY_BUDGET_USD, "btc": 0.0, "avg_cost": 0.0}
    return json.loads(PAPER_STATE_FILE.read_text())


def _save_paper(state: dict):
    PAPER_STATE_FILE.write_text(json.dumps(state, indent=2))


class CryptoArm:
    def __init__(self):
        self.symbol = config.CRYPTO_SYMBOL
        self.strategy = MovingAverageCrossover()

    def _get_closes(self) -> list[float]:
        # granularity=86400 = daily candles; response is [time, low, high, open, close, volume]
        url = COINBASE_CANDLES_URL.format(product=self.symbol)
        resp = requests.get(url, params={"granularity": 86400}, timeout=10)
        resp.raise_for_status()
        candles = resp.json()
        # API returns newest first, so reverse for oldest-first ordering
        candles.sort(key=lambda c: c[0])
        return [float(c[4]) for c in candles]  # close prices

    def run(self):
        budget = risk.remaining_budget(ARM)
        log.info(f"[crypto] budget remaining today: ${budget:.2f} (paper)")

        closes = self._get_closes()
        if not closes:
            log.warning("[crypto] no price data returned")
            return

        sig = self.strategy.signal(closes)
        price = closes[-1]
        paper = _load_paper()
        has_pos = paper["btc"] > 0

        log.info(f"[crypto] {self.symbol} @ ${price:,.2f} | signal={sig} | paper_btc={paper['btc']:.8f}")
        audit(ARM, "signal", symbol=self.symbol, price=price, signal=sig,
              paper_btc=paper["btc"], paper_cash=paper["cash"], mode="paper")

        if sig == "buy" and not has_pos:
            if budget <= 0:
                log.info("[crypto] buy signal but daily budget exhausted (paper)")
                audit(ARM, "skipped", reason="budget_exhausted", mode="paper")
                return
            spend = min(budget, config.DAILY_BUDGET_USD)
            self._paper_buy(price, spend, paper)

        elif sig == "sell" and has_pos:
            self._paper_sell(price, paper)

    def _paper_buy(self, price: float, spend_usd: float, paper: dict):
        btc_qty = spend_usd / price
        paper["btc"] += btc_qty
        paper["avg_cost"] = price
        paper["cash"] -= spend_usd
        _save_paper(paper)
        risk.record_spend(ARM, spend_usd)
        log.info(f"[crypto] PAPER BUY {btc_qty:.8f} BTC @ ${price:,.2f} (${spend_usd:.2f})")
        audit(ARM, "paper_buy", symbol=self.symbol, price=price, btc_qty=btc_qty,
              spend_usd=spend_usd, mode="paper")

    def _paper_sell(self, price: float, paper: dict):
        btc_qty = paper["btc"]
        proceeds = btc_qty * price
        pnl = proceeds - (btc_qty * paper["avg_cost"])
        paper["cash"] += proceeds
        paper["btc"] = 0.0
        paper["avg_cost"] = 0.0
        _save_paper(paper)
        risk.record_pnl(ARM, pnl)
        log.info(f"[crypto] PAPER SELL {btc_qty:.8f} BTC @ ${price:,.2f} | PnL ${pnl:.2f}")
        audit(ARM, "paper_sell", symbol=self.symbol, price=price, btc_qty=btc_qty,
              proceeds=proceeds, pnl=pnl, mode="paper")
