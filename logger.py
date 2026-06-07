import logging
import json
from datetime import datetime, timezone
from pathlib import Path

AUDIT_LOG = Path("audit.jsonl")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def audit(arm: str, action: str, **kwargs):
    """Append a structured record to audit.jsonl for every trade decision."""
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "arm": arm,
        "action": action,
        **kwargs,
    }
    with AUDIT_LOG.open("a") as f:
        f.write(json.dumps(record) + "\n")
