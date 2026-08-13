from __future__ import annotations

import pytest

from localkeep.db import banks as banks_db
from localkeep.db import memories as memories_db
from localkeep.db.connection import get_connection
from localkeep.retrieval.search import (
    get_bank_memories,
    get_memories_by_date_range,
    list_bank_summaries,
    search_memories,
)
from tests.helpers import (
    BOB_BANK_TITLE,
    create_bank_via_hub,
    create_memory_via_hub,
    populate_bob_june_scenario_via_hub,
)


def test_bob_june_search_after_hub_entry(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)

    results = search_memories(
        entity="Bob",
        date_from="2024-06-01",
        date_to="2024-06-30",
        db_path=db_path,
    )
    assert len(results) == 2
    titles = {r["title"] for r in results}
    assert "Bob borrowed money" in titles
    assert "Bob stopped replying" in titles
    assert results[0]["event_date"] >= results[1]["event_date"]
    assert all(r["entities"] == ["Bob"] for r in results)


def test_date_range_excludes_memory_outside_month(hub_client, db_path):
    bank_id = populate_bob_june_scenario_via_hub(hub_client)
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="July follow-up",
        content="Bob emailed in July.",
        event_date="2024-07-05",
        entities="Bob",
    )

    results = search_memories(
        entity="Bob",
        date_from="2024-06-01",
        date_to="2024-06-30",
        db_path=db_path,
    )
    titles = {r["title"] for r in results}
    assert "July follow-up" not in titles
    assert len(results) == 2
    assert all(r["event_date"].startswith("2024-06") for r in results)


def test_search_inclusive_date_bounds(hub_client, db_path):
    bank_id = create_bank_via_hub(hub_client, "Bounds")
    create_memory_via_hub(
        hub_client, bank_id, title="On from", content="a", event_date="2024-06-01"
    )
    create_memory_via_hub(
        hub_client, bank_id, title="On to", content="b", event_date="2024-06-30"
    )
    create_memory_via_hub(
        hub_client, bank_id, title="Before", content="c", event_date="2024-05-31"
    )
    create_memory_via_hub(
        hub_client, bank_id, title="After", content="d", event_date="2024-07-01"
    )

    results = search_memories(
        date_from="2024-06-01",
        date_to="2024-06-30",
        db_path=db_path,
    )
    titles = {r["title"] for r in results}
    assert titles == {"On from", "On to"}


def test_inverted_date_range_returns_empty(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)
    assert (
        search_memories(
            date_from="2024-06-30",
            date_to="2024-06-01",
            db_path=db_path,
        )
        == []
    )


def test_search_by_query_fts_keyword(hub_client, db_path):
    bank_id = create_bank_via_hub(hub_client, "COPD research")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Pediatric note",
        content="Drafted pediatric COPD paper outline",
        event_date="2026-03-10",
    )
    results = search_memories(query="pediatric", db_path=db_path)
    assert len(results) == 1
    assert results[0]["title"] == "Pediatric note"
    assert search_memories(query="zzzz_no_match", db_path=db_path) == []


def test_search_invalid_date_raises(db_path):
    with pytest.raises(ValueError):
        search_memories(date_from="nope", db_path=db_path)


def test_search_fts_syntax_error_raises(hub_client, db_path):
    create_bank_via_hub(hub_client, "Any")
    with pytest.raises(ValueError, match="Invalid search query"):
        search_memories(query="AND", db_path=db_path)


def test_search_bank_title_filter(hub_client, db_path):
    a = create_bank_via_hub(hub_client, "COPD research")
    b = create_bank_via_hub(hub_client, "Bob — June 2024")
    create_memory_via_hub(
        hub_client, a, title="COPD note", content="kids", event_date="2026-03-01"
    )
    create_memory_via_hub(
        hub_client, b, title="Bob note", content="loan", event_date="2024-06-01"
    )
    results = search_memories(bank_title="COPD", db_path=db_path)
    assert len(results) == 1
    assert results[0]["bank_title"] == "COPD research"


