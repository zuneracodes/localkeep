from __future__ import annotations

import json

from localkeep.mcp.tools import (
    tool_get_bank,
    tool_get_memories_by_date_range,
    tool_list_banks,
    tool_search_memories,
)
from tests.helpers import (
    BOB_BANK_TITLE,
    create_bank_via_hub,
    create_memory_via_hub,
    populate_bob_june_scenario_via_hub,
)


def test_mcp_search_after_hub_entry(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)

    payload = json.loads(
        tool_search_memories(
            entity="Bob",
            date_from="2024-06-01",
            date_to="2024-06-30",
            db_path=db_path,
        )
    )
    assert isinstance(payload, list)
    assert len(payload) == 2
    titles = {item["title"] for item in payload}
    assert "Bob borrowed money" in titles
    assert all(item["event_date"].startswith("2024-06") for item in payload)
    assert all(item["entities"] == ["Bob"] for item in payload)


def test_mcp_get_by_date_range(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)

    payload = json.loads(
        tool_get_memories_by_date_range(
            "2024-06-01",
            "2024-06-30",
            entity="Bob",
            db_path=db_path,
        )
    )
    assert len(payload) == 2


def test_mcp_list_banks(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)

    payload = json.loads(tool_list_banks(db_path=db_path))
    titles = {item["title"] for item in payload}
    assert BOB_BANK_TITLE in titles


def test_mcp_list_banks_empty(db_path):
    assert json.loads(tool_list_banks(db_path=db_path)) == []


def test_mcp_get_bank(hub_client, db_path):
    populate_bob_june_scenario_via_hub(hub_client)

    payload = json.loads(tool_get_bank(BOB_BANK_TITLE, db_path=db_path))
    assert isinstance(payload, list)
    assert len(payload) == 2


def test_mcp_get_bank_missing_on_empty_db(db_path):
    payload = json.loads(tool_get_bank("Does not exist", db_path=db_path))
    assert payload["memories"] == []
    assert "No bank found" in payload["error"]


def test_mcp_get_bank_blank_title(db_path):
    payload = json.loads(tool_get_bank("  ", db_path=db_path))
    assert payload["memories"] == []
    assert payload["error"] == "bank_title is required"


def test_mcp_get_bank_ambiguous(hub_client, db_path):
    create_bank_via_hub(hub_client, "COPD pediatric")
    create_bank_via_hub(hub_client, "COPD adult")
    payload = json.loads(tool_get_bank("COPD", db_path=db_path))
    assert payload["memories"] == []
    assert "Ambiguous" in payload["error"]


def test_mcp_search_invalid_date_returns_error_json(db_path):
    payload = json.loads(
        tool_search_memories(date_from="not-a-date", db_path=db_path)
    )
    assert payload["results"] == []
    assert "error" in payload


def test_mcp_search_fts_syntax_error_returns_error_json(hub_client, db_path):
    create_bank_via_hub(hub_client, "Any")
    payload = json.loads(tool_search_memories(query="AND", db_path=db_path))
    assert payload["results"] == []
    assert "Invalid search query" in payload["error"]


def test_mcp_search_with_bank_title_and_query(hub_client, db_path):
    a = create_bank_via_hub(hub_client, "COPD research")
    b = create_bank_via_hub(hub_client, "Other")
    create_memory_via_hub(
        hub_client,
        a,
        title="COPD note",
        content="pediatric outline",
        event_date="2026-03-01",
    )
    create_memory_via_hub(
        hub_client,
        b,
        title="Noise",
        content="pediatric mention elsewhere",
        event_date="2026-03-02",
    )
    payload = json.loads(
        tool_search_memories(
            query="pediatric",
            bank_title="COPD",
            db_path=db_path,
        )
    )
    assert len(payload) == 1
    assert payload[0]["bank_title"] == "COPD research"


def test_mcp_date_range_invalid_returns_error_json(db_path):
    payload = json.loads(
        tool_get_memories_by_date_range("bad", "2024-06-30", db_path=db_path)
    )
    assert payload["results"] == []
    assert "error" in payload
