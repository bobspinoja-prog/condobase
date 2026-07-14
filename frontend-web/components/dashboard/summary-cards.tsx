import { Building2, CheckCircle2, Clock, Construction, Home, KeyRound, PauseCircle } from "lucide-react";
import { Card } from "@/components/ui/card";
import type { DashboardSummary } from "@/lib/types";

const cards = [
  { key: "total_unidades", label: "Total", icon: Building2, color: "text-text" },
  { key: "ativas", label: "Ativas", icon: CheckCircle2, color: "text-success" },
  { key: "alugadas", label: "Alugadas", icon: KeyRound, color: "text-accent" },
  { key: "vazias", label: "Vazias", icon: Home, color: "text-muted" },
  { key: "reservadas", label: "Reservadas", icon: Clock, color: "text-warning" },
  { key: "em_obra", label: "Em obra", icon: Construction, color: "text-orange" },
  { key: "em_revisao", label: "Em revisao", icon: PauseCircle, color: "text-review" },
] as const;

export function SummaryCards({ summary }: { summary?: DashboardSummary }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-7">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <Card key={card.key} className="p-4 motion-safe:hover:-translate-y-0.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase text-muted">{card.label}</span>
              <Icon className={`h-4 w-4 ${card.color}`} />
            </div>
            <p className={`mt-3 text-3xl font-bold ${card.color}`}>{summary?.[card.key] ?? 0}</p>
          </Card>
        );
      })}
    </div>
  );
}
