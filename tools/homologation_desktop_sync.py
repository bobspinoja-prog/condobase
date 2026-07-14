from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.api_client import ApiClient
from app.services.auth_service import AuthService
from app.services.condominium_service import CondominiumService
from app.services.unit_service import UnitService
from app.session import SessionManager


ARTIFACTS_DIR = ROOT / "homologation" / "artifacts"
WEB_VISUAL_RESULTS = ARTIFACTS_DIR / "web-visual-results.json"
SYNC_RESULTS = ARTIFACTS_DIR / "desktop-sync-results.json"


def step(results: dict[str, Any], name: str, ok: bool, **extra: Any) -> None:
    payload = {"name": name, "ok": ok}
    payload.update(extra)
    results["steps"].append(payload)


def api_login(api_url: str) -> dict[str, str]:
    response = httpx.post(
        f"{api_url}/auth/login",
        json={"email": "admin@condobase.local", "password": "admin123"},
        timeout=12,
    )
    response.raise_for_status()
    return response.json()


def api_get_unit(api_url: str, unit_id: int, token: str) -> dict[str, Any]:
    response = httpx.get(
        f"{api_url}/units/{unit_id}",
        headers={"Authorization": f"Bearer {token}"},
        timeout=12,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    api_url = os.getenv("CONDOBASE_API_URL", "http://127.0.0.1:8000").rstrip("/")
    visual_payload = json.loads(WEB_VISUAL_RESULTS.read_text(encoding="utf-8"))
    marker = visual_payload["createdMarker"]

    results: dict[str, Any] = {
        "startedAt": datetime.now(UTC).isoformat(),
        "apiUrl": api_url,
        "webMarker": marker,
        "steps": [],
    }

    session = SessionManager(
        session_path=ARTIFACTS_DIR / "desktop-session.json",
        config_path=ARTIFACTS_DIR / "desktop-config.json",
    )
    session.set_api_base_url(api_url)
    api = ApiClient(session)

    try:
        user = AuthService(api, session).login("admin@condobase.local", "admin123", remember=False)
        step(results, "login desktop admin", True, user={"id": user["id"], "email": user["email"], "role": user["role"]})

        condominium_service = CondominiumService(api)
        unit_service = UnitService(api, condominium_service)

        matches = unit_service.search_units(marker)
        if not matches:
            raise RuntimeError(f"Unidade criada no Web nao encontrada no Desktop: {marker}")
        target = matches[0]
        step(results, "verificar unidade Web no Desktop", True, unit=target.as_dict())

        edited_name = f"Editado pelo Desktop {datetime.now(UTC).strftime('%H%M%S')}"
        updated = unit_service.update_unit(
            int(target.id),
            {
                "resident_name": edited_name,
                "status": "alugado",
                "notes": f"Sincronizacao desktop-web validada para {marker}.",
            },
        )
        step(results, "editar unidade pelo Desktop", True, unit=updated.as_dict())

        tokens = api_login(api_url)
        api_unit = api_get_unit(api_url, int(target.id), tokens["access_token"])
        synced = api_unit.get("resident_name") == edited_name and api_unit.get("status") == "alugado"
        step(
            results,
            "verificar edicao Desktop no Web/API",
            synced,
            unit={"id": api_unit.get("id"), "resident_name": api_unit.get("resident_name"), "status": api_unit.get("status")},
        )

        if not synced:
            raise RuntimeError("Edicao feita pelo Desktop nao apareceu na API.")

        results["ok"] = True
    except Exception as exc:
        results["ok"] = False
        results["error"] = str(exc)
        raise
    finally:
        api.close()
        results["finishedAt"] = datetime.now(UTC).isoformat()
        SYNC_RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
