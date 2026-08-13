from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from localkeep.db.connection import get_connection, init_db
from localkeep.hub.main import app


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test.db"
    # DB_PATH is imported by value in several modules — patch each binding.
    monkeypatch.setattr("localkeep.config.DB_PATH", path)
    monkeypatch.setattr("localkeep.db.connection.DB_PATH", path)
    monkeypatch.setattr("localkeep.hub.deps.DB_PATH", path)
    monkeypatch.setattr("localkeep.retrieval.search.DB_PATH", path)
    init_db(path)
    return path


@pytest.fixture
def conn(db_path: Path) -> sqlite3.Connection:
    connection = get_connection(db_path)
    yield connection
    connection.close()


@pytest.fixture
def hub_client(db_path: Path) -> TestClient:
    """Empty database + Hub UI — same starting point as a new user."""
    with TestClient(app) as client:
        yield client
