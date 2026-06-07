import json
from datetime import date
from pathlib import Path
from config import DAILY_BUDGET_USD, MAX_DAILY_LOSS_PCT

STATE_FILE = Path("state.json")


def _load() -> dict:
    if not STATE_FILE.exists():
        return {}
    return json.loads(STATE_FILE.read_text())


def _save(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def _arm_state(state: dict, arm: str) -> dict:
    today = str(date.today())
    entry = state.get(arm, {})
    if entry.get("date") != today:
        entry = {"date": today, "spent": 0.0, "realized_pnl": 0.0}
        state[arm] = entry
    return entry


def remaining_budget(arm: str) -> float:
    """USD available to spend this session. Returns 0 if daily loss limit hit."""
    state = _load()
    entry = _arm_state(state, arm)
    loss_limit = DAILY_BUDGET_USD * MAX_DAILY_LOSS_PCT
    if entry["realized_pnl"] <= -loss_limit:
        return 0.0
    return max(0.0, DAILY_BUDGET_USD - entry["spent"])


def record_spend(arm: str, amount: float):
    state = _load()
    entry = _arm_state(state, arm)
    entry["spent"] += amount
    _save(state)


def record_pnl(arm: str, pnl: float):
    state = _load()
    entry = _arm_state(state, arm)
    entry["realized_pnl"] += pnl
    _save(state)