def test_search_limit_caps_and_zero(hub_client, db_path):
    bank_id = populate_bob_june_scenario_via_hub(hub_client)
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Third",
        content="extra",
        event_date="2024-06-25",
        entities="Bob",
    )
    assert len(search_memories(entity="Bob", limit=1, db_path=db_path)) == 1
    assert search_memories(entity="Bob", limit=0, db_path=db_path) == []
    assert search_memories(entity="Bob", limit=-5, db_path=db_path) == []


def test_entity_exact_list_and_title_substring(hub_client, db_path):
    bank_id = create_bank_via_hub(hub_client, "People")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Bobby visit",
        content="Met Bobby at cafe",
        event_date="2024-06-01",
        entities="Bobby",
    )
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Unrelated",
        content="No names here",
        event_date="2024-06-02",
        entities="Alice",
    )
    # entity list exact match
    by_entity = search_memories(entity="Bobby", db_path=db_path)
    assert {r["title"] for r in by_entity} == {"Bobby visit"}
    # title/content substring still matches "Bob"
    by_substr = search_memories(entity="Bob", db_path=db_path)
    assert {r["title"] for r in by_substr} == {"Bobby visit"}


def test_get_memories_by_date_range(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)
    results = get_memories_by_date_range(
        "2024-06-01",
        "2024-06-30",
        entity="Bob",
        db_path=db_path,
    )
    assert len(results) == 2
    assert {r["title"] for r in results} == {
        "Bob borrowed money",
        "Bob stopped replying",
    }


def test_list_banks_after_hub_entry(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)
    banks = list_bank_summaries(db_path=db_path)
    titles = {b["title"] for b in banks}
    assert BOB_BANK_TITLE in titles
    bob = next(b for b in banks if b["title"] == BOB_BANK_TITLE)
    assert bob["memory_count"] == 2


def test_get_bank_memories_exact_and_partial(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)
    create_bank_via_hub(hub_client, "COPD pediatric")

    memories = get_bank_memories(BOB_BANK_TITLE, db_path=db_path)
    assert len(memories) == 2
    assert memories[0]["bank_title"] == BOB_BANK_TITLE

    partial = get_bank_memories("COPD", db_path=db_path)
    assert partial == []  # bank exists but has zero memories

    create_memory_via_hub(
        hub_client,
        str(
            next(
                b["id"]
                for b in list_bank_summaries(db_path=db_path)
                if b["title"] == "COPD pediatric"
            )
        ),
        title="Note",
        content="kids",
        event_date="2026-03-01",
    )
    assert len(get_bank_memories("COPD", db_path=db_path)) == 1


def test_get_bank_memories_ambiguous_raises(hub_client, db_path):
    create_bank_via_hub(hub_client, "COPD pediatric")
    create_bank_via_hub(hub_client, "COPD adult")
    with pytest.raises(ValueError, match="Ambiguous"):
        get_bank_memories("COPD", db_path=db_path)


def test_get_bank_memories_blank_title_raises(db_path):
    with pytest.raises(ValueError, match="required"):
        get_bank_memories("  ", db_path=db_path)


def test_empty_db_returns_empty(db_path):
    assert search_memories(db_path=db_path) == []
    assert list_bank_summaries(db_path=db_path) == []
    assert get_bank_memories("Anything", db_path=db_path) == []


def test_unicode_round_trip(hub_client, db_path):
    bank_id = create_bank_via_hub(hub_client, "José — café notes")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="日本語メモ",
        content="Discussed café plans with José",
        event_date="2024-06-10",
        entities="José",
    )
    results = search_memories(entity="José", db_path=db_path)
    assert len(results) == 1
    assert results[0]["title"] == "日本語メモ"
    by_query = search_memories(query="café", db_path=db_path)
    assert len(by_query) == 1


def test_corrupt_entities_row_survives_search(db_path):
    conn = get_connection(db_path)
    bank = banks_db.create_bank(conn, "Broken JSON bank")
    conn.execute(
        """
        INSERT INTO memories (bank_id, title, content, event_date, entities)
        VALUES (?, ?, ?, ?, ?)
        """,
        (bank["id"], "Broken", "body mentions Bob", "2024-06-01", "{bad"),
    )
    conn.commit()
    conn.close()

    results = search_memories(entity="Bob", db_path=db_path)
    assert len(results) == 1
    assert results[0]["entities"] == []
