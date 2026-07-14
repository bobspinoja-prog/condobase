from __future__ import annotations

import atexit
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlparse

import httpx

from app.config import BACKUPS_DIR, DATA_DIR, DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, LOGS_DIR, PROJECT_DIR

if TYPE_CHECKING:
    from app.session import SessionManager

logger = logging.getLogger(__name__)


class LocalApiManager:
    def __init__(self, session: SessionManager, timeout: float = 1.5) -> None:
        self.session = session
        self.timeout = timeout
        self.process: subprocess.Popen | None = None

    def can_manage(self) -> bool:
        parsed = urlparse(self.session.api_base_url)
        host = (parsed.hostname or "").casefold()
        return host in {"localhost", "127.0.0.1"} and self._port(parsed) == 8000

    def health(self) -> bool:
        try:
            response = httpx.get(f"{self.session.api_base_url}/health", timeout=self.timeout)
        except httpx.RequestError:
            return False
        return response.status_code == 200

    def ensure_running(self) -> tuple[bool, str]:
        if not self.can_manage():
            return False, f"Servidor externo configurado: {self.session.api_base_url}"

        if self.health():
            return True, f"Host local ativo: {self.session.api_base_url}"

        command, cwd = self._command()
        if command is None:
            return (
                False,
                "Host local nao encontrado no instalador. Reinstale o CondoBase ou execute start_backend_local.ps1.",
            )

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        log_path = LOGS_DIR / "condobase_local_api.log"

        env = os.environ.copy()
        env.update(
            {
                "DATABASE_URL": "sqlite:///" + str(DATA_DIR / "condobase_backend_local.db").replace("\\", "/"),
                "SECRET_KEY": "condobase-local-dev-secret-key-with-more-than-32-characters",
                "ENVIRONMENT": "development",
                "AUTO_CREATE_TABLES": "true",
                "ENABLE_DEV_DEFAULT_ADMIN": "true",
                "DEFAULT_ADMIN_EMAIL": DEFAULT_ADMIN_EMAIL,
                "DEFAULT_ADMIN_PASSWORD": DEFAULT_ADMIN_PASSWORD,
                "RATE_LIMIT_ENABLED": "false",
                "BACKUP_DIR": str(BACKUPS_DIR),
                "CONDOBASE_API_HOST": "127.0.0.1",
                "CONDOBASE_API_PORT": "8000",
            }
        )

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        log_file = log_path.open("a", encoding="utf-8")
        try:
            self.process = subprocess.Popen(
                command,
                cwd=str(cwd),
                env=env,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                creationflags=creationflags,
            )
            log_file.close()
            atexit.register(self._terminate_spawned_process)
        except OSError:
            logger.exception("Nao foi possivel iniciar a API local")
            log_file.close()
            return False, f"Falha ao iniciar host local. Veja {log_path}."

        for _ in range(30):
            time.sleep(0.35)
            if self.health():
                return True, f"Host local iniciado: {self.session.api_base_url}"

        return False, f"Host local iniciou, mas nao respondeu. Veja {log_path}."

    def _terminate_spawned_process(self) -> None:
        """Stop the local host this instance spawned so it doesn't outlive the app.

        A stale process left listening on port 8000 would make future launches
        skip re-spawning (health() already succeeds), which means the admin
        bootstrap that resets the default password never runs again and login
        can fail indefinitely against a forgotten process's database state.
        """
        process = self.process
        if process is None or process.poll() is not None:
            return
        try:
            process.terminate()
            process.wait(timeout=5)
        except Exception:
            try:
                process.kill()
            except Exception:
                logger.exception("Nao foi possivel encerrar o host local")

    def _command(self) -> tuple[list[str] | None, Path]:
        if getattr(sys, "frozen", False):
            api_exe = Path(sys.executable).resolve().parent / "api" / "CondoBaseApi.exe"
            if api_exe.exists():
                return [str(api_exe)], api_exe.parent
            return None, Path(sys.executable).resolve().parent

        script = PROJECT_DIR / "backend" / "condobase_api.py"
        if script.exists():
            return [sys.executable, str(script)], PROJECT_DIR / "backend"
        return None, PROJECT_DIR

    @staticmethod
    def _port(parsed) -> int | None:
        try:
            return parsed.port
        except ValueError:
            return None
