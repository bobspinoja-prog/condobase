from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "CondoBase"
APP_VERSION = "2.0.0-phase1"
APP_SUBTITLE = "Sistema corporativo de fiscalizacao condominial"

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")

DEFAULT_ADMIN_EMAIL = os.getenv("CONDOBASE_DEFAULT_ADMIN_EMAIL", "admin@condobase.demo")
DEFAULT_ADMIN_PASSWORD = os.getenv("CONDOBASE_DEFAULT_ADMIN_PASSWORD", "abc@123")

if getattr(sys, "frozen", False):
    BASE_DIR = Path(os.getenv("LOCALAPPDATA", Path.home())) / APP_NAME
else:
    BASE_DIR = PROJECT_DIR

DATA_DIR = BASE_DIR / "data"
BACKUPS_DIR = BASE_DIR / "backups"
EXPORTS_DIR = BASE_DIR / "exports"
LOGS_DIR = BASE_DIR / "logs"

LOG_PATH = LOGS_DIR / "condobase_desktop.log"
DESKTOP_CONFIG_PATH = DATA_DIR / "desktop_config.json"
SESSION_PATH = DATA_DIR / "desktop_session.json"
DEFAULT_API_BASE_URL = "http://localhost:8000"
API_BASE_URL = os.getenv("CONDOBASE_API_URL", DEFAULT_API_BASE_URL).rstrip("/")

DEFAULT_STATUS = "ativo"
STATUS_OPTIONS = (
    "ativo",
    "inativo",
    "alugado",
    "vazio",
    "reservado",
    "em obra",
    "em revis\u00e3o",
)

TABLE_COLUMNS = (
    "condominium",
    "block_letter",
    "lot_number",
    "street_name",
    "house_number",
    "resident_name",
    "owner_name",
    "landlord_name",
    "status",
)


def ensure_directories() -> None:
    for directory in (DATA_DIR, BACKUPS_DIR, EXPORTS_DIR, LOGS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def resource_path(*parts: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).joinpath(*parts)
    return PROJECT_DIR.joinpath(*parts)
