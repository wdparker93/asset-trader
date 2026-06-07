import os
from dotenv import load_dotenv

load_dotenv()

def _bool(key, default=False):
    return os.getenv(key, str(default)).lower() == "true"

# Feature flags
ENABLE_STOCKS = _bool("ENABLE_STOCKS", True)
ENABLE_CRYPTO = _bool("ENABLE_CRYPTO", False)  # paper-only arm, off by default

# Budget and risk
DAILY_BUDGET_USD = float(os.getenv("DAILY_BUDGET_USD", "10.0"))
MAX_DAILY_LOSS_PCT = float(os.getenv("MAX_DAILY_LOSS_PCT", "0.05"))  # stop arm if down 5%

# Strategy
SHORT_MA_PERIODS = int(os.getenv("SHORT_MA_PERIODS", "10"))
LONG_MA_PERIODS = int(os.getenv("LONG_MA_PERIODS", "30"))

# Alpaca
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_API_SECRET = os.getenv("ALPACA_API_SECRET", "")
ALPACA_PAPER = True  # always paper until you explicitly flip this
STOCK_SYMBOL = os.getenv("STOCK_SYMBOL", "SPY")

# Coinbase (used for live price data even in paper mode)
COINBASE_API_KEY = os.getenv("COINBASE_API_KEY", "")
COINBASE_API_SECRET = os.getenv("COINBASE_API_SECRET", "")
CRYPTO_SYMBOL = os.getenv("CRYPTO_SYMBOL", "BTC-USD")

# How often the main loop fires (minutes)
POLL_INTERVAL_MINUTES = int(os.getenv("POLL_INTERVAL_MINUTES", "60"))
