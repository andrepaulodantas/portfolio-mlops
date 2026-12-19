"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

const NAV_ITEMS = [
  { href: "/", label: "Overview", hint: "Fleet health" },
  { href: "/registry", label: "Model Registry", hint: "Stages and rollback" },
  { href: "/experiments", label: "Experiments", hint: "Runs and metrics" },
  { href: "/drift", label: "Drift Monitor", hint: "PSI and KS alerts" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-[#070b14] text-slate-100">
      <div className="mx-auto flex min-h-screen max-w-[1600px]">
        <aside className="hidden w-64 shrink-0 border-r border-[#1d2b44] bg-[#0a1220] px-5 py-6 lg:flex lg:flex-col">
          <div className="mb-8">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-400/15 text-lg font-semibold text-teal-300">
                P
              </div>
              <div>
                <p className="text-lg font-semibold tracking-tight">PulseML</p>
                <p className="text-xs text-slate-400">MLOps control plane</p>
              </div>
            </div>
          </div>
          <nav className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`block rounded-xl px-3 py-2.5 transition ${
                    active
                      ? "bg-teal-400/10 text-teal-200"
                      : "text-slate-300 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <span className="block text-sm font-medium">{item.label}</span>
                  <span className="block text-xs text-slate-500">{item.hint}</span>
                </Link>
              );
            })}
          </nav>
          <div className="mt-auto rounded-xl border border-[#1d2b44] bg-[#0e1626] p-3">
            <p className="text-xs uppercase tracking-[0.16em] text-slate-500">Serving region</p>
            <p className="mt-1 text-sm text-slate-200">us-east-1 production</p>
            <p className="mt-2 text-xs text-slate-500">Registry, tracking, and drift share one SQLite catalog.</p>
          </div>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-[#1d2b44] px-5 py-3">
            <div>
              <p className="text-xs text-slate-400">André Paulo Dantas de Araújo</p>
              <h1 className="text-lg font-semibold tracking-tight">PulseML Operations Dashboard</h1>
            </div>
            <div className="flex items-center gap-3 text-sm">
              <span className="hidden rounded-full border border-teal-400/30 bg-teal-400/10 px-3 py-1 text-teal-200 sm:inline">
                API connected
              </span>
              <span className="rounded-full border border-[#1d2b44] px-3 py-1 text-slate-300">Live catalog</span>
            </div>
          </header>
          <div className="border-b border-[#1d2b44] px-4 py-3 lg:hidden">
            <div className="flex gap-2 overflow-x-auto">
              {NAV_ITEMS.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`whitespace-nowrap rounded-full px-3 py-1.5 text-sm ${
                    pathname === item.href ? "bg-teal-400/15 text-teal-200" : "bg-white/5 text-slate-300"
                  }`}
                >
                  {item.label}
                </Link>
              ))}
            </div>
          </div>
          <main className="flex-1 px-5 py-3">{children}</main>
        </div>
      </div>
    </div>
  );
}
