import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Informe um e-mail valido."),
  password: z.string().min(1, "Informe a senha."),
  remember: z.boolean().default(true),
});

export const setupAdminSchema = z.object({
  name: z.string().min(2, "Informe o nome."),
  email: z.string().email("Informe um e-mail valido."),
  password: z.string().min(6, "Use pelo menos 6 caracteres."),
  organization_name: z.string().min(2, "Informe a organizacao."),
});

export const unitSchema = z.object({
  condominium_id: z.coerce.number().min(1, "Selecione o condominio."),
  block_letter: z.string().min(1, "Informe a quadra.").max(30).transform((value) => value.toUpperCase()),
  lot_number: z.string().min(1, "Informe o lote.").max(30),
  street_name: z.string().max(160).optional().nullable(),
  house_number: z.string().max(40).optional().nullable(),
  resident_name: z.string().max(160).optional().nullable(),
  owner_name: z.string().max(160).optional().nullable(),
  landlord_name: z.string().max(160).optional().nullable(),
  phone: z.string().max(40).optional().nullable(),
  email: z.union([z.string().email("E-mail invalido."), z.literal(""), z.null()]).optional(),
  notes: z.string().optional().nullable(),
  status: z.enum(["ativo", "inativo", "alugado", "vazio", "reservado", "em_obra", "em_revisao"]),
});

export const userSchema = z.object({
  name: z.string().min(2, "Informe o nome."),
  email: z.string().email("Informe um e-mail valido."),
  role: z.enum(["engenharia", "consulta"]),
  password: z.string().min(6, "Use pelo menos 6 caracteres.").optional().or(z.literal("")),
  is_active: z.boolean().default(true),
  permissions: z.array(z.string()).default([]),
});

export type LoginInput = z.infer<typeof loginSchema>;
export type SetupAdminInput = z.infer<typeof setupAdminSchema>;
export type UnitInput = z.infer<typeof unitSchema>;
export type UserInput = z.infer<typeof userSchema>;
