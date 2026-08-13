from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from localkeep.retrieval.search import (
    get_bank_memories,
    get_memories_by_date_range,
    list_bank_summaries,
    search_memories,
)


def _json_response(data: Any) -> str:
    return json.dumps(data, indent=2)


def tool_search_memories(
    query: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    entity: str | None = None,
    bank_title: str | None = None,
    limit: int = 10,
    *,
    db_path: Path | None = None,
) -> str:
    try:
        results = search_memories(
            query=query,
            date_from=date_from,
            date_to=date_to,
            entity=entity,
            bank_title=bank_title,
            limit=limit,
            db_path=db_path,
        )
        return _json_response(results)
    except ValueError as exc:
        return _json_response({"error": str(exc), "results": []})


def tool_get_memories_by_date_range(
    date_from: str,
    date_to: str,
    entity: str | None = None,
    limit: int = 10,
    *,
    db_path: Path | None = None,
) -> str:
    try:
        results = get_memories_by_date_range(
            date_from=date_from,
            date_to=date_to,
            entity=entity,
            limit=limit,
            db_path=db_path,
        )
        return _json_response(results)
    except ValueError as exc:
        return _json_response({"error": str(exc), "results": []})


def tool_list_banks(*, db_path: Path | None = None) -> str:
    banks = list_bank_summaries(db_path=db_path)
    return _json_response(banks)


def tool_get_bank(
    bank_title: str,
    *,
    db_path: Path | None = None,
) -> str:
    if not bank_title.strip():
        return _json_response({"error": "bank_title is required", "memories": []})
    try:
        memories = get_bank_memories(bank_title, db_path=db_path)
    except ValueError as exc:
        return _json_response({"error": str(exc), "memories": []})
    if not memories:
        return _json_response(
            {
                "error": f"No bank found matching {bank_title!r}",
                "memories": [],
            }
        )
    return _json_response(memories)
