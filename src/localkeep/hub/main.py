from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from localkeep.hub.deps import ensure_db
from localkeep.hub.routes import api_router

_STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="LocalKeep")
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.on_event("startup")
def on_startup() -> None:
    ensure_db()


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/banks", status_code=303)


def run() -> None:
    import os

    import uvicorn

    from localkeep.config import HUB_HOST, HUB_PORT

    reload = os.environ.get("LOCALKEEP_HUB_RELOAD", "").lower() in {"1", "true", "yes"}
    uvicorn.run("localkeep.hub.main:app", host=HUB_HOST, port=HUB_PORT, reload=reload)
