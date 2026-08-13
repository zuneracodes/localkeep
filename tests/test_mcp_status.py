from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from localkeep.mcp_status import read_mcp_status, touch_mcp_heartbeat


def test_heartbeat_marks_connector_seen(tmp_path: Path):
    assert read_mcp_status(data_dir=tmp_path)["connected"] is False
    touch_mcp_heartbeat(event="start", data_dir=tmp_path)
    status = read_mcp_status(data_dir=tmp_path)
    assert status["connected"] is True
    assert status["last_seen_label"] == "just now"
    assert status["event"] == "start"


def test_stale_heartbeat_is_not_connected(tmp_path: Path):
    path = tmp_path / "mcp_heartbeat.json"
    old = datetime.now(timezone.utc) - timedelta(days=5)
    path.write_text(
        f'{{"last_seen": "{old.isoformat()}", "event": "start"}}\n',
        encoding="utf-8",
    )
    status = read_mcp_status(data_dir=tmp_path)
    assert status["connected"] is False
    assert status["last_seen_label"] is not None
