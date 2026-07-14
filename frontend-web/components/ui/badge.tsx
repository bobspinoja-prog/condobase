import { cn } from "@/lib/utils";
import type { UnitStatus } from "@/lib/types";

const statusClasses: Record<UnitStatus, string> = {
  ativo: "border-success/25 bg-success/10 text-success",
  inativo: "border-danger/25 bg-danger/10 text-danger",
  alugado: "border-accent/25 bg-accent/10 text-accent",
  vazio: "border-slate-400/30 bg-white/35 text-muted",
  reservado: "border-warning/25 bg-warning/10 text-warning",
  em_obra: "border-orange/25 bg-orange/10 text-orange",
  em_revisao: "border-review/25 bg-review/10 text-review",
};

const statusLabels: Record<UnitStatus, string> = {
  ativo: "ativo",
  inativo: "inativo",
  alugado: "alugado",
  vazio: "vazio",
  reservado: "reservado",
  em_obra: "em obra",
  em_revisao: "em revisao",
};

export function StatusBadge({ status }: { status: UnitStatus | string }) {
  const normalized = normalizeStatus(status);
  const classes = statusClasses[normalized as UnitStatus] || "border-white/50 bg-white/35 text-muted";

  return (
    <span
      className={cn(
        "inline-flex rounded-full border px-2.5 py-1 text-[11px] font-bold uppercase backdrop-blur-xl",
        classes,
      )}
    >
      {statusLabels[normalized as UnitStatus] || String(normalized).replace("_", " ")}
    </span>
  );
}

export function RoleBadge({ role }: { role: string }) {
  const label = role === "admin" ? "Admin" : role === "engenharia" ? "Engenheiro" : "Visualizador";
  return (
    <span className="inline-flex rounded-full border border-white/60 bg-white/35 px-2.5 py-1 text-xs font-semibold text-muted backdrop-blur-xl">
      {label}
    </span>
  );
}

function normalizeStatus(status: UnitStatus | string) {
  const rawStatus = String(status).trim().toLowerCase();
  if (rawStatus === "em obra") return "em_obra";
  if (rawStatus === "em revisao") return "em_revisao";
  return rawStatus;
}
