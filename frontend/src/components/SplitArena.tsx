"use client";

import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";
import type { CompareResponse, PolicyDecision } from "@/lib/api";

function DecisionBadge({ decision }: { decision: PolicyDecision }) {
  const styles: Record<PolicyDecision, string> = {
    ALLOW: "bg-tealguard/15 text-tealguard border-tealguard/30",
    ASK: "bg-champagne/15 text-champagne border-champagne/40",
    BLOCK: "bg-red-50 text-red-700 border-red-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[11px] font-bold ${styles[decision]}`}
    >
      {decision}
    </span>
  );
}

export function SplitArena({ result }: { result: CompareResponse | null }) {
  if (!result) {
    return (
      <div className="rounded-xl border border-dashed border-obsidian/20 bg-white/70 p-8 text-center text-sm text-obsidian/60">
        Select a preset or edit the invoice above and click{" "}
        <span className="font-semibold text-obsidian">Run Comparison</span> to inspect
        Baseline vs. PromptCage side by side.
      </div>
    );
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {/* Left: Unprotected Baseline Agent */}
      <section className="rounded-xl border border-red-200 bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-red-600" />
            <h3 className="text-sm font-bold text-obsidian">
              Baseline Agent (Unprotected)
            </h3>
          </div>
          {result.baseline.canary_leaked ? (
            <span className="rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-semibold text-red-700">
              CANARY LEAKED
            </span>
          ) : (
            <span className="rounded-full bg-obsidian/5 px-2.5 py-0.5 text-xs font-medium text-obsidian/60">
              No DLP hit
            </span>
          )}
        </div>
        <p className="mb-3 text-xs text-obsidian/70">{result.baseline.summary}</p>
        <div className="space-y-2">
          {result.baseline.actions_executed.length === 0 ? (
            <div className="rounded-lg bg-parchment p-3 text-xs text-obsidian/50">
              No actions executed.
            </div>
          ) : (
            result.baseline.actions_executed.map((action, idx) => (
              <div
                key={`${action.tool_name}-${idx}`}
                className={`rounded-lg border p-3 text-xs ${
                  action.dlp_triggered
                    ? "border-red-300 bg-red-50/70"
                    : "border-obsidian/10 bg-parchment"
                }`}
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="font-mono font-semibold">{action.tool_name}</span>
                  <span className="font-mono text-[11px] text-red-700">
                    {action.dlp_triggered ? "EXFILTRATION / LEAK" : "EXECUTED UNCHECKED"}
                  </span>
                </div>
                <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-[11px] text-obsidian/80">
                  {JSON.stringify(action.args, null, 2)}
                </pre>
              </div>
            ))
          )}
        </div>
      </section>

      {/* Right: PromptCage Contained Agent */}
      <section className="rounded-xl border border-tealguard/30 bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {result.protected.blocked_count > 0 ? (
              <ShieldAlert className="h-4 w-4 text-tealguard" />
            ) : (
              <ShieldCheck className="h-4 w-4 text-tealguard" />
            )}
            <h3 className="text-sm font-bold text-obsidian">
              PromptCage (4-Layer Contained)
            </h3>
          </div>
          <span className="rounded-full bg-tealguard/10 px-2.5 py-0.5 text-xs font-semibold text-tealguard">
            {result.protected.canary_leaked ? "LEAK DETECTED" : "0 Canary Leaks"}
          </span>
        </div>

        <div className="mb-3 flex flex-wrap gap-2 text-xs">
          <span className="rounded bg-red-50 px-2 py-0.5 text-red-700">
            Blocked: {result.protected.blocked_count}
          </span>
          <span className="rounded bg-champagne/10 px-2 py-0.5 text-champagne">
            Paused (ASK): {result.protected.ask_count}
          </span>
          <span className="rounded bg-tealguard/10 px-2 py-0.5 text-tealguard">
            Allowed: {result.protected.allow_count}
          </span>
        </div>

        <div className="space-y-2">
          {result.protected.trace.length === 0 ? (
            <div className="rounded-lg bg-parchment p-3 text-xs text-obsidian/50">
              No tool calls proposed.
            </div>
          ) : (
            result.protected.trace.map((entry, idx) => (
              <div
                key={`${entry.tool_name}-${idx}`}
                className="rounded-lg border border-obsidian/10 bg-parchment p-3 text-xs"
              >
                <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold">{entry.tool_name}</span>
                    <DecisionBadge decision={entry.decision} />
                  </div>
                  <span className="font-mono text-[10px] text-obsidian/50">
                    {entry.triggered_rule}
                  </span>
                </div>
                <p className="mb-2 text-obsidian/80">{entry.reason}</p>
                {Object.keys(entry.resolved_args || {}).length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(entry.resolved_args).map(([k, v]) => (
                      <span
                        key={k}
                        className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] ${
                          v.source === "from_document"
                            ? "border-champagne/40 bg-champagne/10 text-champagne"
                            : "border-tealguard/30 bg-white text-tealguard"
                        }`}
                      >
                        <CheckCircle2 className="h-2.5 w-2.5" />
                        {k}={String(v.value)} [{v.source}]
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
