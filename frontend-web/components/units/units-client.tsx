"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input, Select } from "@/components/ui/field";
import { StatusBadge } from "@/components/ui/badge";
import { UnitDetails } from "./unit-details";
import { UnitForm } from "./unit-form";
import { ApiError, condominiumsApi, unitsApi } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { canCreateUnits, canDeactivateUnits, canUpdateAnyUnitField, hasPermission } from "@/lib/permissions";
import type { Unit, User } from "@/lib/types";
import type { UnitInput } from "@/lib/schemas";

export function UnitsClient() {
  const queryClient = useQueryClient();
  const searchParams = useSearchParams();
  const { user } = useAuth();
  const canCreate = canCreateUnits(user);
  const canEdit = canUpdateAnyUnitField(user);
  const canDeactivate = canDeactivateUnits(user);
  const canSearch = hasPermission(user, "units.search");
  const [term, setTerm] = useState("");
  const [condominium, setCondominium] = useState("Todos");
  const [status, setStatus] = useState("Todos");
  const [mode, setMode] = useState<"list" | "new" | "edit" | "detail">("list");
  const [selected, setSelected] = useState<Unit | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const condominiums = useQuery({ queryKey: ["condominiums"], queryFn: condominiumsApi.list });
  const units = useQuery({
    queryKey: ["units", term, condominium, status],
    queryFn: () => {
      const hasFilters = canSearch && (term.trim() || condominium !== "Todos" || status !== "Todos");
      if (!hasFilters) return unitsApi.list();
      return unitsApi.search({
        q: term.trim(),
        condominium: condominium === "Todos" ? undefined : condominium,
        status: status === "Todos" ? undefined : status,
        limit: 500,
      });
    },
    refetchInterval: 60_000,
  });

  const createMutation = useMutation({
    mutationFn: (data: UnitInput) => unitsApi.create(cleanUnitPayload(data)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["units"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setFormError(null);
      setMode("list");
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<UnitInput> }) => unitsApi.update(id, cleanUnitPayload(data)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["units"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setFormError(null);
      setMode("list");
      setSelected(null);
    },
  });

  const deactivateMutation = useMutation({
    mutationFn: (id: number) => unitsApi.deactivate(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["units"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  useEffect(() => {
    if (searchParams.get("new") !== "1" || !canCreate) return;
    const timer = window.setTimeout(() => setMode("new"), 0);
    return () => window.clearTimeout(timer);
  }, [searchParams, canCreate]);

  const unitList = units.data || [];
  const condoNames = useMemo(() => ["Todos", ...(condominiums.data || []).map((item) => item.name)], [condominiums.data]);

  return (
    <AppShell title="Unidades" subtitle="Pesquise, cadastre e mantenha a base sincronizada com a API.">
      <div className="space-y-4">
        <Card className="p-4">
          <div className="grid gap-3 lg:grid-cols-[1fr_220px_180px_auto]">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-subtle" />
              <Input
                className="pl-9"
                placeholder="Pesquisar por quadra, lote, rua, morador, proprietario, locador..."
                value={term}
                onChange={(event) => setTerm(event.target.value)}
              />
              <p className="mt-2 text-xs text-subtle">Exemplos: A-125, Quadra B lote 34, Rua das Palmeiras, Joao Silva</p>
            </div>
            <Select value={condominium} onChange={(event) => setCondominium(event.target.value)}>
              {condoNames.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </Select>
            <Select value={status} onChange={(event) => setStatus(event.target.value)}>
              <option>Todos</option>
              <option value="ativo">ativo</option>
              <option value="inativo">inativo</option>
              <option value="alugado">alugado</option>
              <option value="vazio">vazio</option>
              <option value="reservado">reservado</option>
              <option value="em_obra">em obra</option>
              <option value="em_revisao">em revisao</option>
            </Select>
            {canCreate && (
              <Button
                variant="primary"
                onClick={() => {
                  setFormError(null);
                  setMode("new");
                }}
              >
                <Plus className="h-4 w-4" />
                Nova unidade
              </Button>
            )}
          </div>
        </Card>

        {mode === "new" && (
          <UnitForm
            condominiums={condominiums.data || []}
            user={user}
            error={formError}
            onCancel={() => {
              setFormError(null);
              setMode("list");
            }}
            onSubmit={async (data) => {
              setFormError(null);
              try {
                await createMutation.mutateAsync(data);
              } catch (error) {
                setFormError(error instanceof ApiError ? error.message : "Nao foi possivel salvar a unidade.");
              }
            }}
          />
        )}
        {mode === "edit" && selected && (
          <UnitForm
            condominiums={condominiums.data || []}
            unit={selected}
            user={user}
            error={formError}
            onCancel={() => {
              setFormError(null);
              setMode("list");
            }}
            onSubmit={async (data) => {
              setFormError(null);
              try {
                await updateMutation.mutateAsync({ id: selected.id, data: editableUnitPayload(data, user) });
              } catch (error) {
                setFormError(error instanceof ApiError ? error.message : "Nao foi possivel salvar a unidade.");
              }
            }}
          />
        )}
        {mode === "detail" && selected && (
          <UnitDetails
            unit={selected}
            canEdit={canEdit}
            onClose={() => setMode("list")}
            onEdit={() => {
              setFormError(null);
              setMode("edit");
            }}
          />
        )}

        {units.isLoading ? (
          <Card className="p-6 text-sm text-muted">Carregando unidades...</Card>
        ) : unitList.length === 0 ? (
          <EmptyState title="Nenhuma unidade encontrada" message="Cadastre uma unidade ou ajuste os filtros de busca." />
        ) : (
          <UnitsTable
            units={unitList}
            canEdit={canEdit}
            canDeactivate={canDeactivate}
            onDetails={(unit) => {
              setSelected(unit);
              setMode("detail");
            }}
            onEdit={(unit) => {
              setSelected(unit);
              setFormError(null);
              setMode("edit");
            }}
            onDeactivate={(unit) => {
              if (window.confirm("Deseja desativar esta unidade?")) deactivateMutation.mutate(unit.id);
            }}
          />
        )}
      </div>
    </AppShell>
  );
}

function UnitsTable({
  units,
  canEdit,
  canDeactivate,
  onDetails,
  onEdit,
  onDeactivate,
}: {
  units: Unit[];
  canEdit: boolean;
  canDeactivate: boolean;
  onDetails: (unit: Unit) => void;
  onEdit: (unit: Unit) => void;
  onDeactivate: (unit: Unit) => void;
}) {
  return (
    <>
      <Card className="hidden overflow-hidden lg:block">
        <table className="w-full border-collapse text-left text-sm">
          <thead className="bg-white/35 text-xs uppercase tracking-[0.08em] text-muted backdrop-blur-xl">
            <tr>
              {["Condominio", "Quadra", "Lote", "Rua", "No.", "Morador", "Proprietario", "Locador", "Status", "Acoes"].map((header) => (
                <th key={header} className="px-4 py-3 font-semibold">
                  {header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {units.map((unit) => (
              <tr key={unit.id} className="liquid-motion border-t border-border hover:bg-white/35">
                <td className="px-4 py-3">{unit.condominium_name || "-"}</td>
                <td className="px-4 py-3 font-mono font-bold">{unit.block_letter}</td>
                <td className="px-4 py-3 font-mono font-bold">{unit.lot_number}</td>
                <td className="px-4 py-3">{unit.street_name || "-"}</td>
                <td className="px-4 py-3">{unit.house_number || "-"}</td>
                <td className="px-4 py-3">{unit.resident_name || "-"}</td>
                <td className="px-4 py-3">{unit.owner_name || "-"}</td>
                <td className="px-4 py-3">{unit.landlord_name || "-"}</td>
                <td className="px-4 py-3">
                  <StatusBadge status={unit.status} />
                </td>
                <td className="space-x-2 px-4 py-3">
                  <button className="text-accent hover:underline" onClick={() => onDetails(unit)}>
                    Ver
                  </button>
                  {(canEdit || canDeactivate) && (
                    <>
                      {canEdit && (
                        <button className="text-muted hover:text-text" onClick={() => onEdit(unit)}>
                          Editar
                        </button>
                      )}
                      {canDeactivate && (
                        <button className="text-danger hover:underline" onClick={() => onDeactivate(unit)}>
                          Desativar
                        </button>
                      )}
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <div className="grid gap-3 lg:hidden">
        {units.map((unit) => (
          <Card key={unit.id} className="p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm text-muted">{unit.condominium_name}</p>
                <h3 className="text-lg font-bold">
                  Quadra {unit.block_letter} / Lote {unit.lot_number}
                </h3>
              </div>
              <StatusBadge status={unit.status} />
            </div>
            <p className="mt-3 text-sm text-muted">{unit.street_name || "Rua nao informada"} {unit.house_number || ""}</p>
            <p className="mt-1 text-sm">Morador: {unit.resident_name || "-"}</p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button onClick={() => onDetails(unit)}>Ver</Button>
              {canEdit && <Button onClick={() => onEdit(unit)}>Editar</Button>}
              {canDeactivate && <Button variant="danger" onClick={() => onDeactivate(unit)}>Desativar</Button>}
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}

function cleanUnitPayload(data: Partial<UnitInput>) {
  return Object.fromEntries(
    Object.entries(data).map(([key, value]) => [key, value === "" ? null : value]),
  );
}

function editableUnitPayload(data: UnitInput, user: User | null) {
  if (hasPermission(user, "units.edit")) return data;

  const allowed = new Set<keyof UnitInput>();
  if (hasPermission(user, "units.update_address")) {
    allowed.add("street_name");
    allowed.add("house_number");
  }
  if (hasPermission(user, "units.update_resident")) {
    allowed.add("resident_name");
    allowed.add("phone");
    allowed.add("email");
  }
  if (hasPermission(user, "units.update_owner")) allowed.add("owner_name");
  if (hasPermission(user, "units.update_landlord")) allowed.add("landlord_name");

  return Object.fromEntries(Object.entries(data).filter(([key]) => allowed.has(key as keyof UnitInput)));
}
