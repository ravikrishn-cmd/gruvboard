from pathlib import Path

import pytest

from backend import paths


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("GRUVBOARD_CONFIG", "GRUVBOARD_DB", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def installed(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "PROJECT_ROOT", tmp_path / "site-packages")
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


def test_source_checkout_uses_repo_files():
    repo = Path(__file__).parent.parent
    assert paths.config_path() == repo / "config.toml"
    assert paths.db_path() == repo / "data" / "gruvboard.db"


def test_installed_copy_uses_home(installed):
    assert paths.config_path() == installed / ".config/gruvboard/config.toml"
    assert paths.db_path() == installed / ".local/share/gruvboard/gruvboard.db"


def test_xdg_dirs_are_honoured_but_relative_values_ignored(installed, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", "/xdg")
    monkeypatch.setenv("XDG_DATA_HOME", "relative")
    assert paths.config_path() == Path("/xdg/gruvboard/config.toml")
    assert paths.db_path() == installed / ".local/share/gruvboard/gruvboard.db"


def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("GRUVBOARD_CONFIG", "/a.toml")
    monkeypatch.setenv("GRUVBOARD_DB", "/b.db")
    assert (paths.config_path(), paths.db_path()) == (Path("/a.toml"), Path("/b.db"))
