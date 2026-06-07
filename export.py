"""
Run this after each trading session (or on a schedule) to refresh the dashboard.
Reads audit.jsonl + state.json and writes dashboard/data.json.

  python export.py
  git add dashboard/data.json && git commit -m "refresh dashboard" && git push
"""

import json
from datetime import datetime, timezone
from pathlib import Path

AUDIT_LOG = Path("audit.jsonl")
STATE_FILE = Path("state.json")
OUT_FILE = Path("dashboard/data.json")

ARMS = ("stocks", "crypto")
TRADE_ACTIONS = {"buy", "sell", "paper_buy", "paper_sell"}


def parse_audit():
    records = []
    if not AUDIT_LOG.exists():
        return records
    for line in AUDIT_LOG.read_text().splitlines():
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


def build_equity_curve(records, arm):
    """Cumulative realized P&L over time for one arm."""
    curve = []
    running = 0.0
    for r in records:
        if r.get("arm") != arm:
            continue
        pnl = r.get("pnl", 0.0)
        if pnl and r.get("action") in ("sell", "paper_sell"):
            running += pnl
            curve.append({"ts": r["ts"], "pnl": round(running, 4)})
    return curve


def build_trades(records, arm):
    trades = []
    for r in records:
        if r.get("arm") != arm:
            continue
        if r.get("action") not in TRADE_ACTIONS:
            continue
        trades.append({
            "ts": r["ts"],
            "action": r["action"],
            "price": r.get("price"),
            "notional": r.get("notional") or r.get("spend_usd"),
            "pnl": r.get("pnl"),
            "symbol": r.get("symbol"),
        })
    return trades


def build_signals(records, arm):
    return [
        {"ts": r["ts"], "signal": r["signal"], "price": r.get("price")}
        for r in records
        if r.get("arm") == arm and r.get("action") == "signal"
    ]


def main():
    records = parse_audit()
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}

    output = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "arms": {},
    }

    for arm in ARMS:
        output["arms"][arm] = {
            "equity_curve": build_equity_curve(records, arm),
            "trades": build_trades(records, arm),
            "signals": build_signals(records, arm),
            "today": state.get(arm, {}),
        }

    OUT_FILE.parent.mkdir(exist_ok=True)
    OUT_FILE.write_text(json.dumps(output, indent=2))
    print(f"Wrote {OUT_FILE} ({len(records)} audit records processed)")


if __name__ == "__main__":
    main()
