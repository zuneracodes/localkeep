from __future__ import annotations

import json
import sqlite3
from typing import Any

from localkeep.retrieval.dates import parse_iso_date


def _parse_entities(raw: str) -> list[str]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _require_memory_fields(title: str, content: str, event_date: str) -> tuple[str, str, str]:
    cleaned_title = title.strip()
    cleaned_content = content.strip()
    if not cleaned_title:
        raise ValueError("Memory title is required")
    if not cleaned_content:
        raise ValueError("Memory content is required")
    try:
        cleaned_date = parse_iso_date(event_date)
    except ValueError as exc:
        raise ValueError(f"Invalid event_date (expected YYYY-MM-DD): {event_date!r}") from exc
    return cleaned_title, cleaned_content, cleaned_date



def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["entities"] = _parse_entities(data.get("entities", "[]"))
    return data


def list_memories(conn: sqlite3.Connection, bank_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, bank_id, title, content, event_date, entities, created_at, updated_at
        FROM memories
        WHERE bank_id = ?
        ORDER BY event_date DESC, id DESC
        """,
        (bank_id,),
    ).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_memory(conn: sqlite3.Connection, memory_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT id, bank_id, title, content, event_date, entities, created_at, updated_at
        FROM memories
        WHERE id = ?
        """,
        (memory_id,),
    ).fetchone()
    return _row_to_dict(row) if row else None


def create_memory(
    conn: sqlite3.Connection,
    bank_id: int,
    title: str,
    content: str,
    event_date: str,
    entities: list[str] | None = None,
) -> dict[str, Any]:
    cleaned_title, cleaned_content, cleaned_date = _require_memory_fields(
        title, content, event_date
    )
    entities_json = json.dumps(entities or [])
    try:
        cur = conn.execute(
            """
            INSERT INTO memories (bank_id, title, content, event_date, entities)
            VALUES (?, ?, ?, ?, ?)
            """,
            (bank_id, cleaned_title, cleaned_content, cleaned_date, entities_json),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Bank {bank_id} does not exist") from exc
    memory = get_memory(conn, int(cur.lastrowid))
    assert memory is not None
    return memory


def update_memory(
    conn: sqlite3.Connection,
    memory_id: int,
    *,
    title: str,
    content: str,
    event_date: str,
    entities: list[str] | None = None,
) -> dict[str, Any] | None:
    cleaned_title, cleaned_content, cleaned_date = _require_memory_fields(
        title, content, event_date
    )
    entities_json = json.dumps(entities or [])
    cur = conn.execute(
        """
        UPDATE memories
        SET title = ?, content = ?, event_date = ?, entities = ?,
            updated_at = datetime('now')
        WHERE id = ?
        """,
        (cleaned_title, cleaned_content, cleaned_date, entities_json, memory_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        return None
    return get_memory(conn, memory_id)


def delete_memory(conn: sqlite3.Connection, memory_id: int) -> bool:
    cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    conn.commit()
    return cur.rowcount > 0


def parse_entities_field(raw: str) -> list[str]:
    """Parse comma-separated form input into entity list."""
    if not raw or not raw.strip():
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]
