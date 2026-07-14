"use client";

import { useRouter } from "next/navigation";
import Image from "next/image";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/field";
import { ApiError, setupApi } from "@/lib/api";
import { setupAdminSchema, type SetupAdminInput } from "@/lib/schemas";
import { useSetupStatus } from "@/hooks/use-setup-status";

export default function SetupAdminPage() {
  const router = useRouter();
  const setup = useSetupStatus();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<SetupAdminInput>({
    resolver: zodResolver(setupAdminSchema),
    defaultValues: {
      name: "Administrador CondoBase",
      email: "admin@condobase.local",
      organization_name: "Organizacao principal",
    },
  });

  async function onSubmit(values: SetupAdminInput) {
    try {
      await setupApi.createAdmin(values);
      router.replace("/login");
    } catch (error) {
      const message = error instanceof ApiError ? error.message : "Nao foi possivel criar o administrador.";
      setError("root", { message });
    }
  }

  useEffect(() => {
    if (setup.data?.admin_exists) router.replace("/login");
  }, [setup.data?.admin_exists, router]);

  return (
    <main className="liquid-auth-page">
      <Card chrome className="w-full max-w-lg p-7 pt-5">
        <Image src="/icons/logo-horizontal.svg" alt="CondoBase" width={190} height={56} className="mb-7 h-14 w-auto" />
        <h1 className="text-3xl font-semibold tracking-[-0.02em]">Primeiro administrador</h1>
        <p className="mt-1 text-sm text-muted">Este cadastro fica bloqueado depois da primeira criacao.</p>

        {errors.root?.message && (
          <div className="mt-5 rounded-control border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
            {errors.root.message}
          </div>
        )}

        <form className="mt-6 grid gap-4" onSubmit={handleSubmit(onSubmit)}>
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
            <Label>Senha temporaria</Label>
            <Input type="password" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-danger">{errors.password.message}</p>}
          </div>
          <div>
            <Label>Organizacao</Label>
            <Input {...register("organization_name")} />
            {errors.organization_name && (
              <p className="mt-1 text-xs text-danger">{errors.organization_name.message}</p>
            )}
          </div>
          <Button type="submit" variant="primary" disabled={isSubmitting}>
            {isSubmitting ? "Criando..." : "Cadastrar administrador"}
          </Button>
        </form>
      </Card>
    </main>
  );
}
