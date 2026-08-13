from __future__ import annotations

import sqlite3


def rebuild_fts(conn: sqlite3.Connection) -> None:
    """Rebuild FTS index from memories table (used after bulk load)."""
    conn.execute("INSERT INTO memories_fts(memories_fts) VALUES ('rebuild')")
    conn.commit()


def fts_memory_ids(conn: sqlite3.Connection, query: str) -> list[int]:
    if not query.strip():
        return []
    try:
        rows = conn.execute(
            """
            SELECT rowid FROM memories_fts
            WHERE memories_fts MATCH ?
            ORDER BY rank
            """,
            (query.strip(),),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        # FTS5 treats operators like AND/OR and quotes as syntax — bad user input.
        raise ValueError(f"Invalid search query: {exc}") from exc
    return [int(row[0]) for row in rows]
