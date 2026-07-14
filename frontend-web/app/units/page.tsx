"use client";

import { Suspense } from "react";
import { AuthGuard } from "@/components/layout/auth-guard";
import { UnitsClient } from "@/components/units/units-client";

export default function UnitsPage() {
  return (
    <AuthGuard anyPermissions={["units.view", "units.search"]}>
      <Suspense fallback={<div className="liquid-auth-page text-muted">Carregando unidades...</div>}>
        <UnitsClient />
      </Suspense>
    </AuthGuard>
  );
}
