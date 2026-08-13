from __future__ import annotations

from pathlib import Path

from localkeep import config


def test_preferences_asset_ships_with_package():
    assert config.PREFERENCES_PATH.is_file()
    text = config.PREFERENCES_PATH.read_text(encoding="utf-8")
    assert "Timeline memory (LocalKeep)" in text


def test_source_checkout_uses_repo_data_dir():
    assert config._running_from_source_checkout() is True
    assert config.DATA_DIR == config.PACKAGE_DIR.parents[1] / "data"


def test_installed_layout_defaults_to_home(monkeypatch):
    monkeypatch.delenv("LOCALKEEP_DATA_DIR", raising=False)
    monkeypatch.setattr(config, "_running_from_source_checkout", lambda: False)
    assert config._default_data_dir() == Path.home() / ".localkeep"
