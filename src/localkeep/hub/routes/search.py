from __future__ import annotations

from fastapi import APIRouter, Request

from localkeep.hub.deps import render
from localkeep.retrieval.search import list_bank_summaries, search_memories

router = APIRouter()


@router.get("/search")
def search_page(
    request: Request,
    q: str = "",
    date_from: str = "",
    date_to: str = "",
    entity: str = "",
):
    results: list = []
    error: str | None = None
    searched = bool(q or entity or date_from or date_to)
    has_banks = bool(list_bank_summaries())
    if searched:
        try:
            results = search_memories(
                query=q or None,
                date_from=date_from or None,
                date_to=date_to or None,
                entity=entity or None,
                limit=50,
            )
        except ValueError as exc:
            error = str(exc)
            results = []
    return render(
        request,
        "search/results.html",
        results=results,
        q=q,
        date_from=date_from,
        date_to=date_to,
        entity=entity,
        error=error,
        searched=searched,
        has_banks=has_banks,
    )
