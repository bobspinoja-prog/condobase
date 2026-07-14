"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Download, FileSpreadsheet, Plus, Search } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { SummaryCards } from "@/components/dashboard/summary-cards";
import { dashboardApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { canCreateUnits, canExport, canImport } from "@/lib/permissions";

export default function DashboardPage() {
  return (
    <AuthGuard permissions={["dashboard.view"]}>
      <DashboardContent />
    </AuthGuard>
  );
}

function DashboardContent() {
  const { user } = useAuth();
  const summary = useQuery({ queryKey: ["dashboard-summary"], queryFn: dashboardApi.summary, refetchInterval: 45_000 });

  return (
    <AppShell title="Dashboard" subtitle="Resumo geral conectado ao backend CondoBase.">
      <div className="space-y-5">
        <SummaryCards summary={summary.data} />

        <div className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
          <Card>
            <CardHeader>
              <CardTitle>Atalhos principais</CardTitle>
            </CardHeader>
            <div className="grid gap-3 p-5 sm:grid-cols-2">
              <Button asChild variant="secondary" className="justify-start">
                <Link href="/units">
                  <Search className="h-4 w-4" />
                  Pesquisar unidades
                </Link>
              </Button>
              {canCreateUnits(user) && (
                <Button asChild variant="primary" className="justify-start">
                  <Link href="/units?new=1">
                    <Plus className="h-4 w-4" />
                    Nova unidade
                  </Link>
                </Button>
              )}
              {canImport(user) && (
                <Button asChild className="justify-start">
                  <Link href="/import">
                    <FileSpreadsheet className="h-4 w-4" />
                    Importar Excel
                  </Link>
                </Button>
              )}
              {canExport(user) && (
                <Button asChild className="justify-start">
                  <Link href="/export">
                    <Download className="h-4 w-4" />
                    Exportar dados
                  </Link>
                </Button>
              )}
            </div>
          </Card>

          <Card className="p-5">
            <p className="text-xs font-semibold uppercase text-muted">Sincronizacao</p>
            <h2 className="mt-2 text-lg font-semibold">Fonte unica da verdade</h2>
            <p className="mt-2 text-sm text-muted">
              Web, PWA e Desktop usam a mesma API. Ao cadastrar uma unidade aqui, ela aparece no Desktop ao recarregar
              ou pesquisar.
            </p>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
