"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Plus } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Label, Select } from "@/components/ui/field";
import { RoleBadge } from "@/components/ui/badge";
import { ApiError, permissionsApi, usersApi } from "@/lib/api";
import { defaultPermissionsForRole, PERMISSION_DEFINITIONS } from "@/lib/permissions";
import { userSchema, type UserInput } from "@/lib/schemas";
import type { PermissionDefinition, User } from "@/lib/types";
import { formatDate } from "@/lib/utils";

export function UsersClient() {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<User | null>(null);
  const [openForm, setOpenForm] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const users = useQuery({ queryKey: ["users"], queryFn: usersApi.list });
  const permissions = useQuery({ queryKey: ["permissions"], queryFn: permissionsApi.list });

  const saveMutation = useMutation({
    mutationFn: ({ user, data }: { user?: User | null; data: UserInput }) => {
      const payload = { ...data };
      if (!payload.password) delete payload.password;
      return user ? usersApi.update(user.id, payload) : usersApi.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["users"] });
      setFormError(null);
      setOpenForm(false);
      setEditing(null);
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ user, active }: { user: User; active: boolean }) => usersApi.setActive(user.id, active),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["users"] }),
  });

  return (
    <AppShell title="Usuarios" subtitle="Gerencie acessos internos autorizados.">
      <div className="space-y-4">
        <div className="flex justify-end">
          <Button
            variant="primary"
            onClick={() => {
              setEditing(null);
              setFormError(null);
              setOpenForm(true);
            }}
          >
            <Plus className="h-4 w-4" />
            Novo usuario
          </Button>
        </div>

        {openForm && (
          <UserForm
            user={editing}
            permissions={permissions.data || PERMISSION_DEFINITIONS}
            error={formError}
            onCancel={() => {
              setOpenForm(false);
              setEditing(null);
              setFormError(null);
            }}
            onSubmit={async (data) => {
              setFormError(null);
              try {
                await saveMutation.mutateAsync({ user: editing, data });
              } catch (error) {
                setFormError(error instanceof ApiError ? error.message : "Nao foi possivel salvar o usuario.");
              }
            }}
          />
        )}

        <Card className="overflow-hidden">
          <div className="hidden grid-cols-[1.5fr_2fr_1fr_1fr_1.3fr_1.3fr_1.3fr] gap-3 bg-white/35 px-4 py-3 text-xs font-semibold uppercase tracking-[0.08em] text-muted backdrop-blur-xl md:grid">
            <span>Nome</span>
            <span>E-mail</span>
            <span>Perfil</span>
            <span>Status</span>
            <span>Ultimo login</span>
            <span>Criado em</span>
            <span>Acoes</span>
          </div>
          <div className="divide-y divide-border">
            {(users.data || []).map((user) => (
              <div
                key={user.id}
                className="liquid-motion grid gap-3 px-4 py-4 text-sm hover:bg-white/30 md:grid-cols-[1.5fr_2fr_1fr_1fr_1.3fr_1.3fr_1.3fr]"
              >
                <span className="font-semibold">{user.name}</span>
                <span className="text-muted">{user.email}</span>
                <RoleBadge role={user.role} />
                <span className={user.is_active ? "text-success" : "text-danger"}>
                  {user.is_active ? "ativo" : "bloqueado"}
                </span>
                <span className="text-muted">{formatDate(user.last_login_at)}</span>
                <span className="text-muted">{formatDate(user.created_at)}</span>
                <span className="flex flex-wrap gap-2">
                  <button
                    className="text-accent hover:underline"
                    onClick={() => {
                      setEditing(user);
                      setFormError(null);
                      setOpenForm(true);
                    }}
                  >
                    Editar
                  </button>
                  <button
                    className={user.is_active ? "text-danger hover:underline" : "text-success hover:underline"}
                    onClick={() => statusMutation.mutate({ user, active: !user.is_active })}
                  >
                    {user.is_active ? "Bloquear" : "Ativar"}
                  </button>
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </AppShell>
  );
}

function UserForm({
  user,
  permissions,
  error,
  onSubmit,
  onCancel,
}: {
  user?: User | null;
  permissions: PermissionDefinition[];
  error?: string | null;
  onSubmit: (data: UserInput) => Promise<void>;
  onCancel: () => void;
}) {
  const baseRole = user?.role === "consulta" ? "consulta" : "engenharia";
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    control,
    formState: { errors, isSubmitting },
  } = useForm<UserInput>({
    resolver: zodResolver(userSchema),
    defaultValues: {
      name: user?.name || "",
      email: user?.email || "",
      role: baseRole,
      password: "",
      is_active: user?.is_active ?? true,
      permissions: user?.permissions?.length ? user.permissions : defaultPermissionsForRole(baseRole),
    },
  });
  const roleField = register("role");
  const selectedPermissions = useWatch({ control, name: "permissions" }) || [];
  const currentRole = useWatch({ control, name: "role" }) || baseRole;

  async function submit(data: UserInput) {
    if (!user && !data.password) {
      setError("password", { message: "Informe uma senha temporaria." });
      return;
    }
    await onSubmit(data);
  }

  return (
    <Card className="p-5">
      <h2 className="text-lg font-semibold">{user ? "Editar usuario" : "Novo usuario"}</h2>
      {error && (
        <div className="mt-4 rounded-control border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
          {error}
        </div>
      )}
      <form className="mt-4 grid gap-3 md:grid-cols-2" onSubmit={handleSubmit(submit)}>
        <div>
          <Label>Nome</Label>
          <Input {...register("name")} />
          {errors.name && <p className="mt-1 text-xs text-danger">{errors.name.message}</p>}
        </div>
        <div>
          <Label>E-mail</Label>
          <Input {...register("email")} />
          {errors.email && <p className="mt-1 text-xs text-danger">{errors.email.message}</p>}
        </div>
        <div>
          <Label>{user ? "Nova senha (opcional)" : "Senha temporaria"}</Label>
          <Input type="password" {...register("password")} />
          {errors.password && <p className="mt-1 text-xs text-danger">{errors.password.message}</p>}
        </div>
        <div>
          <Label>Perfil</Label>
          <Select
            {...roleField}
            onChange={(event) => {
              roleField.onChange(event);
              setValue("permissions", defaultPermissionsForRole(event.target.value), { shouldDirty: true });
            }}
          >
            <option value="engenharia">Engenheiro</option>
            <option value="consulta">Visualizador</option>
          </Select>
        </div>
        <div className="md:col-span-2">
          <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="text-sm font-semibold">Permissoes do usuario</h3>
              <p className="text-xs text-muted">
                {selectedPermissions.length} permissoes selecionadas. O backend tambem valida cada acao.
              </p>
            </div>
            <Button
              type="button"
              onClick={() => setValue("permissions", defaultPermissionsForRole(currentRole), { shouldDirty: true })}
            >
              Restaurar sugestao
            </Button>
          </div>
          <div className="grid gap-3 lg:grid-cols-2">
            {Object.entries(groupPermissions(permissions)).map(([group, items]) => (
              <div key={group} className="glass-control p-3">
                <p className="mb-2 text-xs font-semibold uppercase text-muted">{group}</p>
                <div className="space-y-2">
                  {items.map((permission) => (
                    <label key={permission.code} className="flex items-start gap-2 rounded-control p-2 hover:bg-white/35">
                      <input
                        type="checkbox"
                        value={permission.code}
                        className="mt-1 h-4 w-4 accent-accent"
                        {...register("permissions")}
                      />
                      <span>
                        <span className="block text-sm font-medium">{permission.label}</span>
                        <span className="block text-xs text-muted">{permission.description}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="md:col-span-2 flex justify-end gap-3">
          <Button type="button" onClick={onCancel}>
            Cancelar
          </Button>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            Salvar
          </Button>
        </div>
      </form>
    </Card>
  );
}

function groupPermissions(permissions: PermissionDefinition[]) {
  return permissions.reduce<Record<string, PermissionDefinition[]>>((groups, permission) => {
    groups[permission.group] = [...(groups[permission.group] || []), permission];
    return groups;
  }, {});
}
