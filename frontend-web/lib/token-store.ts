const ACCESS_TOKEN_KEY = "condobase.access_token";
const REFRESH_TOKEN_KEY = "condobase.refresh_token";
const STORAGE_KIND_KEY = "condobase.storage_kind";

type StorageKind = "local" | "session";

let memoryAccessToken: string | null = null;
let memoryRefreshToken: string | null = null;

function storage(kind?: StorageKind): Storage | null {
  if (typeof window === "undefined") return null;
  const selected = kind || ((window.localStorage.getItem(STORAGE_KIND_KEY) as StorageKind | null) ?? "session");
  return selected === "local" ? window.localStorage : window.sessionStorage;
}

export const tokenStore = {
  getAccessToken() {
    return memoryAccessToken ?? storage()?.getItem(ACCESS_TOKEN_KEY) ?? null;
  },
  getRefreshToken() {
    return memoryRefreshToken ?? storage()?.getItem(REFRESH_TOKEN_KEY) ?? null;
  },
  setTokens(accessToken: string, refreshToken: string | null, remember: boolean) {
    memoryAccessToken = accessToken;
    memoryRefreshToken = refreshToken;
    if (typeof window === "undefined") return;
    const kind: StorageKind = remember ? "local" : "session";
    window.localStorage.setItem(STORAGE_KIND_KEY, kind);
    const selected = storage(kind);
    const other = storage(kind === "local" ? "session" : "local");
    selected?.setItem(ACCESS_TOKEN_KEY, accessToken);
    if (refreshToken) selected?.setItem(REFRESH_TOKEN_KEY, refreshToken);
    other?.removeItem(ACCESS_TOKEN_KEY);
    other?.removeItem(REFRESH_TOKEN_KEY);
  },
  isPersistent() {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(STORAGE_KIND_KEY) === "local";
  },
  clear() {
    memoryAccessToken = null;
    memoryRefreshToken = null;
    if (typeof window === "undefined") return;
    window.localStorage.removeItem(ACCESS_TOKEN_KEY);
    window.localStorage.removeItem(REFRESH_TOKEN_KEY);
    window.localStorage.removeItem(STORAGE_KIND_KEY);
    window.sessionStorage.removeItem(ACCESS_TOKEN_KEY);
    window.sessionStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};
