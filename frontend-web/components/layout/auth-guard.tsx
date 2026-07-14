"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useAuth } from "@/lib/auth";
import { hasPermission, normalizeRole, type Role } from "@/lib/permissions";

export function AuthGuard({
  children,
  roles,
  permissions,
  anyPermissions,
}: {
  children: React.ReactNode;
  roles?: Role[];
  permissions?: string[];
  anyPermissions?: string[];
}) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const allowedByRole = !roles || (user && roles.includes(normalizeRole(user.role)));
  const allowedByPermission = !permissions || (user && permissions.every((permission) => hasPermission(user, permission)));
  const allowedByAnyPermission =
    !anyPermissions || (user && anyPermissions.some((permission) => hasPermission(user, permission)));
  const allowed = Boolean(user && allowedByRole && allowedByPermission && allowedByAnyPermission);

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading) {
    return <div className="liquid-auth-page text-muted">Carregando sessao...</div>;
  }

  if (!user) return null;
  if (!allowed) {
    return (
      <div className="liquid-auth-page px-4 text-center">
        <div className="surface-floating max-w-md p-6">
          <h1 className="text-xl font-semibold text-text">Permissao insuficiente</h1>
          <p className="mt-2 text-sm text-muted">
            Seu usuario nao possui acesso a esta area. Solicite a liberacao ao administrador.
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
