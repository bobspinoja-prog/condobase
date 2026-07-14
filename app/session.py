from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from app.config import API_BASE_URL, DESKTOP_CONFIG_PATH, SESSION_PATH
from app.permissions import (
    can_backup,
    can_export,
    can_import,
    can_manage_units,
    can_manage_users,
    can_view_audit,
)

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class LoggedUser:
    id: int
    name: str
    email: str
    role: str
    is_active: bool = True
    organization_id: int | None = None
    permissions: list[str] = field(default_factory=list)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "LoggedUser":
        return cls(
            id=int(data.get("id", 0)),
            name=str(data.get("name", "")),
            email=str(data.get("email", "")),
            role=str(data.get("role", "consulta")),
            is_active=bool(data.get("is_active", True)),
            organization_id=data.get("organization_id"),
            permissions=list(data.get("permissions") or []),
        )


class SessionManager:
    def __init__(
        self,
        session_path: Path = SESSION_PATH,
        config_path: Path = DESKTOP_CONFIG_PATH,
    ) -> None:
        self.session_path = session_path
        self.config_path = config_path
        self.access_token: str | None = None
        self.refresh_token: str | None = None
        self.user: LoggedUser | None = None
        self.remember_session = False
        self.api_base_url = self._load_api_base_url()

    def auth_headers(self) -> dict[str, str]:
        if not self.access_token:
            return {}
        return {"Authorization": f"Bearer {self.access_token}"}

    def set_tokens(self, access_token: str, refresh_token: str | None, remember: bool) -> None:
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.remember_session = remember
        self._persist_session() if remember else self.clear_persisted_session()

    def set_user(self, data: dict[str, Any]) -> None:
        self.user = LoggedUser.from_api(data)
        if self.remember_session:
            self._persist_session()

    def clear(self) -> None:
        self.access_token = None
        self.refresh_token = None
        self.user = None
        self.remember_session = False
        self.clear_persisted_session()

    def can_write(self) -> bool:
        return self.user is not None and can_manage_units(self.user.role)

    def can_manage_users(self) -> bool:
        return self.user is not None and can_manage_users(self.user.role)

    def can_import(self) -> bool:
        return self.user is not None and can_import(self.user.role)

    def can_export(self) -> bool:
        return self.user is not None and can_export(self.user.role)

    def can_backup(self) -> bool:
        return self.user is not None and can_backup(self.user.role)

    def can_view_audit(self) -> bool:
        return self.user is not None and can_view_audit(self.user.role)

    def can(self, permission_code: str) -> bool:
        """Granular permission check for the newer backend permissions[] model.

        Additive to the coarse can_write()/can_manage_users()/etc. checks above,
        which stay as-is for the screens that already use them - this is only for
        new screens (Fiscalizacao) that need finer-grained gating than a role check.
        """
        if self.user is None:
            return False
        if self.user.role == "admin":
            return True
        return permission_code in self.user.permissions

    def load_saved_session(self) -> bool:
        try:
            data = json.loads(self.session_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return False

        self.access_token = data.get("access_token")
        self.refresh_token = data.get("refresh_token")
        self.remember_session = bool(self.access_token)
        user_data = data.get("user")
        if isinstance(user_data, dict):
            self.user = LoggedUser.from_api(user_data)
        return bool(self.access_token)

    def clear_persisted_session(self) -> None:
        try:
            self.session_path.unlink(missing_ok=True)
        except OSError:
            logger.exception("Nao foi possivel limpar a sessao persistida")

    def set_api_base_url(self, url: str) -> None:
        normalized = (url or "").strip().rstrip("/")
        if not normalized:
            normalized = API_BASE_URL
        self.api_base_url = normalized
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(json.dumps({"api_base_url": normalized}, indent=2), encoding="utf-8")
        logger.info("URL da API atualizada para %s", normalized)

    def _load_api_base_url(self) -> str:
        env_url = os.getenv("CONDOBASE_API_URL")
        if env_url:
            return env_url.rstrip("/")
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return API_BASE_URL
        return str(data.get("api_base_url") or API_BASE_URL).rstrip("/")

    def _persist_session(self) -> None:
        self.session_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "user": asdict(self.user) if self.user else None,
        }
        self.session_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
