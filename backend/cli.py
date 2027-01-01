"""Entry point of the installed `gruvboard-server` command."""

from __future__ import annotations

import sys

import uvicorn

from backend.config import load_config
from backend.paths import config_path


def main() -> None:
    path = config_path()
    try:
        config = load_config(path)
    except (FileNotFoundError, ValueError) as exc:
        sys.exit(f"GruvBoard cannot load {path}: {exc}")
    uvicorn.run(
        "backend.main:app",
        host=config.dashboard.host,
        port=config.dashboard.port,
        timeout_graceful_shutdown=5,
    )


if __name__ == "__main__":
    main()
