from __future__ import annotations

import sqlite3
from typing import Any


def list_banks(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT b.id, b.title, b.description, b.created_at,
               COUNT(m.id) AS memory_count
        FROM memory_banks b
        LEFT JOIN memories m ON m.bank_id = b.id
        GROUP BY b.id
        ORDER BY b.title
        """
    ).fetchall()
    return [dict(row) for row in rows]


def get_bank(conn: sqlite3.Connection, bank_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT id, title, description, created_at FROM memory_banks WHERE id = ?",
        (bank_id,),
    ).fetchone()
    return dict(row) if row else None


def get_bank_by_title(conn: sqlite3.Connection, title: str) -> dict[str, Any] | None:
    row = conn.execute(
        "SELECT id, title, description, created_at FROM memory_banks WHERE title = ?",
        (title,),
    ).fetchone()
    return dict(row) if row else None


def create_bank(
    conn: sqlite3.Connection,
    title: str,
    description: str | None = None,
) -> dict[str, Any]:
    cleaned = title.strip()
    if not cleaned:
        raise ValueError("Bank title is required")
    try:
        cur = conn.execute(
            "INSERT INTO memory_banks (title, description) VALUES (?, ?)",
            (cleaned, description.strip() if description else None),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"A bank titled {cleaned!r} already exists") from exc
    bank = get_bank(conn, int(cur.lastrowid))
    assert bank is not None
    return bank


def delete_bank(conn: sqlite3.Connection, bank_id: int) -> bool:
    cur = conn.execute("DELETE FROM memory_banks WHERE id = ?", (bank_id,))
    conn.commit()
    return cur.rowcount > 0
