from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from localkeep.config import DB_PATH
from localkeep.db.banks import get_bank_by_title, list_banks
from localkeep.db.connection import get_connection
from localkeep.db.fts import fts_memory_ids
from localkeep.retrieval.dates import parse_iso_date


def _entities_match(entities_json: str, entity: str) -> bool:
    try:
        entities = json.loads(entities_json)
    except json.JSONDecodeError:
        entities = []
    if not isinstance(entities, list):
        return False
    needle = entity.strip().lower()
    return any(str(item).lower() == needle for item in entities)


def _memory_row_to_result(row: sqlite3.Row) -> dict[str, Any]:
    try:
        entities = json.loads(row["entities"])
    except json.JSONDecodeError:
        entities = []
    if not isinstance(entities, list):
        entities = []
    return {
        "id": row["id"],
        "bank_id": row["bank_id"],
        "bank_title": row["bank_title"],
        "title": row["title"],
        "content": row["content"],
        "event_date": row["event_date"],
        "entities": [str(e) for e in entities],
    }


def search_memories(
    query: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    entity: str | None = None,
    bank_title: str | None = None,
    limit: int = 10,
    *,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    if date_from:
        date_from = parse_iso_date(date_from)
    if date_to:
        date_to = parse_iso_date(date_to)

    conn = get_connection(db_path or DB_PATH)
    try:
        sql = """
            SELECT m.id, m.bank_id, b.title AS bank_title,
                   m.title, m.content, m.event_date, m.entities
            FROM memories m
            JOIN memory_banks b ON b.id = m.bank_id
            WHERE 1=1
        """
        params: list[Any] = []

        if date_from:
            sql += " AND m.event_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND m.event_date <= ?"
            params.append(date_to)
        if bank_title:
            sql += " AND b.title LIKE ?"
            params.append(f"%{bank_title.strip()}%")

        fts_ids: list[int] | None = None
        if query and query.strip():
            fts_ids = fts_memory_ids(conn, query)
            if not fts_ids:
                return []
            placeholders = ",".join("?" for _ in fts_ids)
            sql += f" AND m.id IN ({placeholders})"
            params.extend(fts_ids)

        sql += " ORDER BY m.event_date DESC, m.id DESC"

        rows = conn.execute(sql, params).fetchall()
        results = [_memory_row_to_result(row) for row in rows]

        if entity and entity.strip():
            needle = entity.strip().lower()
            filtered: list[dict[str, Any]] = []
            for item in results:
                entity_hit = any(e.lower() == needle for e in item["entities"])
                text_hit = needle in item["content"].lower() or needle in item["title"].lower()
                if entity_hit or text_hit:
                    filtered.append(item)
            results = filtered

        cap = max(0, int(limit))
        return results[:cap]
    finally:
        conn.close()


def get_memories_by_date_range(
    date_from: str,
    date_to: str,
    entity: str | None = None,
    limit: int = 10,
    *,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    return search_memories(
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        limit=limit,
        db_path=db_path,
    )


def list_bank_summaries(*, db_path: Path | None = None) -> list[dict[str, Any]]:
    conn = get_connection(db_path or DB_PATH)
    try:
        return list_banks(conn)
    finally:
        conn.close()


def get_bank_memories(
    bank_title: str,
    limit: int = 50,
    *,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    needle = bank_title.strip()
    if not needle:
        raise ValueError("bank_title is required")

    conn = get_connection(db_path or DB_PATH)
    try:
        bank = get_bank_by_title(conn, needle)
        if bank is None:
            banks = list_banks(conn)
            matches = [b for b in banks if needle.lower() in b["title"].lower()]
            if len(matches) == 1:
                bank = matches[0]
            elif len(matches) > 1:
                titles = ", ".join(repr(b["title"]) for b in matches)
                raise ValueError(
                    f"Ambiguous bank title {needle!r} matches multiple banks: {titles}"
                )
            else:
                return []

        cap = max(0, int(limit))
        rows = conn.execute(
            """
            SELECT m.id, m.bank_id, b.title AS bank_title,
                   m.title, m.content, m.event_date, m.entities
            FROM memories m
            JOIN memory_banks b ON b.id = m.bank_id
            WHERE m.bank_id = ?
            ORDER BY m.event_date DESC, m.id DESC
            LIMIT ?
            """,
            (bank["id"], cap),
        ).fetchall()
        return [_memory_row_to_result(row) for row in rows]
    finally:
        conn.close()
