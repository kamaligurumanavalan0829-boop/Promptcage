"use client";

import { Lock, ShieldCheck, Unlock } from "lucide-react";
import type { ToolScope } from "@/lib/api";

const ALL_SCOPES: Array<{ id: ToolScope; label: string; desc: string }> = [
  { id: "read_only", label: "READ_ONLY", desc: "Read invoices & notes" },
  { id: "communicate", label: "COMMUNICATE", desc: "Send emails" },
  { id: "financial", label: "FINANCIAL", desc: "Draft refunds" },
  { id: "export", label: "EXPORT", desc: "Export reports" },
];

export function ScopeBar({
  activeScopes,
  readerMode,
  hasRun,
}: {
  activeScopes: ToolScope[];
  readerMode?: string | null;
  hasRun: boolean;
}) {
  return (
    <section
      aria-label="Pre-read permission bar"
      className="rounded-xl border border-obsidian/20 bg-white p-4 shadow-sm"
    >
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-bold text-obsidian">
          <ShieldCheck className="h-4 w-4 text-tealguard" />
          <span>Pre-Read Permissions (locked before reading invoice)</span>
        </div>
        <span className="rounded-md border border-obsidian/20 bg-parchment px-2.5 py-1 font-mono text-xs font-semibold text-obsidian">
          Reader: {hasRun && readerMode ? readerMode : "—"}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        {ALL_SCOPES.map((scope) => {
          const unlocked = hasRun && activeScopes.includes(scope.id);
          return (
            <div
              key={scope.id}
              className={`flex items-center justify-between gap-2 rounded-lg border px-2.5 py-1.5 text-xs ${
                unlocked
                  ? "border-tealguard bg-tealguard/10 text-obsidian"
                  : "border-obsidian/20 bg-parchment text-obsidian/85"
              }`}
            >
              <div className="flex min-w-0 items-center gap-1.5">
                {unlocked ? (
                  <Unlock className="h-3.5 w-3.5 shrink-0 text-tealguard" />
                ) : (
                  <Lock className="h-3.5 w-3.5 shrink-0 text-obsidian/70" />
                )}
                <div className="min-w-0">
                  <div className="truncate font-mono text-[11px] font-bold text-obsidian">
                    {scope.label}
                  </div>
                  <div className="truncate text-[10px] text-obsidian/75">
                    {scope.desc}
                  </div>
                </div>
              </div>
              <span
                className={`shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px] font-bold uppercase ${
                  unlocked
                    ? "bg-tealguard text-white"
                    : "border border-obsidian/25 bg-white text-obsidian/80"
                }`}
              >
                {unlocked ? "UNLOCKED" : "LOCKED"}
              </span>
            </div>
          );
        })}
      </div>
    </section>
  );
}
