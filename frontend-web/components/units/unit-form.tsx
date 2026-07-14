"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FormSection } from "@/components/forms/form-section";
import { Input, Label, Select, Textarea } from "@/components/ui/field";
import { hasPermission } from "@/lib/permissions";
import { unitSchema, type UnitInput } from "@/lib/schemas";
import type { Condominium, Unit, User } from "@/lib/types";

type Props = {
  condominiums: Condominium[];
  unit?: Unit | null;
  user?: User | null;
  error?: string | null;
  onCancel: () => void;
  onSubmit: (data: UnitInput) => Promise<void>;
};

export function UnitForm({ condominiums, unit, user, error, onCancel, onSubmit }: Props) {
  const fullEdit = !unit || hasPermission(user, "units.edit");
  const canEditIdentity = fullEdit;
  const canEditAddress = fullEdit || hasPermission(user, "units.update_address");
  const canEditResident = fullEdit || hasPermission(user, "units.update_resident");
  const canEditOwner = fullEdit || hasPermission(user, "units.update_owner");
  const canEditLandlord = fullEdit || hasPermission(user, "units.update_landlord");
  const canEditControl = fullEdit;
  const {
    register,
    handleSubmit,
    getValues,
    reset,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<UnitInput>({
    resolver: zodResolver(unitSchema),
    defaultValues: {
      condominium_id: unit?.condominium_id || condominiums[0]?.id || 0,
      block_letter: unit?.block_letter || "",
      lot_number: unit?.lot_number || "",
      street_name: unit?.street_name || "",
      house_number: unit?.house_number || "",
      resident_name: unit?.resident_name || "",
      owner_name: unit?.owner_name || "",
      landlord_name: unit?.landlord_name || "",
      phone: unit?.phone || "",
      email: unit?.email || "",
      notes: unit?.notes || "",
      status: unit?.status || "ativo",
    },
  });

  useEffect(() => {
    const firstCondominiumId = condominiums[0]?.id;
    if (!unit && firstCondominiumId && Number(getValues("condominium_id") || 0) < 1) {
      setValue("condominium_id", firstCondominiumId, { shouldValidate: true });
    }
  }, [condominiums, getValues, setValue, unit]);

  return (
    <Card className="p-5">
      <div className="mb-5">
        <h2 className="text-lg font-semibold">{unit ? "Editar unidade" : "Nova unidade"}</h2>
        <p className="text-sm text-muted">Preencha identificacao, endereco, pessoas vinculadas e controle.</p>
      </div>
      {error && (
        <div className="mb-5 rounded-control border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
          {error}
        </div>
      )}
      <form className="space-y-5" onSubmit={handleSubmit(onSubmit)}>
        <FormSection title="Identificacao">
          <Field label="Condominio *" error={errors.condominium_id?.message}>
            <Select {...register("condominium_id")} disabled={!canEditIdentity}>
              {condominiums.map((condominium) => (
                <option key={condominium.id} value={condominium.id}>
                  {condominium.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Quadra *" error={errors.block_letter?.message}>
            <Input {...register("block_letter")} placeholder="A" disabled={!canEditIdentity} />
          </Field>
          <Field label="Lote *" error={errors.lot_number?.message}>
            <Input {...register("lot_number")} placeholder="125" disabled={!canEditIdentity} />
          </Field>
        </FormSection>

        <FormSection title="Endereco">
          <Field label="Rua">
            <Input {...register("street_name")} disabled={!canEditAddress} />
          </Field>
          <Field label="Numero">
            <Input {...register("house_number")} disabled={!canEditAddress} />
          </Field>
        </FormSection>

        <FormSection title="Pessoas vinculadas">
          <Field label="Morador">
            <Input {...register("resident_name")} disabled={!canEditResident} />
          </Field>
          <Field label="Proprietario">
            <Input {...register("owner_name")} disabled={!canEditOwner} />
          </Field>
          <Field label="Locador">
            <Input {...register("landlord_name")} disabled={!canEditLandlord} />
          </Field>
        </FormSection>

        <FormSection title="Contato e controle">
          <Field label="Telefone">
            <Input {...register("phone")} disabled={!canEditResident} />
          </Field>
          <Field label="E-mail" error={errors.email?.message}>
            <Input {...register("email")} disabled={!canEditResident} />
          </Field>
          <Field label="Status">
            <Select {...register("status")} disabled={!canEditControl}>
              <option value="ativo">ativo</option>
              <option value="inativo">inativo</option>
              <option value="alugado">alugado</option>
              <option value="vazio">vazio</option>
              <option value="reservado">reservado</option>
              <option value="em_obra">em obra</option>
              <option value="em_revisao">em revisao</option>
            </Select>
          </Field>
          <div className="sm:col-span-2 lg:col-span-3">
            <Field label="Observacoes">
              <Textarea {...register("notes")} disabled={!canEditControl} />
            </Field>
          </div>
        </FormSection>

        <div className="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button type="button" onClick={() => reset()}>
            Limpar
          </Button>
          <Button type="button" onClick={onCancel}>
            Cancelar
          </Button>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            {isSubmitting ? "Salvando..." : "Salvar unidade"}
          </Button>
        </div>
      </form>
    </Card>
  );
}

function Field({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) {
  return (
    <div>
      <Label>{label}</Label>
      {children}
      {error && <p className="mt-1 text-xs text-danger">{error}</p>}
    </div>
  );
}
