"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { FileSpreadsheet, SearchCheck, Upload } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { transferApi } from "@/lib/api";
import type { ImportPreviewReport, ImportReport } from "@/lib/types";

export default function ImportPage() {
  return (
    <AuthGuard permissions={["imports.units"]}>
      <ImportContent />
    </AuthGuard>
  );
}

function ImportContent() {
  const [file, setFile] = useState<File | null>(null);
  const [updateExisting, setUpdateExisting] = useState(true);
  const [preview, setPreview] = useState<ImportPreviewReport | null>(null);
  const [report, setReport] = useState<ImportReport | null>(null);

  const previewMutation = useMutation({
    mutationFn: () => {
      if (!file) throw new Error("Selecione um arquivo.");
      return transferApi.previewImportUnits(file);
    },
    onSuccess: (data) => {
      setPreview(data);
      setReport(null);
    },
  });

  const mutation = useMutation({
    mutationFn: () => {
      if (!file) throw new Error("Selecione um arquivo.");
      return transferApi.importUnits(file, updateExisting);
    },
    onSuccess: setReport,
  });

  return (
    <AppShell title="Importar" subtitle="Envie planilhas Excel para cadastrar ou atualizar unidades.">
      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <Card className="p-5">
          <FileSpreadsheet className="mb-4 h-9 w-9 text-accent" />
          <h2 className="text-lg font-semibold">Importar Excel</h2>
          <p className="mt-2 text-sm text-muted">
            A planilha precisa conter Quadra e Lote. Inclua a coluna Condominio para importacao automatica por nome.
          </p>
          <div className="mt-5 space-y-4">
            <input
              type="file"
              accept=".xlsx"
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null);
                setPreview(null);
                setReport(null);
              }}
              className="liquid-motion glass-control block w-full p-3 text-sm text-muted file:mr-3 file:rounded-full file:border-0 file:bg-white/55 file:px-3 file:py-1.5 file:text-sm file:font-semibold file:text-text"
            />
            <label className="flex items-center gap-2 text-sm text-muted">
              <input
                type="checkbox"
                checked={updateExisting}
                onChange={(event) => setUpdateExisting(event.target.checked)}
                className="h-4 w-4 accent-accent"
              />
              Atualizar registros existentes
            </label>
            <div className="flex flex-col gap-3 sm:flex-row">
              <Button disabled={!file || previewMutation.isPending} onClick={() => previewMutation.mutate()}>
                <SearchCheck className="h-4 w-4" />
                {previewMutation.isPending ? "Validando..." : "Pre-visualizar"}
              </Button>
              <Button variant="primary" disabled={!file || mutation.isPending} onClick={() => mutation.mutate()}>
                <Upload className="h-4 w-4" />
                {mutation.isPending ? "Importando..." : "Enviar planilha"}
              </Button>
            </div>
            {previewMutation.isError && <p className="text-sm text-danger">{String(previewMutation.error.message)}</p>}
            {mutation.isError && <p className="text-sm text-danger">{String(mutation.error.message)}</p>}
          </div>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Relatorio</CardTitle>
          </CardHeader>
          {preview && !report ? (
            <div className="space-y-4 p-5">
              <div className="grid gap-3 sm:grid-cols-4">
                <Metric label="Lidas" value={preview.total_rows} />
                <Metric label="Validas" value={preview.valid_rows} />
                <Metric label="Duplicadas" value={preview.duplicate_rows} />
                <Metric label="Com erro" value={preview.error_rows} />
              </div>
              <div className="glass-control max-h-72 overflow-auto">
                {preview.rows.map((row) => (
                  <div key={row.row} className="border-b border-border px-3 py-2 text-sm last:border-0">
                    <span
                      className={
                        row.status === "error"
                          ? "text-danger"
                          : row.status === "duplicate"
                            ? "text-warning"
                            : "text-success"
                      }
                    >
                      Linha {row.row}: {row.status}
                    </span>
                    {row.message && <span className="ml-2 text-muted">{row.message}</span>}
                  </div>
                ))}
              </div>
            </div>
          ) : report ? (
            <div className="grid gap-3 p-5 sm:grid-cols-4">
              <Metric label="Lidas" value={report.total_rows} />
              <Metric label="Importadas" value={report.created} />
              <Metric label="Atualizadas" value={report.updated} />
              <Metric label="Ignoradas" value={report.skipped} />
              {report.errors.length > 0 && (
                <div className="sm:col-span-4">
                  <p className="mb-2 text-sm font-semibold text-danger">Erros</p>
                  <div className="glass-control max-h-64 overflow-auto">
                    {report.errors.map((error) => (
                      <p key={`${error.row}-${error.message}`} className="border-b border-border px-3 py-2 text-sm text-muted last:border-0">
                        Linha {error.row}: {error.message}
                      </p>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <p className="p-5 text-sm text-muted">O relatorio aparecera aqui apos o envio.</p>
          )}
        </Card>
      </div>
    </AppShell>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div className="glass-control p-4">
      <p className="text-xs uppercase text-muted">{label}</p>
      <p className="mt-2 text-2xl font-bold">{value}</p>
    </div>
  );
}
