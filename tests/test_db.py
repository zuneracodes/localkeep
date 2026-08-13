from __future__ import annotations

import pytest

from localkeep.db import banks as banks_db
from localkeep.db import memories as memories_db
from localkeep.db.fts import fts_memory_ids, rebuild_fts


def test_init_db_creates_tables_and_fts(conn):
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        ).fetchall()
    }
    assert "memory_banks" in tables
    assert "memories" in tables
    assert "memories_fts" in tables

    triggers = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger'"
        ).fetchall()
    }
    assert "memories_ai" in triggers
    assert "memories_ad" in triggers
    assert "memories_au" in triggers


def test_crud_bank_and_memory(conn):
    bank = banks_db.create_bank(conn, "Test bank", "desc")
    memory = memories_db.create_memory(
        conn,
        bank["id"],
        "Event",
        "Something happened",
        "2024-06-15",
        ["Bob"],
    )
    assert memory["title"] == "Event"
    assert memory["content"] == "Something happened"
    assert memory["event_date"] == "2024-06-15"
    assert memory["entities"] == ["Bob"]

    updated = memories_db.update_memory(
        conn,
        memory["id"],
        title="Updated",
        content="New content",
        event_date="2024-06-16",
        entities=["Bob", "Alice"],
    )
    assert updated is not None
    assert updated["title"] == "Updated"
    assert updated["content"] == "New content"
    assert updated["event_date"] == "2024-06-16"
    assert updated["entities"] == ["Bob", "Alice"]

    listed = memories_db.list_memories(conn, bank["id"])
    assert len(listed) == 1

    assert memories_db.delete_memory(conn, memory["id"]) is True
    assert memories_db.get_memory(conn, memory["id"]) is None
    assert memories_db.delete_memory(conn, memory["id"]) is False
    assert memories_db.update_memory(
        conn,
        memory["id"],
        title="Ghost",
        content="Nope",
        event_date="2024-01-01",
    ) is None


def test_create_bank_rejects_blank_and_duplicate(conn):
    with pytest.raises(ValueError, match="required"):
        banks_db.create_bank(conn, "   ")
    banks_db.create_bank(conn, "Unique")
    with pytest.raises(ValueError, match="already exists"):
        banks_db.create_bank(conn, "Unique")
    with pytest.raises(ValueError, match="already exists"):
        banks_db.create_bank(conn, " Unique ")


def test_create_memory_validates_fields_and_bank(conn):
    bank = banks_db.create_bank(conn, "Valid bank")
    with pytest.raises(ValueError, match="title"):
        memories_db.create_memory(conn, bank["id"], "  ", "body", "2024-01-01")
    with pytest.raises(ValueError, match="content"):
        memories_db.create_memory(conn, bank["id"], "T", "  ", "2024-01-01")
    with pytest.raises(ValueError, match="event_date"):
        memories_db.create_memory(conn, bank["id"], "T", "body", "not-a-date")
    with pytest.raises(ValueError, match="does not exist"):
        memories_db.create_memory(conn, 99999, "T", "body", "2024-01-01")


def test_parse_entities_field():
    assert memories_db.parse_entities_field("") == []
    assert memories_db.parse_entities_field("  ") == []
    assert memories_db.parse_entities_field("Alice, Bob,  COPD ,") == [
        "Alice",
        "Bob",
        "COPD",
    ]


def test_delete_bank_cascades_memories(conn):
    bank = banks_db.create_bank(conn, "Cascade bank")
    memories_db.create_memory(conn, bank["id"], "A", "content", "2024-01-01")
    assert banks_db.delete_bank(conn, bank["id"]) is True
    assert banks_db.get_bank(conn, bank["id"]) is None
    assert conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0] == 0
    assert banks_db.delete_bank(conn, bank["id"]) is False


def test_fts_trigger_indexes_insert_without_rebuild(conn):
    bank = banks_db.create_bank(conn, "FTS bank")
    memory = memories_db.create_memory(
        conn,
        bank["id"],
        "UniqueKeywordTitle",
        "Body with searchable token xyzzy",
        "2024-06-01",
    )
    # Production path: AFTER INSERT trigger — no rebuild_fts needed.
    ids = fts_memory_ids(conn, "xyzzy")
    assert memory["id"] in ids


def test_fts_updates_and_deletes_index(conn):
    bank = banks_db.create_bank(conn, "FTS update bank")
    memory = memories_db.create_memory(
        conn,
        bank["id"],
        "Old title",
        "contains alpha_token",
        "2024-06-01",
    )
    assert memory["id"] in fts_memory_ids(conn, "alpha_token")

    memories_db.update_memory(
        conn,
        memory["id"],
        title="New title",
        content="contains beta_token",
        event_date="2024-06-02",
    )
    assert memory["id"] not in fts_memory_ids(conn, "alpha_token")
    assert memory["id"] in fts_memory_ids(conn, "beta_token")

    memories_db.delete_memory(conn, memory["id"])
    assert fts_memory_ids(conn, "beta_token") == []


def test_fts_invalid_syntax_raises_value_error(conn):
    with pytest.raises(ValueError, match="Invalid search query"):
        fts_memory_ids(conn, "AND")
    with pytest.raises(ValueError, match="Invalid search query"):
        fts_memory_ids(conn, '"unbalanced')


def test_fts_empty_query_returns_no_ids(conn):
    assert fts_memory_ids(conn, "") == []
    assert fts_memory_ids(conn, "   ") == []


def test_rebuild_fts_still_works(conn):
    bank = banks_db.create_bank(conn, "Rebuild bank")
    memories_db.create_memory(
        conn, bank["id"], "T", "token_rebuild_me", "2024-01-01"
    )
    rebuild_fts(conn)
    assert fts_memory_ids(conn, "token_rebuild_me")


def test_corrupt_entities_json_does_not_crash(conn):
    bank = banks_db.create_bank(conn, "Corrupt entities")
    cur = conn.execute(
        """
        INSERT INTO memories (bank_id, title, content, event_date, entities)
        VALUES (?, ?, ?, ?, ?)
        """,
        (bank["id"], "Broken", "body", "2024-01-01", "{not-json"),
    )
    conn.commit()
    memory_id = int(cur.lastrowid)
    loaded = memories_db.get_memory(conn, memory_id)
    assert loaded is not None
    assert loaded["entities"] == []
    listed = memories_db.list_memories(conn, bank["id"])
    assert listed[0]["entities"] == []
