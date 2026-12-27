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
}: {
  activeScopes: ToolScope[];
  readerMode?: string | null;
}) {
  return (
    <div className="rounded-xl border border-obsidian/15 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-obsidian">
          <ShieldCheck className="h-4 w-4 text-tealguard" />
          <span>Layer 1 — Pre-Read Scopes (locked before reading document)</span>
        </div>
        {readerMode && (
          <span className="rounded-full border border-champagne/40 bg-champagne/10 px-2.5 py-0.5 text-xs font-medium text-champagne">
            Reader: {readerMode}
          </span>
        )}
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {ALL_SCOPES.map((scope) => {
          const active = activeScopes.includes(scope.id);
          return (
            <div
              key={scope.id}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs transition ${
                active
                  ? "border-tealguard bg-tealguard/10 text-tealguard"
                  : "border-obsidian/10 bg-parchment text-obsidian/45"
              }`}
            >
              {active ? (
                <Unlock className="h-3.5 w-3.5 shrink-0" />
              ) : (
                <Lock className="h-3.5 w-3.5 shrink-0" />
              )}
              <div className="min-w-0">
                <div className="font-mono font-semibold truncate">{scope.label}</div>
                <div className="truncate opacity-80">{scope.desc}</div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
