"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { authApi } from "./api";
import { tokenStore } from "./token-store";
import type { User } from "./types";

type AuthContextValue = {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, remember: boolean) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  const refreshUser = useCallback(async () => {
    const current = await authApi.me();
    setUser(current);
  }, []);

  const login = useCallback(async (email: string, password: string, remember: boolean) => {
    const tokens = await authApi.login(email, password);
    tokenStore.setTokens(tokens.access_token, tokens.refresh_token, remember);
    const current = await authApi.me();
    setUser(current);
    return current;
  }, []);

  const logout = useCallback(async () => {
    const refreshToken = tokenStore.getRefreshToken();
    try {
      if (tokenStore.getAccessToken()) {
        await authApi.logout(refreshToken);
      }
    } finally {
      tokenStore.clear();
      setUser(null);
      router.replace("/login");
    }
  }, [router]);

  useEffect(() => {
    let active = true;

    async function loadCurrentUser() {
      const token = tokenStore.getAccessToken();
      if (!token) {
        if (active) setLoading(false);
        return;
      }

      try {
        const current = await authApi.me();
        if (active) setUser(current);
      } catch {
        tokenStore.clear();
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadCurrentUser();

    return () => {
      active = false;
    };
  }, []);

  const value = useMemo(() => ({ user, loading, login, logout, refreshUser }), [user, loading, login, logout, refreshUser]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
