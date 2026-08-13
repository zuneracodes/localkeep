from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from localkeep.db import banks as banks_db
from localkeep.db import memories as memories_db
from localkeep.hub.deps import get_db, render

router = APIRouter()


@router.get("/banks/{bank_id}/memories/new")
def new_memory_page(
    request: Request,
    bank_id: int,
    conn: sqlite3.Connection = Depends(get_db),
):
    bank = banks_db.get_bank(conn, bank_id)
    if bank is None:
        return RedirectResponse(url="/banks", status_code=303)
    existing = memories_db.list_memories(conn, bank_id)
    return render(
        request,
        "memories/new.html",
        bank=bank,
        error=None,
        title="",
        content="",
        event_date="",
        entities="",
        first_memory=len(existing) == 0,
    )


@router.post("/banks/{bank_id}/memories")
def create_memory(
    request: Request,
    bank_id: int,
    title: str = Form(...),
    content: str = Form(...),
    event_date: str = Form(...),
    entities: str = Form(""),
    conn: sqlite3.Connection = Depends(get_db),
):
    bank = banks_db.get_bank(conn, bank_id)
    if bank is None:
        return RedirectResponse(url="/banks", status_code=303)

    was_empty = len(memories_db.list_memories(conn, bank_id)) == 0
    entity_list = memories_db.parse_entities_field(entities)
    try:
        memories_db.create_memory(
            conn,
            bank_id,
            title,
            content,
            event_date,
            entity_list,
        )
    except ValueError as exc:
        return render(
            request,
            "memories/new.html",
            status_code=400,
            bank=bank,
            error=str(exc),
            title=title,
            content=content,
            event_date=event_date,
            entities=entities,
            first_memory=was_empty,
        )
    # After save, send them to the Claude payoff step (first memory especially).
    return RedirectResponse(url=f"/banks/{bank_id}?ask=1", status_code=303)


@router.get("/memories/{memory_id}/edit")
def edit_memory_page(
    request: Request,
    memory_id: int,
    conn: sqlite3.Connection = Depends(get_db),
):
    memory = memories_db.get_memory(conn, memory_id)
    if memory is None:
        return RedirectResponse(url="/banks", status_code=303)
    bank = banks_db.get_bank(conn, memory["bank_id"])
    entities_str = ", ".join(memory["entities"])
    return render(
        request,
        "memories/edit.html",
        memory=memory,
        bank=bank,
        entities_str=entities_str,
        error=None,
    )


@router.post("/memories/{memory_id}")
def update_memory(
    request: Request,
    memory_id: int,
    title: str = Form(...),
    content: str = Form(...),
    event_date: str = Form(...),
    entities: str = Form(""),
    conn: sqlite3.Connection = Depends(get_db),
):
    existing = memories_db.get_memory(conn, memory_id)
    if existing is None:
        return RedirectResponse(url="/banks", status_code=303)

    bank = banks_db.get_bank(conn, existing["bank_id"])
    entity_list = memories_db.parse_entities_field(entities)
    try:
        memory = memories_db.update_memory(
            conn,
            memory_id,
            title=title,
            content=content,
            event_date=event_date,
            entities=entity_list,
        )
    except ValueError as exc:
        return render(
            request,
            "memories/edit.html",
            status_code=400,
            memory={
                **existing,
                "title": title,
                "content": content,
                "event_date": event_date,
                "entities": entity_list,
            },
            bank=bank,
            entities_str=entities,
            error=str(exc),
        )
    if memory is None:
        return RedirectResponse(url="/banks", status_code=303)
    return RedirectResponse(url=f"/banks/{memory['bank_id']}", status_code=303)


@router.post("/memories/{memory_id}/delete")
def delete_memory(
    memory_id: int,
    conn: sqlite3.Connection = Depends(get_db),
):
    memory = memories_db.get_memory(conn, memory_id)
    bank_id = memory["bank_id"] if memory else None
    memories_db.delete_memory(conn, memory_id)
    if bank_id is not None:
        return RedirectResponse(url=f"/banks/{bank_id}", status_code=303)
    return RedirectResponse(url="/banks", status_code=303)
