from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol

from app.utils.errors import AppError


@dataclass(frozen=True, slots=True)
class PermissionDefinition:
    code: str
    label: str
    description: str
    group: str


class PermissionOverrideLike(Protocol):
    permission: str
    allowed: bool


PERMISSION_DEFINITIONS: tuple[PermissionDefinition, ...] = (
    PermissionDefinition("units.view", "Visualizar unidades", "Permite abrir a lista e os detalhes das unidades.", "Unidades"),
    PermissionDefinition("units.search", "Pesquisar unidades", "Permite buscar por quadra, lote, rua, pessoas e contatos.", "Unidades"),
    PermissionDefinition("units.create", "Criar unidades", "Permite adicionar novas unidades ao banco.", "Unidades"),
    PermissionDefinition("units.edit", "Editar unidades", "Permite editar todos os campos operacionais da unidade.", "Unidades"),
    PermissionDefinition("units.deactivate", "Desativar unidades", "Permite marcar unidades como inativas.", "Unidades"),
    PermissionDefinition("units.update_address", "Atualizar endereço", "Permite alterar rua e número da unidade.", "Campos de unidade"),
    PermissionDefinition("units.update_resident", "Atualizar morador", "Permite alterar morador e dados de contato.", "Campos de unidade"),
    PermissionDefinition("units.update_owner", "Atualizar proprietário", "Permite alterar proprietário.", "Campos de unidade"),
    PermissionDefinition("units.update_landlord", "Atualizar locador", "Permite alterar locador.", "Campos de unidade"),
    PermissionDefinition("imports.units", "Importar Excel", "Permite importar planilhas de unidades.", "Transferência"),
    PermissionDefinition("exports.units", "Exportar dados", "Permite exportar unidades em CSV/XLSX.", "Transferência"),
    PermissionDefinition("dashboard.view", "Ver painel", "Permite visualizar resumo operacional.", "Painel"),
    PermissionDefinition("users.manage", "Gerenciar usuários", "Permite criar, editar, bloquear e definir permissões de usuários.", "Administração"),
    PermissionDefinition("audit.view", "Ver auditoria", "Permite consultar registros de auditoria.", "Administração"),
    PermissionDefinition("backup.manage", "Gerenciar backup", "Permite criar, baixar e verificar backups.", "Administração"),
    PermissionDefinition("inspections.view", "Visualizar fiscalizações", "Permite listar e abrir fiscalizações e seu histórico.", "Fiscalização"),
    PermissionDefinition("inspections.create", "Criar fiscalizações", "Permite iniciar uma nova fiscalização para uma unidade.", "Fiscalização"),
    PermissionDefinition("inspections.edit", "Editar fiscalizações", "Permite editar itens, observações e status de uma fiscalização.", "Fiscalização"),
    PermissionDefinition("inspections.manage_photos", "Gerenciar fotos de fiscalização", "Permite anexar e remover fotos de uma fiscalização.", "Fiscalização"),
    PermissionDefinition("inspections.generate_notification", "Gerar notificação", "Permite gerar o texto formal de notificação de uma fiscalização.", "Fiscalização"),
    PermissionDefinition("irregularity_rules.manage", "Gerenciar catálogo de irregularidades", "Permite criar, editar e desativar regras de irregularidade.", "Fiscalização"),
    PermissionDefinition("exports.inspections", "Exportar fiscalizações", "Permite exportar fiscalizações em CSV/XLSX.", "Transferência"),
)

ALL_PERMISSION_CODES = frozenset(definition.code for definition in PERMISSION_DEFINITIONS)

DEFAULT_ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "admin": ALL_PERMISSION_CODES,
    "engenharia": frozenset(
        {
            "units.view",
            "units.search",
            "units.create",
            "units.edit",
            "units.update_address",
            "units.update_resident",
            "units.update_owner",
            "units.update_landlord",
            "imports.units",
            "exports.units",
            "dashboard.view",
            "inspections.view",
            "inspections.create",
            "inspections.edit",
            "inspections.manage_photos",
            "inspections.generate_notification",
            "exports.inspections",
        }
    ),
    "consulta": frozenset({"units.view", "units.search", "dashboard.view", "inspections.view"}),
}


def default_permissions_for_role(role: str | None) -> set[str]:
    return set(DEFAULT_ROLE_PERMISSIONS.get((role or "consulta").strip().casefold(), DEFAULT_ROLE_PERMISSIONS["consulta"]))


def validate_permission_codes(codes: Iterable[str]) -> set[str]:
    normalized = {str(code).strip() for code in codes if str(code).strip()}
    unknown = sorted(normalized - ALL_PERMISSION_CODES)
    if unknown:
        raise AppError(422, f"Permissões desconhecidas: {', '.join(unknown)}.", "invalid_permissions")
    return normalized


def effective_permissions_from_overrides(
    role: str | None,
    overrides: Iterable[PermissionOverrideLike] | None = None,
) -> list[str]:
    normalized_role = (role or "consulta").strip().casefold()
    if normalized_role == "admin":
        return sorted(ALL_PERMISSION_CODES)

    effective = default_permissions_for_role(normalized_role)
    for override in overrides or ():
        if override.permission not in ALL_PERMISSION_CODES:
            continue
        if override.allowed:
            effective.add(override.permission)
        else:
            effective.discard(override.permission)
    return sorted(effective)


def has_permission(user, permission: str) -> bool:
    if getattr(user, "role", None) == "admin":
        return True
    return permission in set(getattr(user, "permissions", []))
