from __future__ import annotations

import sys
from pathlib import Path

from app.config import BASE_DIR, PROJECT_DIR


def app_path(*parts: str) -> Path:
    return BASE_DIR.joinpath(*parts)


def bundled_path(*parts: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).joinpath(*parts)
    return PROJECT_DIR.joinpath(*parts)


def user_file_path(*parts: str) -> Path:
    path = BASE_DIR.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
