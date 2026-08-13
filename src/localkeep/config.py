from __future__ import annotations

import os
import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent


def _running_from_source_checkout() -> bool:
    """True when localkeep is imported from a repo checkout (has pyproject.toml)."""
    # PACKAGE_DIR = <repo>/src/localkeep  → parents[1] = <repo>
    return (PACKAGE_DIR.parents[1] / "pyproject.toml").is_file()


def _default_data_dir() -> Path:
    if env := os.environ.get("LOCALKEEP_DATA_DIR"):
        return Path(env).expanduser()
    if _running_from_source_checkout():
        return PACKAGE_DIR.parents[1] / "data"
    # pip/uv tool install — keep DB out of the package tree
    return Path.home() / ".localkeep"


PACKAGE_ASSETS = PACKAGE_DIR / "assets"
PREFERENCES_PATH = PACKAGE_ASSETS / "claude-personal-preferences.txt"
DATA_DIR = _default_data_dir()
DB_PATH = Path(os.environ.get("LOCALKEEP_DB_PATH", DATA_DIR / "localkeep.db")).expanduser()
HUB_HOST = os.environ.get("LOCALKEEP_HUB_HOST", "127.0.0.1")
HUB_PORT = int(os.environ.get("LOCALKEEP_HUB_PORT", "8000"))

# Deprecated alias — preferred: PACKAGE_DIR / DATA_DIR
REPO_ROOT = PACKAGE_DIR.parents[1] if _running_from_source_checkout() else PACKAGE_DIR


def scripts_dir() -> Path:
    """Directory that should contain localkeep-hub / localkeep-mcp entry points."""
    return Path(sys.executable).resolve().parent
