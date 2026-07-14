from __future__ import annotations

import logging

from app.api_client import ApiClient
from app.session import SessionManager
from app.utils.errors import DesktopApiError

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, api: ApiClient, session: SessionManager) -> None:
        self.api = api
        self.session = session

    def login(self, email: str, password: str, remember: bool = False) -> dict:
        logger.info("Tentando login no CondoBase API: %s", email)
        tokens = self.api.post("/auth/login", {"email": email, "password": password})
        self.session.set_tokens(tokens["access_token"], tokens.get("refresh_token"), remember)
        user = self.me()
        logger.info("Login realizado: %s (%s)", user.get("email"), user.get("role"))
        return user

    def me(self) -> dict:
        user = self.api.get("/auth/me")
        self.session.set_user(user)
        return user

    def refresh(self) -> bool:
        if not self.session.refresh_token:
            return False
        tokens = self.api.post("/auth/refresh", {"refresh_token": self.session.refresh_token})
        self.session.set_tokens(tokens["access_token"], tokens.get("refresh_token"), self.session.remember_session)
        self.me()
        return True

    def logout(self) -> None:
        logger.info("Logout do CondoBase desktop")
        refresh_token = self.session.refresh_token
        if self.session.access_token:
            try:
                self.api.post("/auth/logout", {"refresh_token": refresh_token})
            except DesktopApiError:
                logger.warning("Nao foi possivel revogar a sessao no servidor; limpando sessao local.")
        self.session.clear()
