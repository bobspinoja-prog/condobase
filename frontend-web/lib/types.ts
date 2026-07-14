export type User = {
  id: number;
  public_id?: string;
  organization_id?: number | null;
  name: string;
  email: string;
  role: "admin" | "engenharia" | "consulta" | string;
  is_active: boolean;
  permissions?: string[];
  created_at?: string;
  updated_at?: string;
  last_login_at?: string | null;
};

export type PermissionDefinition = {
  code: string;
  label: string;
  description: string;
  group: string;
};

export type Condominium = {
  id: number;
  public_id?: string;
  organization_id: number;
  name: string;
  description?: string | null;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
};

export type UnitStatus = "ativo" | "inativo" | "alugado" | "vazio" | "reservado" | "em_obra" | "em_revisao";

export type Unit = {
  id: number;
  public_id?: string;
  condominium_id: number;
  condominium_name?: string | null;
  block_letter: string;
  lot_number: string;
  street_name?: string | null;
  house_number?: string | null;
  resident_name?: string | null;
  owner_name?: string | null;
  landlord_name?: string | null;
  phone?: string | null;
  email?: string | null;
  notes?: string | null;
  status: UnitStatus;
  created_by_id?: number | null;
  updated_by_id?: number | null;
  created_at?: string;
  updated_at?: string;
  deleted_at?: string | null;
};

export type DashboardSummary = {
  total_unidades: number;
  ativas: number;
  inativas: number;
  alugadas: number;
  vazias: number;
  reservadas: number;
  em_obra: number;
  em_revisao: number;
};

export type ImportReport = {
  total_rows: number;
  created: number;
  updated: number;
  skipped: number;
  errors: Array<{ row: number; message: string }>;
};

export type ImportPreviewReport = {
  total_rows: number;
  valid_rows: number;
  duplicate_rows: number;
  error_rows: number;
  rows: Array<{
    row: number;
    status: "valid" | "duplicate" | "error" | string;
    message?: string | null;
    data: Record<string, unknown>;
  }>;
};

export type SetupStatus = {
  admin_exists: boolean;
  can_create_first_admin: boolean;
};
