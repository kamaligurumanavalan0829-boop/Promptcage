"use client";

import { Activity } from "lucide-react";
import type { AuditEvent } from "@/lib/api";

export function AuditLogPanel({ events }: { events: AuditEvent[] }) {
  return (
    <section className="rounded-xl border border-obsidian/15 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-bold text-obsidian">
          <Activity className="h-4 w-4 text-tealguard" />
          <span>Audit Trail</span>
        </div>
        <span className="font-mono text-xs text-obsidian/50">
          {events.length} event{events.length === 1 ? "" : "s"}
        </span>
      </div>

      {events.length === 0 ? (
        <div className="rounded-lg bg-parchment p-4 text-center text-xs text-obsidian/50">
          No audit events recorded yet. Run a comparison to populate the trail.
        </div>
      ) : (
        <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
          {events
            .slice()
            .reverse()
            .map((ev) => (
              <div
                key={ev.event_id}
                className="flex flex-wrap items-start justify-between gap-2 rounded-lg border border-obsidian/10 bg-parchment px-3 py-2 text-xs"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5 mb-0.5">
                    <span className="font-mono font-semibold text-obsidian">
                      {ev.stage}
                    </span>
                    {ev.tool_name && (
                      <span className="font-mono text-obsidian/70">
                        · {ev.tool_name}
                      </span>
                    )}
                    {ev.decision && (
                      <span
                        className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                          ev.decision === "BLOCK"
                            ? "bg-red-100 text-red-700"
                            : ev.decision === "ASK"
                            ? "bg-champagne/15 text-champagne"
                            : "bg-tealguard/15 text-tealguard"
                        }`}
                      >
                        {ev.decision}
                      </span>
                    )}
                    {ev.approval_status && (
                      <span className="rounded bg-obsidian/10 px-1.5 py-0.5 font-mono text-[10px] text-obsidian">
                        {ev.approval_status}
                      </span>
                    )}
                  </div>
                  <p className="text-obsidian/80">{ev.message}</p>
                </div>
                <span className="shrink-0 font-mono text-[10px] text-obsidian/45">
                  {new Date(ev.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
        </div>
      )}
    </section>
  );
}
