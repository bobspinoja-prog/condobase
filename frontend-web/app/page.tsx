"use client";

import Link from "next/link";
import Image from "next/image";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/auth";
import { hasPermission } from "@/lib/permissions";
import { useSetupStatus } from "@/hooks/use-setup-status";

export default function HomePage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const setup = useSetupStatus();

  useEffect(() => {
    if (!loading && user) {
      router.replace(hasPermission(user, "dashboard.view") ? "/dashboard" : "/units");
    }
  }, [loading, user, router]);

  if (loading || setup.isLoading) {
    return <div className="liquid-auth-page text-muted">Inicializando CondoBase...</div>;
  }

  return (
    <main className="liquid-auth-page">
      <Card chrome className="w-full max-w-xl p-8 pt-5">
        <Image src="/icons/logo-horizontal.svg" alt="CondoBase" width={216} height={64} className="mb-8 h-16 w-auto" />
        <h1 className="text-3xl font-semibold tracking-[-0.02em]">CondoBase Cloud</h1>
        <p className="mt-2 text-sm text-muted">
          Acesse a plataforma web e PWA conectada ao mesmo backend do Desktop.
        </p>
        {setup.isError && (
          <div className="mt-5 rounded-control border border-danger/40 bg-danger/10 p-3 text-sm text-danger">
            Nao foi possivel conectar ao servidor CondoBase. Verifique a URL da API.
          </div>
        )}
        <div className="mt-7 flex flex-col gap-3 sm:flex-row">
          <Button asChild className="flex-1" variant="primary">
            <Link href="/login">Entrar</Link>
          </Button>
          {setup.data && !setup.data.admin_exists && (
            <Button asChild className="flex-1">
              <Link href="/setup-admin">Cadastrar Administrador</Link>
            </Button>
          )}
        </div>
      </Card>
    </main>
  );
}
