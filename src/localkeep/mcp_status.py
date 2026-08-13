"""Shared MCP liveness signal — written by the connector, read by the Hub."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from localkeep.config import DATA_DIR

HEARTBEAT_PATH = DATA_DIR / "mcp_heartbeat.json"
# Claude keeps the MCP subprocess around while the app is open; allow a generous window.
FRESH_WINDOW = timedelta(hours=48)


def heartbeat_path(*, data_dir: Path | None = None) -> Path:
    return (data_dir or DATA_DIR) / "mcp_heartbeat.json"


def touch_mcp_heartbeat(
    *,
    event: str = "start",
    data_dir: Path | None = None,
) -> None:
    root = data_dir or DATA_DIR
    root.mkdir(parents=True, exist_ok=True)
    path = heartbeat_path(data_dir=root)
    payload = {
        "last_seen": datetime.now(timezone.utc).isoformat(),
        "event": event,
    }
    path.write_text(json.dumps(payload) + "\n", encoding="utf-8")


def read_mcp_status(*, data_dir: Path | None = None) -> dict[str, Any]:
    path = heartbeat_path(data_dir=data_dir)
    if not path.exists():
        return {
            "connected": False,
            "last_seen": None,
            "last_seen_label": None,
            "event": None,
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        raw = data.get("last_seen")
        if not raw:
            raise ValueError("missing last_seen")
        last_seen = datetime.fromisoformat(raw)
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return {
            "connected": False,
            "last_seen": None,
            "last_seen_label": None,
            "event": None,
        }

    age = datetime.now(timezone.utc) - last_seen
    connected = age <= FRESH_WINDOW
    return {
        "connected": connected,
        "last_seen": last_seen.isoformat(),
        "last_seen_label": _relative_label(age),
        "event": data.get("event"),
    }


def _relative_label(age: timedelta) -> str:
    seconds = int(age.total_seconds())
    if seconds < 60:
        return "just now"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 48:
        return f"{hours}h ago"
    days = hours // 24
    return f"{days}d ago"
