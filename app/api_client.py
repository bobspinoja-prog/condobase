from __future__ import annotations

import logging
from typing import Any

import httpx

from app.session import SessionManager
from app.utils.errors import (
    ApiConnectionError,
    ApiForbiddenError,
    ApiTimeoutError,
    ApiUnauthorizedError,
    DesktopApiError,
)
from app.utils.formatters import friendly_api_message

logger = logging.getLogger(__name__)


class ApiClient:
    def __init__(self, session: SessionManager, timeout: float = 12.0) -> None:
        self.session = session
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, data: dict[str, Any] | None = None) -> Any:
        return self._request("POST", path, json=data)

    def put(self, path: str, data: dict[str, Any] | None = None) -> Any:
        return self._request("PUT", path, json=data)

    def patch(self, path: str, data: dict[str, Any] | None = None) -> Any:
        return self._request("PATCH", path, json=data)

    def delete(self, path: str) -> Any:
        return self._request("DELETE", path)

    def upload_bytes(
        self,
        path: str,
        content: bytes,
        params: dict[str, Any] | None = None,
        content_type: str = "application/octet-stream",
    ) -> Any:
        return self._request(
            "POST",
            path,
            params=params,
            content=content,
            headers={"Content-Type": content_type},
        )

    def download(self, path: str, params: dict[str, Any] | None = None) -> bytes:
        return self._request("GET", path, params=params, expect_json=False)

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
        expect_json: bool = True,
        retry_auth: bool = True,
    ) -> Any:
        url = self._url(path)
        request_headers = self.session.auth_headers()
        if headers:
            request_headers.update(headers)
        clean_params = self._clean(params)

        try:
            response = self._client.request(
                method,
                url,
                params=clean_params,
                json=json,
                content=content,
                headers=request_headers,
            )
        except httpx.TimeoutException as exc:
            logger.exception("Timeout na API CondoBase: %s %s", method, url)
            raise ApiTimeoutError("O servidor demorou para responder. Tente novamente.") from exc
        except httpx.RequestError as exc:
            logger.exception("Falha de conexao com a API CondoBase: %s %s", method, url)
            raise ApiConnectionError(
                f"Nao foi possivel conectar ao servidor CondoBase em {self.session.api_base_url}. "
                "Use Iniciar host local ou confira o endereco em Configurar servidor."
            ) from exc

        if response.status_code == 204:
            return None

        if response.status_code == 401 and retry_auth and self._can_try_refresh(path):
            logger.info("Sessao expirada; tentando refresh token")
            if self._refresh_tokens():
                return self._request(
                    method,
                    path,
                    params=params,
                    json=json,
                    content=content,
                    headers=headers,
                    expect_json=expect_json,
                    retry_auth=False,
                )

        if not expect_json and 200 <= response.status_code < 300:
            return response.content

        payload = self._json_or_error(response)
        if 200 <= response.status_code < 300:
            return payload

        message = self._message_from_payload(payload)
        code = payload.get("code") if isinstance(payload, dict) else None
        friendly = friendly_api_message(message, code, response.status_code)
        logger.warning("Erro da API CondoBase %s %s: %s", response.status_code, url, payload)

        if response.status_code == 401:
            self.session.clear()
            raise ApiUnauthorizedError(friendly, response.status_code, code)
        if response.status_code == 403:
            raise ApiForbiddenError(friendly, response.status_code, code)
        raise DesktopApiError(friendly, response.status_code, code)

    def _refresh_tokens(self) -> bool:
        if not self.session.refresh_token:
            return False
        try:
            response = self._client.post(
                self._url("/auth/refresh"),
                json={"refresh_token": self.session.refresh_token},
                timeout=self.timeout,
            )
        except httpx.RequestError:
            logger.exception("Falha ao renovar sessao no CondoBase")
            return False
        if not 200 <= response.status_code < 300:
            logger.warning("Refresh token recusado pela API: %s", response.status_code)
            self.session.clear()
            return False
        try:
            payload = response.json()
        except ValueError:
            self.session.clear()
            return False
        self.session.set_tokens(
            payload["access_token"],
            payload.get("refresh_token"),
            self.session.remember_session,
        )
        return True

    @staticmethod
    def _can_try_refresh(path: str) -> bool:
        return path not in {"/auth/login", "/auth/refresh", "/setup/create-admin", "/auth/bootstrap/admin"}

    def _url(self, path: str) -> str:
        normalized_path = path if path.startswith("/") else f"/{path}"
        return f"{self.session.api_base_url}{normalized_path}"

    @staticmethod
    def _clean(values: dict[str, Any] | None) -> dict[str, Any] | None:
        if values is None:
            return None
        return {key: value for key, value in values.items() if value not in (None, "")}

    @staticmethod
    def _json_or_error(response: httpx.Response) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            if 200 <= response.status_code < 300:
                return None
            raise DesktopApiError("Resposta inválida da API CondoBase.", response.status_code) from exc

    @staticmethod
    def _message_from_payload(payload: Any) -> str:
        if isinstance(payload, dict):
            detail = payload.get("detail")
            if isinstance(detail, list):
                return "Erro de validação nos dados enviados."
            if detail:
                return str(detail)
        return "Erro inesperado ao comunicar com o servidor CondoBase."
