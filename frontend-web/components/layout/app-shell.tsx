"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Database,
  Download,
  Home,
  Import,
  LogOut,
  Settings,
  Users,
  Building2,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { hasPermission, roleLabel } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import Image from "next/image";
import { MacWindowControls } from "@/components/ui/mac-window-controls";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: Home, permission: "dashboard.view" },
  { href: "/units", label: "Unidades", icon: Building2, anyPermission: ["units.view", "units.search"] },
  { href: "/users", label: "Usuarios", icon: Users, permission: "users.manage" },
  { href: "/import", label: "Importar", icon: Import, permission: "imports.units" },
  { href: "/export", label: "Exportar", icon: Download, permission: "exports.units" },
  { href: "/settings", label: "Ajustes", icon: Settings, anyPermission: ["users.manage", "audit.view", "backup.manage"] },
];

export function AppShell({ title, subtitle, children }: { title: string; subtitle?: string; children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const visibleItems = navItems.filter((item) => {
    if (item.permission) return hasPermission(user, item.permission);
    if (item.anyPermission) return item.anyPermission.some((permission) => hasPermission(user, permission));
    return true;
  });

  return (
    <div className="liquid-shell min-h-screen text-text">
      <aside className="surface-floating fixed left-5 top-5 hidden h-[calc(100vh-40px)] w-64 p-4 md:block">
        <MacWindowControls className="mb-5 px-1 pt-1" />
        <div className="mb-7 flex items-center gap-3">
          <Image src="/icons/logo-small.svg" alt="" width={44} height={44} />
          <div>
            <p className="font-bold text-text">CondoBase</p>
            <p className="text-xs text-muted">Cloud Platform</p>
          </div>
        </div>
        <nav className="space-y-1">
          {visibleItems.map((item) => (
            <NavLink key={item.href} item={item} active={pathname.startsWith(item.href)} />
          ))}
        </nav>
        <div className="absolute bottom-4 left-4 right-4">
          <div className="glass-control mb-3 px-3 py-3">
            <p className="truncate text-sm font-semibold">{user?.name}</p>
            <p className="text-xs text-muted">{roleLabel(user?.role)}</p>
          </div>
          <Button variant="danger" className="w-full" onClick={() => logout()}>
            <LogOut className="h-4 w-4" />
            Sair
          </Button>
        </div>
      </aside>

      <main className="h-[calc(100dvh-72px)] overflow-y-auto md:h-auto md:min-h-screen md:overflow-visible md:pl-72">
        <header className="glass-topbar sticky top-0 z-20 border-b px-4 py-4 shadow-[0_12px_40px_rgba(31,45,71,0.08)] md:px-8">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-xl font-semibold tracking-[-0.01em] md:text-2xl">{title}</h1>
              {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
            </div>
            <div className="glass-control hidden items-center gap-3 px-3 py-2 md:flex">
              <Database className="h-4 w-4 text-accent" />
              <span className="text-xs text-muted">API central</span>
            </div>
          </div>
        </header>
        <div className="px-4 py-5 md:px-8">{children}</div>
      </main>

      <nav className="glass-topbar fixed bottom-0 left-0 right-0 z-30 flex min-h-[72px] items-center gap-1 overflow-x-auto border-t px-2 py-2 pb-[calc(0.5rem+env(safe-area-inset-bottom))] shadow-[0_-18px_55px_rgba(31,45,71,0.12)] md:hidden">
        {visibleItems.map((item) => {
          const Icon = item.icon;
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "liquid-motion flex min-w-[76px] flex-col items-center gap-1 rounded-control px-2 py-2 text-[11px] active:scale-[0.985]",
                active ? "bg-white/70 text-accent shadow-sm" : "text-muted hover:bg-white/45 hover:text-text",
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

function NavLink({
  item,
  active,
}: {
  item: { href: string; label: string; icon: React.ComponentType<{ className?: string }> };
  active: boolean;
}) {
  const Icon = item.icon;
  return (
    <Link
      href={item.href}
      className={cn(
        "liquid-motion flex items-center gap-3 rounded-control border px-3 py-2.5 text-sm",
        active
          ? "border-white/70 bg-white/55 text-text shadow-sm"
          : "border-transparent text-muted hover:border-white/60 hover:bg-white/35 hover:text-text",
      )}
    >
      <Icon className="h-4 w-4" />
      {item.label}
    </Link>
  );
}
