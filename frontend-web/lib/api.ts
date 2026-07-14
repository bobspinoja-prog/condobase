import axios, { AxiosError, AxiosRequestConfig } from "axios";
import { tokenStore } from "./token-store";
import type {
  Condominium,
  DashboardSummary,
  ImportPreviewReport,
  ImportReport,
  PermissionDefinition,
  SetupStatus,
  Unit,
  User,
} from "./types";

export const API_BASE_URL = process.env.NEXT_PUBLIC_CONDOBASE_API_URL || "http://localhost:8000";

export type ApiErrorPayload = {
  detail?: string;
  code?: string;
  request_id?: string;
};

export class ApiError extends Error {
  status?: number;
  code?: string;

  constructor(message: string, status?: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const http = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

http.interceptors.request.use((config) => {
  const token = tokenStore.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshing: Promise<boolean> | null = null;

async function refreshToken() {
  const refreshTokenValue = tokenStore.getRefreshToken();
  if (!refreshTokenValue) return false;
  refreshing ??= http
    .post("/auth/refresh", { refresh_token: refreshTokenValue }, { headers: { Authorization: undefined } })
    .then((response) => {
      tokenStore.setTokens(response.data.access_token, response.data.refresh_token, tokenStore.isPersistent());
      return true;
    })
    .catch(() => {
      tokenStore.clear();
      return false;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

async function request<T>(config: AxiosRequestConfig & { retryAuth?: boolean }): Promise<T> {
  try {
    const response = await http.request<T>(config);
    return response.data;
  } catch (error) {
    const axiosError = error as AxiosError<ApiErrorPayload>;
    const status = axiosError.response?.status;
    const shouldRetry =
      status === 401 && config.retryAuth !== false && !String(config.url).includes("/auth/login");
    if (shouldRetry && (await refreshToken())) {
      return request<T>({ ...config, retryAuth: false });
    }
    const payload = axiosError.response?.data;
    const message =
      payload?.detail ||
      (status === 403
        ? "Voce nao tem permissao para executar esta acao."
        : status === 401
          ? "Sessao expirada. Faca login novamente."
          : axiosError.code === "ECONNABORTED"
            ? "O servidor demorou para responder."
            : "Nao foi possivel comunicar com o servidor CondoBase.");
    throw new ApiError(message, status, payload?.code);
  }
}

export const api = {
  get: <T>(url: string, params?: Record<string, unknown>) => request<T>({ method: "GET", url, params }),
  post: <T>(url: string, data?: unknown) => request<T>({ method: "POST", url, data }),
  put: <T>(url: string, data?: unknown) => request<T>({ method: "PUT", url, data }),
  patch: <T>(url: string, data?: unknown) => request<T>({ method: "PATCH", url, data }),
  delete: <T>(url: string) => request<T>({ method: "DELETE", url }),
  uploadBytes: <T>(url: string, file: File, params?: Record<string, unknown>) =>
    request<T>({
      method: "POST",
      url,
      params,
      data: file,
      headers: {
        "Content-Type": file.type || "application/octet-stream",
      },
    }),
  download: (url: string) => request<ArrayBuffer>({ method: "GET", url, responseType: "arraybuffer" }),
};

export const setupApi = {
  status: () => api.get<SetupStatus>("/setup/status"),
  createAdmin: (data: unknown) => api.post<User>("/setup/create-admin", data),
};

export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; refresh_token: string; token_type: string }>("/auth/login", { email, password }),
  me: () => api.get<User>("/auth/me"),
  logout: (refreshToken: string | null) =>
    api.post<void>("/auth/logout", { refresh_token: refreshToken, all_sessions: false }),
};

export const dashboardApi = {
  summary: () => api.get<DashboardSummary>("/dashboard/summary"),
};

export const condominiumsApi = {
  list: () => api.get<Condominium[]>("/condominiums", { active_only: true, limit: 500 }),
};

export const unitsApi = {
  list: () => api.get<Unit[]>("/units", { limit: 500 }),
  search: (params: Record<string, unknown>) => api.get<Unit[]>("/units/search", params),
  get: (id: number) => api.get<Unit>(`/units/${id}`),
  create: (data: unknown) => api.post<Unit>("/units", data),
  update: (id: number, data: unknown) => api.put<Unit>(`/units/${id}`, data),
  deactivate: (id: number) => api.put<Unit>(`/units/${id}`, { status: "inativo" }),
};

export const usersApi = {
  list: () => api.get<User[]>("/users", { limit: 500 }),
  create: (data: unknown) => api.post<User>("/users", data),
  update: (id: number, data: unknown) => api.put<User>(`/users/${id}`, data),
  getPermissions: (id: number) => api.get<{ user_id: number; permissions: string[] }>(`/users/${id}/permissions`),
  updatePermissions: (id: number, permissions: string[]) =>
    api.put<User>(`/users/${id}/permissions`, { permissions }),
  setActive: (id: number, isActive: boolean) => api.patch<User>(`/users/${id}/status`, { is_active: isActive }),
};

export const permissionsApi = {
  list: () => api.get<PermissionDefinition[]>("/permissions"),
};

export const transferApi = {
  previewImportUnits: (file: File) =>
    api.uploadBytes<ImportPreviewReport>("/imports/units/excel/preview", file),
  importUnits: (file: File, updateExisting: boolean) =>
    api.uploadBytes<ImportReport>("/imports/units/excel", file, { update_existing: updateExisting }),
  exportExcel: () => api.download("/exports/units.xlsx"),
  exportCsv: () => api.download("/exports/units.csv"),
};
