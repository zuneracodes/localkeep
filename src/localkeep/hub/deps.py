from __future__ import annotations

import sqlite3
from collections.abc import Generator
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from localkeep.config import DB_PATH
from localkeep.db.connection import get_connection, init_db

_TEMPLATES_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


def ensure_db() -> None:
    if not DB_PATH.exists():
        init_db()


def get_db() -> Generator[sqlite3.Connection, None, None]:
    ensure_db()
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def render(
    request: Request,
    name: str,
    *,
    status_code: int = 200,
    **kwargs: object,
):
    return templates.TemplateResponse(
        request,
        name,
        kwargs,
        status_code=status_code,
    )
