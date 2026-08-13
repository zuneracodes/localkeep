from __future__ import annotations

from tests.helpers import (
    BOB_BANK_TITLE,
    create_bank_via_hub,
    create_memory_via_hub,
    populate_bob_june_scenario_via_hub,
)


def test_root_redirects_to_banks(hub_client):
    response = hub_client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"


def test_new_user_starts_with_empty_banks(hub_client):
    response = hub_client.get("/banks")
    assert response.status_code == 200
    assert "No memory banks yet" in response.text
    assert "Create your first bank" in response.text
    assert "Getting started" in response.text
    assert "you</strong> keep dated memories" in response.text
    assert "MCP connector" in response.text


def test_new_bank_page_accepts_title_query_and_explains_bank(hub_client):
    response = hub_client.get("/banks/new", params={"title": "COPD research"})
    assert response.status_code == 200
    assert 'value="COPD research"' in response.text
    assert "one timeline" in response.text.lower() or "A bank is one timeline" in response.text
    assert "Start with one topic or period" in response.text


def test_empty_bank_nudges_first_memory(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Empty bank")
    detail = hub_client.get(f"/banks/{bank_id}")
    assert detail.status_code == 200
    assert "This bank is empty" in detail.text
    assert "Add your first memory" in detail.text
    assert "Event date" in detail.text
    assert "Step 2 of 3" in detail.text
    assert "memory-shape" in detail.text or "short label for what happened" in detail.text


def test_first_memory_form_shows_shape_coach(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Coach bank")
    form = hub_client.get(f"/banks/{bank_id}/memories/new")
    assert form.status_code == 200
    assert "Add your first memory" in form.text
    assert "Save &amp; get Claude prompt" in form.text or "Save & get Claude prompt" in form.text
    assert "Help Claude find these memories" in form.text


def test_saving_memory_shows_ask_claude_prompt(hub_client, tmp_path, monkeypatch):
    from localkeep import config
    from localkeep import mcp_status

    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(mcp_status, "DATA_DIR", tmp_path)

    bank_id = create_bank_via_hub(hub_client, "Ask Claude bank")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Kickoff",
        content="Started the COPD pediatric outline.",
        event_date="2026-03-10",
    )
    # Redirect lands with ?ask=1 — not connected yet
    detail = hub_client.get(f"/banks/{bank_id}", params={"ask": "1"})
    assert detail.status_code == 200
    assert "Memory saved." in detail.text
    assert "Saved. Next — connect Claude" in detail.text
    assert "Almost there." in detail.text
    assert "Connect LocalKeep to Claude" in detail.text
    assert 'class="connect-panel"' in detail.text or "connect-panel" in detail.text
    assert "open" in detail.text  # setup expanded when not connected
    assert "Then paste this prompt in Claude" in detail.text
    assert "replace" in detail.text.lower()
    assert "Copy config" in detail.text
    assert "Copy prompt" in detail.text
    assert "Copy instructions" in detail.text
    assert "Ask Claude bank" in detail.text
    assert "2026-03-10" in detail.text
    assert "Using LocalKeep, what do you know about …?" in detail.text
    assert "don't hallucinate details" in detail.text or "don&#39;t hallucinate details" in detail.text
    assert "timeline" in detail.text.lower()
    assert "localkeep-mcp" in detail.text
    assert "claude_desktop_config.json" in detail.text
    assert "Personal preferences" in detail.text
    assert "Timeline memory (LocalKeep)" in detail.text
    # Connect block should appear before the paste-prompt block
    connect_at = detail.text.index("Connect LocalKeep to Claude")
    prompt_at = detail.text.index("Then paste this prompt in Claude")
    assert connect_at < prompt_at

    # After MCP heartbeat: success framing, prompt first, setup collapsed
    mcp_status.touch_mcp_heartbeat(event="start", data_dir=tmp_path)
    connected = hub_client.get(f"/banks/{bank_id}", params={"ask": "1"})
    assert "You’re connected." in connected.text or "You&#39;re connected." in connected.text or "You&rsquo;re connected." in connected.text
    assert "is-ready" in connected.text
    assert "Connection setup (already done)" in connected.text
    assert 'id="connect-panel" open' not in connected.text.replace("  ", " ")
    prompt_heading = "Saved — now ask Claude"
    assert prompt_heading in connected.text
    assert connected.text.index(prompt_heading) < connected.text.index(
        "Connection setup (already done)"
    )

    # Panel also remains when browsing the bank without ?ask=1
    browse = hub_client.get(f"/banks/{bank_id}")
    assert "Ask Claude now" in browse.text
    assert "Copy prompt" in browse.text
    assert "Connection setup (already done)" in browse.text


def test_search_with_no_banks_nudges_create(hub_client):
    response = hub_client.get("/search")
    assert response.status_code == 200
    assert "Nothing to search yet" in response.text
    assert "Create your first bank" in response.text


def test_user_creates_bank_and_memory_via_hub(hub_client):
    bank_id = populate_bob_june_scenario_via_hub(hub_client)

    detail = hub_client.get(f"/banks/{bank_id}")
    assert detail.status_code == 200
    assert BOB_BANK_TITLE in detail.text
    assert "Bob borrowed $500" in detail.text
    assert "Bob stopped replying" in detail.text
    assert "2 memor" in detail.text or "Bob" in detail.text


def test_search_after_manual_hub_entry(hub_client):
    populate_bob_june_scenario_via_hub(hub_client)

    response = hub_client.get(
        "/search",
        params={
            "entity": "Bob",
            "date_from": "2024-06-01",
            "date_to": "2024-06-30",
        },
    )
    assert response.status_code == 200
    assert "Bob borrowed" in response.text
    assert "Bob stopped replying" in response.text
    assert "Results (2)" in response.text


def test_search_empty_results_message(hub_client):
    populate_bob_june_scenario_via_hub(hub_client)
    response = hub_client.get("/search", params={"q": "zzzz_no_match_token"})
    assert response.status_code == 200
    assert "No memories matched your search." in response.text


def test_hub_search_invalid_date_does_not_500(hub_client):
    response = hub_client.get("/search", params={"date_from": "nope"})
    assert response.status_code == 200
    assert "Invalid" in response.text or "invalid" in response.text.lower()
    assert "500" not in response.text


def test_hub_search_fts_syntax_does_not_500(hub_client):
    response = hub_client.get("/search", params={"q": "AND"})
    assert response.status_code == 200
    assert "Invalid search query" in response.text


def test_hub_duplicate_bank_title_does_not_500(hub_client):
    create_bank_via_hub(hub_client, "Same title")
    response = create_bank_via_hub(
        hub_client, "Same title", expect_redirect=False
    )
    assert response.status_code == 400
    assert "already exists" in response.text
    # Still only one bank
    listed = hub_client.get("/banks")
    assert listed.text.count("Same title") == 1


def test_hub_blank_bank_title_rejected(hub_client):
    response = create_bank_via_hub(hub_client, "   ", expect_redirect=False)
    assert response.status_code == 400
    assert "required" in response.text.lower()
    assert "No memory banks yet" in hub_client.get("/banks").text


def test_hub_create_memory_invalid_date_does_not_500(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Dates")
    response = create_memory_via_hub(
        hub_client,
        bank_id,
        title="Bad date",
        content="body",
        event_date="bogus",
        expect_redirect=False,
    )
    assert response.status_code == 400
    assert "event_date" in response.text.lower() or "Invalid" in response.text
    detail = hub_client.get(f"/banks/{bank_id}")
    assert "Bad date" not in detail.text


def test_hub_create_memory_missing_bank_redirects(hub_client):
    response = hub_client.post(
        "/banks/99999/memories",
        data={
            "title": "Orphan",
            "content": "body",
            "event_date": "2024-06-01",
            "entities": "",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"


def test_hub_missing_bank_detail_redirects(hub_client):
    response = hub_client.get("/banks/99999", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"


def test_hub_edit_memory_roundtrip(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Edit bank")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Original",
        content="old body",
        event_date="2024-06-01",
        entities="Bob",
    )
    detail = hub_client.get(f"/banks/{bank_id}")
    assert "Original" in detail.text
    # Find edit link memory id from href
    assert '/memories/' in detail.text
    # Pull first memory id via edit link pattern
    import re

    match = re.search(r'/memories/(\d+)/edit', detail.text)
    assert match
    memory_id = match.group(1)

    response = hub_client.post(
        f"/memories/{memory_id}",
        data={
            "title": "Revised",
            "content": "new body with zebra_token",
            "event_date": "2024-06-11",
            "entities": "Alice, Bob",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    updated = hub_client.get(f"/banks/{bank_id}")
    assert "Revised" in updated.text
    assert "new body with zebra_token" in updated.text
    assert "Original" not in updated.text

    search = hub_client.get("/search", params={"q": "zebra_token"})
    assert "Revised" in search.text


def test_hub_edit_rejects_invalid_date(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Edit bad date")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Keep me",
        content="body",
        event_date="2024-06-01",
    )
    import re

    detail = hub_client.get(f"/banks/{bank_id}")
    memory_id = re.search(r'/memories/(\d+)/edit', detail.text).group(1)
    response = hub_client.post(
        f"/memories/{memory_id}",
        data={
            "title": "Keep me",
            "content": "body",
            "event_date": "not-iso",
            "entities": "",
        },
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "Invalid" in response.text or "event_date" in response.text.lower()


def test_hub_delete_memory_removes_from_bank_and_search(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Delete mem")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Temp memory",
        content="unique_delete_token",
        event_date="2024-06-01",
    )
    import re

    detail = hub_client.get(f"/banks/{bank_id}")
    memory_id = re.search(r'/memories/(\d+)/edit', detail.text).group(1)
    response = hub_client.post(
        f"/memories/{memory_id}/delete", follow_redirects=False
    )
    assert response.status_code == 303
    assert "Temp memory" not in hub_client.get(f"/banks/{bank_id}").text
    search = hub_client.get("/search", params={"q": "unique_delete_token"})
    assert "No memories matched" in search.text


def test_hub_delete_bank_cascades_ui(hub_client):
    bank_id = populate_bob_june_scenario_via_hub(hub_client)
    response = hub_client.post(f"/banks/{bank_id}/delete", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"
    listed = hub_client.get("/banks")
    assert "No memory banks yet" in listed.text
    search = hub_client.get(
        "/search",
        params={"entity": "Bob", "date_from": "2024-06-01", "date_to": "2024-06-30"},
    )
    assert "No memories matched" in search.text


def test_hub_edit_missing_memory_redirects(hub_client):
    response = hub_client.get("/memories/99999/edit", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"


def test_hub_delete_missing_memory_redirects(hub_client):
    response = hub_client.post("/memories/99999/delete", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/banks"


def test_hub_entities_comma_field_persisted(hub_client):
    bank_id = create_bank_via_hub(hub_client, "Entities")
    create_memory_via_hub(
        hub_client,
        bank_id,
        title="Tagged",
        content="body",
        event_date="2024-06-01",
        entities=" Alice , Bob, COPD ",
    )
    detail = hub_client.get(f"/banks/{bank_id}")
    assert "Alice" in detail.text
    assert "Bob" in detail.text
    assert "COPD" in detail.text
