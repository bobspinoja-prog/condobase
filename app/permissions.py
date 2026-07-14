from __future__ import annotations

ROLE_ADMIN = "admin"
ROLE_ENGINEERING = "engenharia"
ROLE_VIEWER = "consulta"

ROLE_LABELS = {
    ROLE_ADMIN: "Administrador",
    ROLE_ENGINEERING: "Setor obras",
    ROLE_VIEWER: "Funcionario",
    "editor": "Setor obras",
}


def normalize_role(role: str | None) -> str:
    value = (role or ROLE_VIEWER).strip().casefold()
    if value in {"administrador"}:
        return ROLE_ADMIN
    if value in {"engenheiro", "editor", "obra", "obras", "setor obras", "setor de obras"}:
        return ROLE_ENGINEERING
    if value in {"visualizador", "viewer", "funcionario", "funcionário", "colaborador"}:
        return ROLE_VIEWER
    return value


def role_label(role: str | None) -> str:
    normalized = normalize_role(role)
    return ROLE_LABELS.get(normalized, normalized.title())


def can_manage_users(role: str | None) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_manage_units(role: str | None) -> bool:
    return normalize_role(role) in {ROLE_ADMIN, ROLE_ENGINEERING}


def can_import(role: str | None) -> bool:
    return can_manage_units(role)


def can_export(role: str | None) -> bool:
    return normalize_role(role) in {ROLE_ADMIN, ROLE_ENGINEERING}


def can_backup(role: str | None) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_view_audit(role: str | None) -> bool:
    return normalize_role(role) == ROLE_ADMIN
