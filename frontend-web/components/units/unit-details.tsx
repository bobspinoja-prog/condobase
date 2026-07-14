"use client";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { StatusBadge } from "@/components/ui/badge";
import { formatDate } from "@/lib/utils";
import type { Unit } from "@/lib/types";

export function UnitDetails({
  unit,
  canEdit,
  onEdit,
  onClose,
}: {
  unit: Unit;
  canEdit: boolean;
  onEdit: () => void;
  onClose: () => void;
}) {
  return (
    <Card className="p-5">
      <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="text-xl font-bold">
            Quadra {unit.block_letter} - Lote {unit.lot_number}
          </h2>
          <p className="mt-1 text-sm text-muted">{unit.condominium_name}</p>
        </div>
        <StatusBadge status={unit.status} />
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Item label="Rua" value={unit.street_name} />
        <Item label="Numero" value={unit.house_number} />
        <Item label="Morador" value={unit.resident_name} />
        <Item label="Proprietario" value={unit.owner_name} />
        <Item label="Locador" value={unit.landlord_name} />
        <Item label="Telefone" value={unit.phone} />
        <Item label="E-mail" value={unit.email} />
        <Item label="Criado em" value={formatDate(unit.created_at)} />
        <Item label="Atualizado em" value={formatDate(unit.updated_at)} />
        <div className="sm:col-span-2 lg:col-span-3">
          <Item label="Observacoes" value={unit.notes} />
        </div>
      </div>
      <div className="mt-6 flex justify-end gap-3">
        <Button onClick={onClose}>Fechar</Button>
        {canEdit && (
          <Button variant="primary" onClick={onEdit}>
            Editar
          </Button>
        )}
      </div>
    </Card>
  );
}

function Item({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="rounded-control border border-white/60 bg-white/35 p-3 backdrop-blur-xl">
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-1 break-words text-sm font-medium text-text">{value || "-"}</p>
    </div>
  );
}
