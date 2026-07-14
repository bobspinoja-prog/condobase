from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from openpyxl import Workbook


API_URL = os.environ.get("CONDOBASE_API_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "homologation" / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)


def now_stamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def record(results: list[dict[str, Any]], name: str, ok: bool, details: Any = None) -> None:
    results.append({"name": name, "ok": ok, "details": details})


def request(
    client: httpx.Client,
    method: str,
    path: str,
    *,
    token: str | None = None,
    expected: tuple[int, ...] = (200,),
    **kwargs: Any,
) -> httpx.Response:
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = client.request(method, f"{API_URL}{path}", headers=headers, **kwargs)
    if response.status_code not in expected:
        raise AssertionError(f"{method} {path} returned {response.status_code}: {response.text[:500]}")
    return response


def login(client: httpx.Client, email: str, password: str) -> dict[str, str]:
    response = request(client, "POST", "/auth/login", expected=(200,), json={"email": email, "password": password})
    return response.json()


def make_excel(path: Path, condominium_name: str) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Unidades"
    sheet.append(
        [
            "Condominio",
            "Quadra",
            "Lote",
            "Rua",
            "Numero",
            "Morador",
            "Proprietario",
            "Locador",
            "Telefone",
            "Email",
            "Observacoes",
            "Status",
        ]
    )
    sheet.append(
        [
            condominium_name,
            "IMP",
            "101",
            "Rua Importada",
            "101",
            "Morador Importado",
            "Proprietario Importado",
            "Locador Importado",
            "11999990000",
            "importado@condobase.local",
            "Linha criada pela homologacao via importacao Excel.",
            "em obra",
        ]
    )
    workbook.save(path)


def run() -> dict[str, Any]:
    stamp = now_stamp()
    results: list[dict[str, Any]] = []
    payload: dict[str, Any] = {"started_at": datetime.now().isoformat(), "api_url": API_URL, "steps": results}

    admin_email = "admin@condobase.local"
    admin_password = "admin123"
    engineer_email = f"engenharia.{stamp}@condobase.local"
    viewer_email = f"consulta.{stamp}@condobase.local"
    user_password = "Senha123!"
    condominium_name = f"Condominio Homologacao {stamp}"

    with httpx.Client(timeout=30) as client:
        setup_status = request(client, "GET", "/setup/status").json()
        record(results, "setup status antes do admin", setup_status.get("can_create_first_admin") is True, setup_status)

        if setup_status.get("can_create_first_admin"):
            admin = request(
                client,
                "POST",
                "/setup/create-admin",
                expected=(201,),
                json={
                    "name": "Administrador Homologacao",
                    "email": admin_email,
                    "password": admin_password,
                    "organization_name": "Organizacao Homologacao",
                },
            ).json()
            record(results, "criar primeiro admin", admin["email"] == admin_email, {"id": admin["id"], "role": admin["role"]})
        else:
            record(results, "criar primeiro admin", True, "admin ja existia; fluxo de criacao pulado")

        admin_tokens = login(client, admin_email, admin_password)
        admin_token = admin_tokens["access_token"]
        me = request(client, "GET", "/auth/me", token=admin_token).json()
        record(results, "login admin e /auth/me", me["role"] == "admin", {"id": me["id"], "email": me["email"]})

        condo = request(
            client,
            "POST",
            "/condominiums",
            token=admin_token,
            expected=(201,),
            json={"name": condominium_name, "description": "Criado durante homologacao funcional."},
        ).json()
        record(results, "criar condominio", condo["name"] == condominium_name, {"id": condo["id"]})

        unit = request(
            client,
            "POST",
            "/units",
            token=admin_token,
            expected=(201,),
            json={
                "condominium_id": condo["id"],
                "block_letter": "A",
                "lot_number": "101",
                "street_name": "Rua Liquid Glass",
                "house_number": "10",
                "resident_name": "Joao Homologacao",
                "owner_name": "Maria Proprietaria",
                "landlord_name": "Carlos Locador",
                "phone": "11988887777",
                "email": "morador@condobase.local",
                "notes": "Unidade criada pela homologacao.",
                "status": "ativo",
            },
        ).json()
        record(results, "criar unidade", unit["block_letter"] == "A" and unit["lot_number"] == "101", {"id": unit["id"]})

        search = request(client, "GET", "/units/search", token=admin_token, params={"q": "Joao Homologacao"}).json()
        record(results, "pesquisar unidade", any(item["id"] == unit["id"] for item in search), {"matches": len(search)})

        edited = request(
            client,
            "PUT",
            f"/units/{unit['id']}",
            token=admin_token,
            json={"resident_name": "Joao Homologacao Editado", "status": "em_revisao"},
        ).json()
        record(
            results,
            "editar unidade",
            edited["resident_name"] == "Joao Homologacao Editado" and edited["status"] == "em_revisao",
            {"id": edited["id"], "status": edited["status"]},
        )

        viewed = request(client, "GET", f"/units/{unit['id']}", token=admin_token).json()
        record(results, "visualizar unidade", viewed["id"] == unit["id"], {"resident_name": viewed["resident_name"]})

        engineer = request(
            client,
            "POST",
            "/users",
            token=admin_token,
            expected=(201,),
            json={"name": "Engenharia Homologacao", "email": engineer_email, "password": user_password, "role": "engenharia"},
        ).json()
        viewer = request(
            client,
            "POST",
            "/users",
            token=admin_token,
            expected=(201,),
            json={"name": "Consulta Homologacao", "email": viewer_email, "password": user_password, "role": "consulta"},
        ).json()
        record(results, "criar usuario engenharia", engineer["role"] == "engenharia", {"id": engineer["id"], "email": engineer_email})
        record(results, "criar usuario consulta", viewer["role"] == "consulta", {"id": viewer["id"], "email": viewer_email})

        engineer_token = login(client, engineer_email, user_password)["access_token"]
        viewer_token = login(client, viewer_email, user_password)["access_token"]

        engineer_unit = request(
            client,
            "POST",
            "/units",
            token=engineer_token,
            expected=(201,),
            json={
                "condominium_id": condo["id"],
                "block_letter": "ENG",
                "lot_number": "202",
                "resident_name": "Criado pela Engenharia",
                "status": "ativo",
            },
        ).json()
        record(results, "permissao engenharia cria unidade", engineer_unit["id"] > 0, {"id": engineer_unit["id"]})

        forbidden_user = request(client, "GET", "/users", token=engineer_token, expected=(403,))
        forbidden_unit_create = request(
            client,
            "POST",
            "/units",
            token=viewer_token,
            expected=(403,),
            json={"condominium_id": condo["id"], "block_letter": "NEG", "lot_number": "1"},
        )
        viewer_search = request(client, "GET", "/units/search", token=viewer_token, params={"q": "Homologacao"}).json()
        forbidden_export = request(client, "GET", "/exports/units.csv", token=viewer_token, expected=(403,))
        record(
            results,
            "validar permissoes RBAC",
            forbidden_user.status_code == 403
            and forbidden_unit_create.status_code == 403
            and forbidden_export.status_code == 403
            and len(viewer_search) >= 1,
            {
                "engenharia_users_status": forbidden_user.status_code,
                "consulta_create_status": forbidden_unit_create.status_code,
                "consulta_export_status": forbidden_export.status_code,
                "consulta_search_matches": len(viewer_search),
            },
        )

        excel_path = ARTIFACTS / f"import-unidades-{stamp}.xlsx"
        make_excel(excel_path, condominium_name)
        excel_bytes = excel_path.read_bytes()
        preview = request(
            client,
            "POST",
            "/imports/units/excel/preview",
            token=admin_token,
            headers={"Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
            content=excel_bytes,
        ).json()
        report = request(
            client,
            "POST",
            "/imports/units/excel",
            token=admin_token,
            headers={"Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
            content=excel_bytes,
        ).json()
        record(
            results,
            "importar Excel",
            preview["valid_rows"] == 1 and report["created"] == 1,
            {"preview": preview, "report": report, "file": str(excel_path)},
        )

        csv_response = request(client, "GET", "/exports/units.csv", token=admin_token)
        xlsx_response = request(client, "GET", "/exports/units.xlsx", token=admin_token)
        csv_path = ARTIFACTS / f"export-unidades-{stamp}.csv"
        xlsx_path = ARTIFACTS / f"export-unidades-{stamp}.xlsx"
        csv_path.write_bytes(csv_response.content)
        xlsx_path.write_bytes(xlsx_response.content)
        record(
            results,
            "exportar CSV/XLSX",
            csv_path.stat().st_size > 0 and xlsx_path.stat().st_size > 0,
            {"csv_bytes": csv_path.stat().st_size, "xlsx_bytes": xlsx_path.stat().st_size},
        )

        backup = request(client, "POST", "/backups", token=admin_token, expected=(201,)).json()
        verify = request(client, "GET", f"/backups/{backup['filename']}/verify", token=admin_token).json()
        record(results, "criar e verificar backup", verify["valid"] is True, {"filename": backup["filename"], "checksum": verify["checksum_sha256"]})

        audit_logs = request(client, "GET", "/audit/logs", token=admin_token, params={"limit": 200}).json()
        required_actions = {"bootstrap_admin", "login", "create", "update", "import_units", "export_units", "create_backup"}
        actions = {item["action"] for item in audit_logs}
        record(results, "verificar auditoria", required_actions.issubset(actions), {"actions_found": sorted(actions)})

        payload["ids"] = {
            "condominium_id": condo["id"],
            "unit_id": unit["id"],
            "engineer_unit_id": engineer_unit["id"],
            "engineer_user_id": engineer["id"],
            "viewer_user_id": viewer["id"],
        }
        payload["credentials"] = {
            "admin_email": admin_email,
            "admin_password": admin_password,
            "engineer_email": engineer_email,
            "viewer_email": viewer_email,
            "user_password": user_password,
        }
        payload["tokens"] = {
            "admin": admin_token,
            "engineer": engineer_token,
            "viewer": viewer_token,
        }

    payload["finished_at"] = datetime.now().isoformat()
    payload["ok"] = all(step["ok"] for step in results)
    output = ARTIFACTS / "functional-results.json"
    safe_payload = dict(payload)
    safe_payload["tokens"] = {"admin": "<redacted>", "engineer": "<redacted>", "viewer": "<redacted>"}
    output.write_text(json.dumps(safe_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run()
    print(json.dumps({k: v for k, v in result.items() if k != "tokens"}, indent=2, ensure_ascii=False))
