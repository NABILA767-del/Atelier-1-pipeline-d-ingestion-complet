"""Étape 12 : journal JSONL + alertes."""
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_FILE = Path("var/logs/pipeline.jsonl")


def log_event(event: dict):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **event}
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    if event.get("level") == "ALERT":
        print(f"ALERTE: {event.get('message')}")
    return event