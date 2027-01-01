"""Where GruvBoard keeps its files.

A source checkout uses the files in the repo. An installed copy uses the XDG directories.
Environment variables override both.
"""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _is_source_checkout() -> bool:
    return (PROJECT_ROOT / "pyproject.toml").is_file()


def _xdg_dir(variable: str, default: str) -> Path:
    # The XDG spec says relative values must be ignored.
    value = os.environ.get(variable, "")
    base = Path(value) if os.path.isabs(value) else Path.home() / default
    return base / "gruvboard"


def config_path() -> Path:
    if override := os.environ.get("GRUVBOARD_CONFIG"):
        return Path(override)
    if _is_source_checkout():
        return PROJECT_ROOT / "config.toml"
    return _xdg_dir("XDG_CONFIG_HOME", ".config") / "config.toml"


def db_path() -> Path:
    if override := os.environ.get("GRUVBOARD_DB"):
        return Path(override)
    if _is_source_checkout():
        return PROJECT_ROOT / "data" / "gruvboard.db"
    return _xdg_dir("XDG_DATA_HOME", ".local/share") / "gruvboard.db"
