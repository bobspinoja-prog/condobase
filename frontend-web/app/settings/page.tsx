"use client";

import { AppShell } from "@/components/layout/app-shell";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Card } from "@/components/ui/card";
import { API_BASE_URL } from "@/lib/api";

export default function SettingsPage() {
  return (
    <AuthGuard anyPermissions={["users.manage", "audit.view", "backup.manage"]}>
      <AppShell title="Ajustes" subtitle="Configuracoes do cliente web e PWA.">
        <div className="grid gap-4 lg:grid-cols-2">
          <Card className="p-5">
            <p className="text-xs font-semibold uppercase text-muted">API</p>
            <h2 className="mt-2 text-lg font-semibold">Servidor CondoBase</h2>
            <p className="glass-control mt-2 p-3 font-mono text-sm text-accent">
              {API_BASE_URL}
            </p>
            <p className="mt-3 text-sm text-muted">
              Configure esta URL com `NEXT_PUBLIC_CONDOBASE_API_URL` no ambiente de deploy.
            </p>
          </Card>
          <Card className="p-5">
            <p className="text-xs font-semibold uppercase text-muted">PWA</p>
            <h2 className="mt-2 text-lg font-semibold">Instalavel no navegador</h2>
            <p className="mt-2 text-sm text-muted">
              O manifesto e service worker ja estao configurados. Em producao, use HTTPS para habilitar instalacao em
              Android, iOS e desktop.
            </p>
          </Card>
        </div>
      </AppShell>
    </AuthGuard>
  );
}
