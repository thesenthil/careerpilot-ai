"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ChevronLeft,
  ChevronRight,
  LogOut,
  Menu,
  Sparkles,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { useAuth } from "@/components/providers/auth-provider";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { authApi } from "@/lib/api/auth";
import type { HealthStatus } from "@/lib/api/types";
import { ACCOUNT_NAV, MODULE_NAV, WORKSPACE_NAV, type NavItem } from "@/lib/navigation";
import { cn } from "@/lib/utils";

function NavSection({
  title,
  items,
  pathname,
  collapsed,
  onNavigate,
}: {
  title: string;
  items: NavItem[];
  pathname: string;
  collapsed: boolean;
  onNavigate?: () => void;
}) {
  return (
    <div className="space-y-1">
      {!collapsed && (
        <p className="px-3 pb-1 text-[11px] font-semibold tracking-wider text-zinc-400 uppercase dark:text-zinc-500">
          {title}
        </p>
      )}
      {items.map((item) => {
        const Icon = item.icon;
        const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            title={collapsed ? item.label : undefined}
            className={cn(
              "group flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              active
                ? "bg-gradient-to-r from-violet-600/15 to-blue-600/10 text-violet-700 dark:text-violet-300"
                : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-white/5 dark:hover:text-zinc-100"
            )}
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <Icon
                className={cn(
                  "h-4 w-4 shrink-0",
                  active
                    ? "text-violet-600 dark:text-violet-400"
                    : "text-zinc-400 group-hover:text-zinc-700 dark:group-hover:text-zinc-200"
                )}
              />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </span>
            {!collapsed && (
              <span
                className={cn(
                  "ml-2 shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium",
                  item.phase === "Live"
                    ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                    : "bg-zinc-200/70 text-zinc-600 dark:bg-white/10 dark:text-zinc-400"
                )}
              >
                {item.phase}
              </span>
            )}
          </Link>
        );
      })}
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const [health, setHealth] = useState<HealthStatus | null>(null);

  useEffect(() => {
    if (!loading && !user && !loggingOut) {
      router.replace("/login");
    }
  }, [loading, user, loggingOut, router]);

  useEffect(() => {
    let active = true;
    authApi
      .health()
      .then((res) => {
        if (active) setHealth(res);
      })
      .catch(() => {
        if (active) setHealth(null);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center p-8">
        <div className="w-full max-w-md space-y-4">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-24 w-full" />
        </div>
      </div>
    );
  }

  const sidebarContent = (isMobile = false) => (
    <div className="flex h-full flex-col justify-between">
      <div className="space-y-5 overflow-y-auto p-3">
        <div className="flex items-center justify-between px-1">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-violet-600 to-blue-600 text-white shadow-sm">
              <Sparkles className="h-4 w-4" />
            </span>
            {(!collapsed || isMobile) && (
              <div className="leading-tight">
                <p className="text-sm font-bold tracking-tight">CareerPilot AI</p>
                <p className="text-[11px] text-zinc-500 dark:text-zinc-400">Readiness OS</p>
              </div>
            )}
          </Link>
          {isMobile ? (
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="rounded-lg p-1.5 text-zinc-400 hover:bg-white/10"
              aria-label="Close navigation menu"
            >
              <X className="h-5 w-5" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setCollapsed((v) => !v)}
              className="rounded-lg p-1.5 text-zinc-400 hover:bg-zinc-100 dark:hover:bg-white/5"
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {collapsed ? (
                <ChevronRight className="h-4 w-4" />
              ) : (
                <ChevronLeft className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        <NavSection
          title="Workspace"
          items={WORKSPACE_NAV}
          pathname={pathname}
          collapsed={collapsed && !isMobile}
          onNavigate={() => setMobileOpen(false)}
        />
        <NavSection
          title="Core Modules"
          items={MODULE_NAV}
          pathname={pathname}
          collapsed={collapsed && !isMobile}
          onNavigate={() => setMobileOpen(false)}
        />
        <NavSection
          title="System"
          items={ACCOUNT_NAV}
          pathname={pathname}
          collapsed={collapsed && !isMobile}
          onNavigate={() => setMobileOpen(false)}
        />
      </div>

      <div className="border-t border-zinc-200/80 p-3 dark:border-white/10">
        {(!collapsed || isMobile) && (
          <div className="mb-2.5 rounded-lg bg-zinc-100/80 px-3 py-2 dark:bg-white/5">
            <p className="truncate text-xs font-semibold">{user.full_name}</p>
            <p className="truncate text-[11px] text-zinc-500 dark:text-zinc-400">
              {user.email}
            </p>
          </div>
        )}
        <Button
          variant="ghost"
          size="sm"
          disabled={loggingOut}
          className="w-full justify-start text-zinc-500 hover:text-rose-500"
          onClick={async () => {
            setLoggingOut(true);
            try {
              await logout();
              router.replace("/login");
            } finally {
              setLoggingOut(false);
            }
          }}
        >
          <LogOut className="h-4 w-4" />
          {(!collapsed || isMobile) && <span>{loggingOut ? "Signing out..." : "Sign out"}</span>}
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden shrink-0 border-r border-zinc-200/80 bg-white transition-all duration-200 md:block dark:border-white/10 dark:bg-[#0d0d12]",
          collapsed ? "w-[72px]" : "w-[272px]"
        )}
      >
        <div className="sticky top-0 h-screen">{sidebarContent(false)}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-72 bg-white dark:bg-[#0d0d12]">
            {sidebarContent(true)}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-zinc-200/80 bg-white/80 px-4 backdrop-blur-md md:px-6 dark:border-white/10 dark:bg-[#09090b]/80">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-1.5 text-zinc-500 hover:bg-zinc-100 md:hidden dark:hover:bg-white/5"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Badge tone="violet">Phase 3 · Jobs, Copilot &amp; Tracker</Badge>
            <span className="hidden text-xs text-zinc-500 sm:inline dark:text-zinc-400">
              Persona: <strong className="capitalize text-zinc-800 dark:text-zinc-200">{user.persona}</strong>
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            {health ? (
              <Badge tone={health.database === "connected" ? "emerald" : "amber"}>
                <span className="h-1.5 w-1.5 rounded-full bg-current" />
                API {health.database === "connected" ? "Connected" : "Degraded"}
              </Badge>
            ) : (
              <Badge tone="amber">API Offline</Badge>
            )}
            <ThemeToggle />
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
