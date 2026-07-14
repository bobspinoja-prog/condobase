"use client";

import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { AlertCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/field";
import { ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { hasPermission } from "@/lib/permissions";
import { loginSchema, type LoginInput } from "@/lib/schemas";
import { useSetupStatus } from "@/hooks/use-setup-status";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const setup = useSetupStatus();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
    defaultValues: { remember: true },
  });

  async function onSubmit(values: LoginInput) {
    try {
      const user = await login(values.email, values.password, values.remember);
      if (hasPermission(user, "dashboard.view")) {
        router.replace("/dashboard");
      } else if (hasPermission(user, "units.view") || hasPermission(user, "units.search")) {
        router.replace("/units");
      } else {
        setError("root", { message: "Seu usuario nao possui permissoes para acessar o portal." });
      }
    } catch (error) {
      const message =
        error instanceof ApiError
          ? error.message
          : "Nao foi possivel entrar. Verifique o servidor CondoBase.";
      setError("root", { message });
    }
  }

  return (
    <main className="liquid-auth-page">
      <Card chrome className="w-full max-w-md p-7 pt-5">
        <Image src="/icons/logo-horizontal.svg" alt="CondoBase" width={190} height={56} className="mb-7 h-14 w-auto" />
        <h1 className="text-3xl font-semibold tracking-[-0.02em]">Entrar</h1>
        <p className="mt-1 text-sm text-muted">Use o mesmo acesso do CondoBase Desktop.</p>

        {errors.root?.message && (
          <div className="mt-5 flex gap-2 rounded-control border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {errors.root.message}
          </div>
        )}

        <form className="mt-6 space-y-4" onSubmit={handleSubmit(onSubmit)}>
          <div>
            <Label htmlFor="email">E-mail</Label>
            <Input id="email" autoComplete="email" {...register("email")} />
            {errors.email && <p className="mt-1 text-xs text-danger">{errors.email.message}</p>}
          </div>
          <div>
            <Label htmlFor="password">Senha</Label>
            <Input id="password" type="password" autoComplete="current-password" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-danger">{errors.password.message}</p>}
          </div>
          <label className="flex items-center gap-2 text-sm text-muted">
            <input type="checkbox" className="h-4 w-4 accent-accent" {...register("remember")} />
            Lembrar sessao neste navegador
          </label>
          <Button className="w-full" variant="primary" type="submit" disabled={isSubmitting}>
            {isSubmitting ? "Entrando..." : "Entrar"}
          </Button>
        </form>

        {setup.data && !setup.data.admin_exists && (
          <div className="mt-5 rounded-control border border-review/40 bg-review/10 p-3 text-sm text-muted">
            Ainda nao existe administrador.{" "}
            <Link className="font-semibold text-accent" href="/setup-admin">
              Cadastrar primeiro Admin
            </Link>
          </div>
        )}
      </Card>
    </main>
  );
}
