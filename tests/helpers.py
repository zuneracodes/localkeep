"""Test helpers — create memories the same way a user does (Hub forms)."""

from __future__ import annotations

from starlette.testclient import TestClient

BOB_BANK_TITLE = "Bob — June 2024"


def create_bank_via_hub(
    client: TestClient,
    title: str,
    description: str = "",
    *,
    expect_redirect: bool = True,
):
    response = client.post(
        "/banks",
        data={"title": title, "description": description},
        follow_redirects=False,
    )
    if expect_redirect:
        assert response.status_code == 303, response.text
        location = response.headers["location"].split("?", 1)[0]
        return location.rstrip("/").split("/")[-1]
    return response


def create_memory_via_hub(
    client: TestClient,
    bank_id: str,
    *,
    title: str,
    content: str,
    event_date: str,
    entities: str = "",
    expect_redirect: bool = True,
):
    response = client.post(
        f"/banks/{bank_id}/memories",
        data={
            "title": title,
            "content": content,
            "event_date": event_date,
            "entities": entities,
        },
        follow_redirects=False,
    )
    if expect_redirect:
        assert response.status_code == 303, response.text
        location = response.headers["location"]
        assert location.startswith(f"/banks/{bank_id}")
        assert "ask=1" in location
        return response
    return response


def populate_bob_june_scenario_via_hub(client: TestClient) -> str:
    """Empty DB → user creates bank + two dated Bob memories in the Hub."""
    bank_id = create_bank_via_hub(
        client,
        BOB_BANK_TITLE,
        "Timeline of events with Bob in June 2024",
    )
    create_memory_via_hub(
        client,
        bank_id,
        title="Bob borrowed money",
        content="Bob borrowed $500 and promised to pay back by end of June.",
        event_date="2024-06-15",
        entities="Bob",
    )
    create_memory_via_hub(
        client,
        bank_id,
        title="Bob stopped replying",
        content="Bob stopped replying to texts after June 20.",
        event_date="2024-06-20",
        entities="Bob",
    )
    return bank_id
