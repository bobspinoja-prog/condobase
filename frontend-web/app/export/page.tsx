"use client";

import { useState } from "react";
import { Download } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiError, transferApi } from "@/lib/api";
import { downloadBlob } from "@/lib/utils";

export default function ExportPage() {
  return (
    <AuthGuard permissions={["exports.units"]}>
      <AppShell title="Exportar" subtitle="Baixe a base atual de unidades pelo navegador.">
        <div className="grid gap-4 md:grid-cols-2">
          <ExportCard
            title="Excel"
            description="Arquivo .xlsx para analise e compartilhamento administrativo."
            onClick={async () => {
              const content = await transferApi.exportExcel();
              downloadBlob(content, "condobase_unidades.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
            }}
          />
          <ExportCard
            title="CSV"
            description="Arquivo .csv leve para integracoes e planilhas simples."
            onClick={async () => {
              const content = await transferApi.exportCsv();
              downloadBlob(content, "condobase_unidades.csv", "text/csv;charset=utf-8");
            }}
          />
        </div>
      </AppShell>
    </AuthGuard>
  );
}

function ExportCard({ title, description, onClick }: { title: string; description: string; onClick: () => Promise<void> }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleDownload() {
    setLoading(true);
    setError(null);
    try {
      await onClick();
    } catch (error) {
      setError(error instanceof ApiError ? error.message : "Nao foi possivel baixar o arquivo.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="p-5">
      <Download className="mb-4 h-8 w-8 text-accent" />
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="mt-2 min-h-12 text-sm text-muted">{description}</p>
      {error && <p className="mt-3 text-sm text-danger">{error}</p>}
      <Button className="mt-5" variant="primary" disabled={loading} onClick={() => void handleDownload()}>
        {loading ? "Baixando..." : `Baixar ${title}`}
      </Button>
    </Card>
  );
}
