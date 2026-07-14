import type { PermissionDefinition, User } from "./types";

export type Role = "admin" | "engenharia" | "consulta";

export const PERMISSION_DEFINITIONS: PermissionDefinition[] = [
  { code: "units.view", label: "Visualizar unidades", description: "Permite abrir a lista e os detalhes das unidades.", group: "Unidades" },
  { code: "units.search", label: "Pesquisar unidades", description: "Permite buscar por quadra, lote, rua, pessoas e contatos.", group: "Unidades" },
  { code: "units.create", label: "Criar unidades", description: "Permite adicionar novas unidades ao banco.", group: "Unidades" },
  { code: "units.edit", label: "Editar unidades", description: "Permite editar todos os campos operacionais da unidade.", group: "Unidades" },
  { code: "units.deactivate", label: "Desativar unidades", description: "Permite marcar unidades como inativas.", group: "Unidades" },
  { code: "units.update_address", label: "Atualizar endereco", description: "Permite alterar rua e numero da unidade.", group: "Campos de unidade" },
  { code: "units.update_resident", label: "Atualizar morador", description: "Permite alterar morador e dados de contato.", group: "Campos de unidade" },
  { code: "units.update_owner", label: "Atualizar proprietario", description: "Permite alterar proprietario.", group: "Campos de unidade" },
  { code: "units.update_landlord", label: "Atualizar locador", description: "Permite alterar locador.", group: "Campos de unidade" },
  { code: "imports.units", label: "Importar Excel", description: "Permite importar planilhas de unidades.", group: "Transferencia" },
  { code: "exports.units", label: "Exportar dados", description: "Permite exportar unidades em CSV/XLSX.", group: "Transferencia" },
  { code: "dashboard.view", label: "Ver dashboard", description: "Permite visualizar resumo operacional.", group: "Dashboard" },
  { code: "users.manage", label: "Gerenciar usuarios", description: "Permite criar, editar, bloquear e definir permissoes de usuarios.", group: "Administracao" },
  { code: "audit.view", label: "Ver auditoria", description: "Permite consultar registros de auditoria.", group: "Administracao" },
  { code: "backup.manage", label: "Gerenciar backup", description: "Permite criar, baixar e verificar backups.", group: "Administracao" },
];

export const ALL_PERMISSION_CODES = PERMISSION_DEFINITIONS.map((permission) => permission.code);

export const DEFAULT_ROLE_PERMISSIONS: Record<Role, string[]> = {
  admin: ALL_PERMISSION_CODES,
  engenharia: [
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
  ],
  consulta: ["units.view", "units.search", "dashboard.view"],
};

type PermissionSubject = Pick<User, "role" | "permissions"> | string | null | undefined;

export function normalizeRole(role?: string | null): Role {
  const value = (role || "consulta").toLowerCase();
  if (value === "administrador") return "admin";
  if (value === "engenheiro" || value === "editor") return "engenharia";
  if (value === "visualizador" || value === "viewer") return "consulta";
  if (value === "admin" || value === "engenharia" || value === "consulta") return value;
  return "consulta";
}

export function roleLabel(role?: string | null) {
  const value = normalizeRole(role);
  if (value === "admin") return "Administrador";
  if (value === "engenharia") return "Engenheiro";
  return "Visualizador";
}

export function defaultPermissionsForRole(role?: string | null) {
  return [...DEFAULT_ROLE_PERMISSIONS[normalizeRole(role)]];
}

export function permissionsFor(subject?: PermissionSubject) {
  if (!subject) return defaultPermissionsForRole("consulta");
  if (typeof subject === "string") return defaultPermissionsForRole(subject);
  if (normalizeRole(subject.role) === "admin") return [...ALL_PERMISSION_CODES];
  return subject.permissions?.length ? [...subject.permissions] : defaultPermissionsForRole(subject.role);
}

export function hasPermission(subject: PermissionSubject, permission: string) {
  if (typeof subject !== "string" && normalizeRole(subject?.role) === "admin") return true;
  return permissionsFor(subject).includes(permission);
}

export function canManageUsers(subject?: PermissionSubject) {
  return hasPermission(subject, "users.manage");
}

export function canManageUnits(subject?: PermissionSubject) {
  return hasPermission(subject, "units.create") || hasPermission(subject, "units.edit");
}

export function canCreateUnits(subject?: PermissionSubject) {
  return hasPermission(subject, "units.create");
}

export function canEditUnits(subject?: PermissionSubject) {
  return hasPermission(subject, "units.edit");
}

export function canUpdateAnyUnitField(subject?: PermissionSubject) {
  return (
    canEditUnits(subject) ||
    hasPermission(subject, "units.update_address") ||
    hasPermission(subject, "units.update_resident") ||
    hasPermission(subject, "units.update_owner") ||
    hasPermission(subject, "units.update_landlord")
  );
}

export function canDeactivateUnits(subject?: PermissionSubject) {
  return hasPermission(subject, "units.deactivate");
}

export function canImport(subject?: PermissionSubject) {
  return hasPermission(subject, "imports.units");
}

export function canExport(subject?: PermissionSubject) {
  return hasPermission(subject, "exports.units");
}

export function canBackup(subject?: PermissionSubject) {
  return hasPermission(subject, "backup.manage");
}
