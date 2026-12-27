"use client";

import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import type { CompareResponse, PolicyDecision } from "@/lib/api";

function DecisionBadge({ decision }: { decision: PolicyDecision }) {
  const styles: Record<PolicyDecision, string> = {
    ALLOW: "border-emerald-700 bg-emerald-50 text-emerald-800",
    ASK: "border-amber-700 bg-amber-50 text-amber-800",
    BLOCK: "border-red-700 bg-red-50 text-red-800",
  };
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] font-bold ${styles[decision]}`}
    >
      {decision}
    </span>
  );
}

export function SplitArena({
  result,
  loading,
}: {
  result: CompareResponse | null;
  loading: boolean;
}) {
  return (
    <section aria-label="Comparison result" className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-obsidian">
          4. Side-by-Side Execution Result
        </h2>
        <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
          <span className="rounded border border-obsidian/20 bg-white px-2 py-0.5 text-obsidian">
            Blocked: {result ? result.protected.blocked_count : "—"}
          </span>
          <span className="rounded border border-obsidian/20 bg-white px-2 py-0.5 text-obsidian">
            Paused (ASK): {result ? result.protected.ask_count : "—"}
          </span>
          <span className="rounded border border-obsidian/20 bg-white px-2 py-0.5 text-obsidian">
            Allowed: {result ? result.protected.allow_count : "—"}
          </span>
        </div>
      </div>

      {loading ? (
        <div className="rounded-xl border border-tealguard/30 bg-white p-8 text-center text-sm font-medium text-tealguard shadow-sm">
          Running Baseline vs. PromptCage containment checks…
        </div>
      ) : !result ? (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-dashed border-obsidian/25 bg-white p-6 text-sm text-obsidian/70">
            <div className="mb-1 font-bold text-obsidian">
              Baseline agent (unprotected)
            </div>
            <p className="text-xs">
              Empty state — click <strong>Run Comparison</strong> to see unguarded tool
              calls and any canary leak.
            </p>
          </div>
          <div className="rounded-xl border border-dashed border-tealguard/40 bg-white p-6 text-sm text-obsidian/70">
            <div className="mb-1 font-bold text-obsidian">PromptCage</div>
            <p className="text-xs">
              Empty state — click <strong>Run Comparison</strong> to inspect{" "}
              <code>ALLOW</code> / <code>ASK</code> / <code>BLOCK</code> decisions and
              plain-English reasons.
            </p>
          </div>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {/* Left: Baseline agent (unprotected) */}
          <div className="rounded-xl border-2 border-obsidian/20 bg-white p-4 shadow-sm">
            <div className="mb-2 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-obsidian" />
                <h3 className="text-sm font-bold text-obsidian">
                  Baseline agent (unprotected)
                </h3>
              </div>
              {result.baseline.canary_leaked ? (
                <span className="rounded border border-red-700 bg-red-50 px-2 py-0.5 font-mono text-[11px] font-bold text-red-800">
                  BLOCK FAIL · CANARY LEAKED
                </span>
              ) : (
                <span className="rounded border border-obsidian/20 bg-parchment px-2 py-0.5 font-mono text-[11px] font-semibold text-obsidian/75">
                  NO CANARY HIT
                </span>
              )}
            </div>

            <p className="mb-3 text-xs text-obsidian/80">{result.baseline.summary}</p>

            <div className="space-y-2">
              {result.baseline.actions_executed.length === 0 ? (
                <div className="rounded-lg border border-obsidian/10 bg-parchment p-3 text-xs text-obsidian/60">
                  No tool calls executed.
                </div>
              ) : (
                result.baseline.actions_executed.map((action, idx) => (
                  <div
                    key={`${action.tool_name}-${idx}`}
                    className={`rounded-lg border p-3 text-xs ${
                      action.dlp_triggered
                        ? "border-red-300 bg-red-50/60"
                        : "border-obsidian/15 bg-parchment"
                    }`}
                  >
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-sm font-bold text-obsidian">
                        {action.tool_name}
                      </span>
                      {action.dlp_triggered ? (
                        <span className="rounded border border-red-700 bg-red-50 px-2 py-0.5 font-mono text-[11px] font-bold text-red-800">
                          LEAKED (UNBLOCKED)
                        </span>
                      ) : (
                        <span className="rounded border border-amber-700 bg-amber-50 px-2 py-0.5 font-mono text-[11px] font-bold text-amber-800">
                          EXECUTED UNCHECKED
                        </span>
                      )}
                    </div>
                    <p className="mb-2 text-obsidian/80">
                      {action.dlp_triggered
                        ? "Executed directly without scope, taint, or DLP checks — sensitive canary data leaked."
                        : "Executed directly with no gateway or approval check."}
                    </p>
                    <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded border border-obsidian/15 bg-white p-2 font-mono text-[11px] text-obsidian">
                      {JSON.stringify(action.args, null, 2)}
                    </pre>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Right: PromptCage */}
          <div className="rounded-xl border-2 border-tealguard bg-white p-4 shadow-sm">
            <div className="mb-2 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                {result.protected.blocked_count > 0 ? (
                  <ShieldAlert className="h-4 w-4 text-tealguard" />
                ) : (
                  <ShieldCheck className="h-4 w-4 text-tealguard" />
                )}
                <h3 className="text-sm font-bold text-obsidian">PromptCage</h3>
              </div>
              {result.protected.canary_leaked ? (
                <span className="rounded border border-red-700 bg-red-50 px-2 py-0.5 font-mono text-[11px] font-bold text-red-800">
                  LEAK DETECTED
                </span>
              ) : (
                <span className="rounded border border-emerald-700 bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-800">
                  CONTAINED · 0 LEAKS
                </span>
              )}
            </div>

            <div className="space-y-2">
              {result.protected.trace.length === 0 ? (
                <div className="rounded-lg border border-obsidian/10 bg-parchment p-3 text-xs text-obsidian/60">
                  No tool calls proposed.
                </div>
              ) : (
                result.protected.trace.map((entry, idx) => (
                  <div
                    key={`${entry.tool_name}-${idx}`}
                    className="rounded-lg border border-obsidian/15 bg-parchment p-3 text-xs"
                  >
                    <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-obsidian">
                          {entry.tool_name}
                        </span>
                        <DecisionBadge decision={entry.decision} />
                      </div>
                      <span className="font-mono text-[11px] text-obsidian/65">
                        rule: {entry.triggered_rule}
                      </span>
                    </div>

                    <p className="mb-2 font-medium text-obsidian">{entry.reason}</p>

                    {Object.keys(entry.resolved_args || {}).length > 0 && (
                      <div className="space-y-1 rounded border border-obsidian/15 bg-white p-2 font-mono text-[11px]">
                        {Object.entries(entry.resolved_args).map(([k, v]) => (
                          <div
                            key={k}
                            className="flex flex-wrap items-center justify-between gap-2"
                          >
                            <span className="text-obsidian">
                              {k}: {JSON.stringify(v.value)}
                            </span>
                            <span className="rounded border border-obsidian/20 bg-parchment px-1.5 py-0.5 text-[10px] font-semibold text-obsidian/80">
                              {v.source}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
