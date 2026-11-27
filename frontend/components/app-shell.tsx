"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Activity, Bell, ChevronDown, CircleGauge, FileBarChart, Fingerprint, Menu,
  Moon, Network, ScrollText, Search, Settings, Sun, TableProperties,
  Users, X, Boxes, RotateCw, SlidersHorizontal
} from "lucide-react";

const nav = [
  { section: "Operate", items: [
    { label: "Dashboard", href: "/", icon: CircleGauge },
    { label: "Repositories", href: "/repositories", icon: Network },
    { label: "Scans", href: "/scans", icon: Activity },
    { label: "Findings", href: "/findings", icon: Search },
    { label: "Remediation", href: "/remediation", icon: RotateCw },
  ]},
  { section: "Govern", items: [
    { label: "Rules", href: "/rules", icon: SlidersHorizontal },
    { label: "Alerts", href: "/alerts", icon: Bell },
    { label: "Reports", href: "/reports", icon: FileBarChart },
    { label: "Evaluation", href: "/evaluation", icon: TableProperties },
  ]},
  { section: "Admin", items: [
    { label: "Audit Log", href: "/audit-log", icon: ScrollText },
    { label: "Settings", href: "/settings", icon: Settings },
  ]},
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [dark, setDark] = useState(false);

  if (pathname === "/login") return <>{children}</>;

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.dataset.theme = next ? "dark" : "light";
  };

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-3 border-b border-border px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-white">
          <Fingerprint className="h-5 w-5" />
        </div>
        <div>
          <p className="font-bold text-text">SecureScan</p>
          <p className="text-[11px] text-text-subtle">CYBER-137</p>
        </div>
        <button type="button" className="ml-auto lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X className="h-5 w-5" /></button>
      </div>
      <nav className="flex-1 overflow-y-auto px-3 py-4" aria-label="Primary navigation">
        {nav.map((group) => (
          <div key={group.section} className="mb-5">
            <p className="mb-1 px-3 text-[11px] font-semibold uppercase tracking-widest text-text-subtle">{group.section}</p>
            {group.items.map((item) => {
              const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
              const Icon = item.icon;
              return (
                <Link key={item.href} href={item.href} aria-current={active ? "page" : undefined} onClick={() => setOpen(false)}
                  className={`mb-1 flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium ${
                    active ? "border-l-[3px] border-primary bg-primary-tint text-primary" : "text-text-muted hover:bg-surface-2"
                  }`}>
                  <Icon className="h-4 w-4" />
                  {item.label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
      <div className="border-t border-border p-3">
        <button type="button" className="flex w-full items-center gap-3 rounded-md px-3 py-2 text-left hover:bg-surface-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-accent/10 text-accent"><Users className="h-4 w-4" /></div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold">Meena Shah</p>
            <p className="text-xs text-text-muted">Team Admin</p>
          </div>
          <ChevronDown className="h-4 w-4 text-text-subtle" />
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-bg text-text">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 border-r border-border bg-surface lg:block">{sidebar}</aside>
      {open ? (
        <>
          <button className="fixed inset-0 z-40 bg-slate-950/55 lg:hidden" aria-label="Close navigation overlay" onClick={() => setOpen(false)} />
          <aside className="fixed inset-y-0 left-0 z-50 w-64 border-r border-border bg-surface lg:hidden">{sidebar}</aside>
        </>
      ) : null}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-surface px-4 lg:px-6">
          <button type="button" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu className="h-5 w-5" /></button>
          <div className="relative hidden md:block">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-subtle" />
            <input role="search" aria-label="Global search" placeholder="Search findings or fingerprint…" className="h-10 w-72 rounded-md border border-border-strong bg-surface pl-9 pr-3 text-sm" />
          </div>
          <div className="ml-auto flex items-center gap-2">
            <span className="inline-flex h-8 items-center rounded-full border border-warning/30 bg-warning/10 px-2.5 text-xs font-bold text-warning">SANDBOX</span>
            <button type="button" className="inline-flex h-10 items-center gap-2 rounded-md border border-border px-3 text-sm" aria-label="Switch team">
              <Boxes className="h-4 w-4 text-primary" /><span className="hidden sm:inline">Commerce Platform</span><ChevronDown className="h-3.5 w-3.5" />
            </button>
            <button type="button" className="relative flex h-10 w-10 items-center justify-center rounded-md hover:bg-surface-2" aria-label="3 unread alerts">
              <Bell className="h-5 w-5" /><span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-danger" />
            </button>
            <button type="button" onClick={toggleTheme} className="flex h-10 w-10 items-center justify-center rounded-md hover:bg-surface-2" aria-label="Toggle theme">
              {dark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>
        <main id="main-content" className="mx-auto max-w-[1440px] p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}
