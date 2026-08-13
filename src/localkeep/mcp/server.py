from __future__ import annotations

from mcp.types import ToolAnnotations

from localkeep.db.connection import init_db
from localkeep.mcp.instructions import (
    GET_BANK_DESCRIPTION,
    GET_BY_DATE_DESCRIPTION,
    LIST_BANKS_DESCRIPTION,
    SEARCH_MEMORIES_DESCRIPTION,
    SERVER_INSTRUCTIONS,
)
from localkeep.mcp.tools import (
    tool_get_bank,
    tool_get_memories_by_date_range,
    tool_list_banks,
    tool_search_memories,
)
from localkeep.mcp_status import touch_mcp_heartbeat

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:  # pragma: no cover
    from fastmcp import FastMCP  # type: ignore[no-redef]

READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

mcp = FastMCP(
    "localkeep",
    instructions=SERVER_INSTRUCTIONS,
)


@mcp.tool(
    title="Search personal memories",
    description=SEARCH_MEMORIES_DESCRIPTION,
    annotations=READ_ONLY,
)
def search_memories(
    query: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    entity: str | None = None,
    bank_title: str | None = None,
    limit: int = 10,
) -> str:
    touch_mcp_heartbeat(event="tool")
    return tool_search_memories(
        query=query,
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        bank_title=bank_title,
        limit=limit,
    )


@mcp.tool(
    title="Memories by date range",
    description=GET_BY_DATE_DESCRIPTION,
    annotations=READ_ONLY,
)
def get_memories_by_date_range(
    date_from: str,
    date_to: str,
    entity: str | None = None,
    limit: int = 10,
) -> str:
    touch_mcp_heartbeat(event="tool")
    return tool_get_memories_by_date_range(
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        limit=limit,
    )


@mcp.tool(
    title="List memory banks",
    description=LIST_BANKS_DESCRIPTION,
    annotations=READ_ONLY,
)
def list_banks() -> str:
    touch_mcp_heartbeat(event="tool")
    return tool_list_banks()


@mcp.tool(
    title="Get memory bank",
    description=GET_BANK_DESCRIPTION,
    annotations=READ_ONLY,
)
def get_bank(bank_title: str) -> str:
    touch_mcp_heartbeat(event="tool")
    return tool_get_bank(bank_title)


@mcp.prompt(
    title="Recall timeline context",
    description="Use before answering when prior user-authored context (personal or work) matters.",
)
def recall_timeline_context(topic: str = "", period: str = "") -> str:
    """Suggested workflow when the user's question depends on their curated timeline."""
    parts = [
        "Before answering, call LocalKeep memory tools:",
        "1. search_memories with query/entity and date range if known.",
        "2. If empty, list_banks then get_bank for matching topic or project.",
        "3. Cite event_date and use returned facts verbatim.",
    ]
    if topic.strip():
        parts.insert(1, f'Topic/project: "{topic.strip()}". Search banks and keywords accordingly.')
    if period.strip():
        parts.insert(2, f'Period: "{period.strip()}". Set date_from/date_to accordingly.')
    return "\n".join(parts)


def main() -> None:
    init_db()
    touch_mcp_heartbeat(event="start")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
