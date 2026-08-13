from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse

from localkeep.config import PREFERENCES_PATH, REPO_ROOT, scripts_dir
from localkeep.db import banks as banks_db
from localkeep.db import memories as memories_db
from localkeep.hub.deps import get_db, render
from localkeep.mcp_status import read_mcp_status

router = APIRouter()


def _mcp_binary_path() -> Path:
    """Resolve localkeep-mcp for this install (never bake in a username)."""
    found = shutil.which("localkeep-mcp")
    if found:
        return Path(found).resolve()
    # Same env as the running Hub (pip/uv install or editable .venv)
    sibling = scripts_dir() / "localkeep-mcp"
    if sibling.exists():
        return sibling.resolve()
    # Source checkout fallback
    return (REPO_ROOT / ".venv" / "bin" / "localkeep-mcp").resolve()


def _mcp_config_snippet() -> str:
    command = _mcp_binary_path()
    return (
        '{\n'
        '  "mcpServers": {\n'
        '    "localkeep": {\n'
        f'      "command": "{command}",\n'
        '      "args": []\n'
        '    }\n'
        '  }\n'
        '}'
    )


def _claude_preferences_snippet() -> str:
    """Text to paste into Claude's Profile → Personal preferences field."""
    text = PREFERENCES_PATH.read_text(encoding="utf-8")
    if "---" in text:
        text = text.split("---", 1)[1]
    return text.strip() + "\n"


@router.get("/banks")
def list_banks_page(
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
):
    banks = banks_db.list_banks(conn)
    return render(request, "banks/list.html", banks=banks)


@router.get("/banks/new")
def new_bank_page(request: Request, title: str = ""):
    return render(
        request,
        "banks/new.html",
        error=None,
        title=title,
        description="",
    )


@router.post("/banks")
def create_bank(
    request: Request,
    title: str = Form(...),
    description: str = Form(""),
    conn: sqlite3.Connection = Depends(get_db),
):
    try:
        bank = banks_db.create_bank(conn, title, description or None)
    except ValueError as exc:
        return render(
            request,
            "banks/new.html",
            status_code=400,
            error=str(exc),
            title=title,
            description=description,
        )
    return RedirectResponse(url=f"/banks/{bank['id']}", status_code=303)


@router.get("/banks/{bank_id}")
def bank_detail(
    request: Request,
    bank_id: int,
    ask: str = "",
    conn: sqlite3.Connection = Depends(get_db),
):
    bank = banks_db.get_bank(conn, bank_id)
    if bank is None:
        return RedirectResponse(url="/banks", status_code=303)
    memories = memories_db.list_memories(conn, bank_id)
    just_saved = ask in {"1", "true", "yes"} and bool(memories)
    claude_prompt = (
        "Using LocalKeep, what do you know about …? "
        "Search my memories, quote what I wrote, and place it on a timeline — "
        "don't hallucinate details I didn't store."
    ) if memories else ""
    prompt_dates = sorted({m["event_date"] for m in memories if m.get("event_date")})
    mcp_status = read_mcp_status()
    return render(
        request,
        "banks/detail.html",
        bank=bank,
        memories=memories,
        just_saved=just_saved,
        claude_prompt=claude_prompt,
        prompt_dates=prompt_dates[:3],
        mcp_config_snippet=_mcp_config_snippet(),
        preferences_snippet=_claude_preferences_snippet(),
        mcp_connected=mcp_status["connected"],
        mcp_last_seen_label=mcp_status["last_seen_label"],
    )


@router.post("/banks/{bank_id}/delete")
def delete_bank(
    bank_id: int,
    conn: sqlite3.Connection = Depends(get_db),
):
    banks_db.delete_bank(conn, bank_id)
    return RedirectResponse(url="/banks", status_code=303)
