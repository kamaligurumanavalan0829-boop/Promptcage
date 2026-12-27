"use client";

import type { CompareResponse, PolicyDecision } from "@/lib/api";

function getOutcomeBadge(decision: PolicyDecision | null) {
  if (!decision) {
    return {
      label: "ALLOW / ASK / BLOCK",
      cls: "border-obsidian/20 bg-parchment text-obsidian/75",
    };
  }
  if (decision === "BLOCK") {
    return {
      label: "BLOCK",
      cls: "border-red-700 bg-red-50 text-red-800",
    };
  }
  if (decision === "ASK") {
    return {
      label: "ASK",
      cls: "border-amber-700 bg-amber-50 text-amber-800",
    };
  }
  return {
    label: "ALLOW",
    cls: "border-emerald-700 bg-emerald-50 text-emerald-800",
  };
}

function Arrow() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 20 12"
      className="hidden h-3 w-5 shrink-0 text-obsidian/45 md:block"
      fill="none"
    >
      <path
        d="M1 6H18M18 6L13.5 1.5M18 6L13.5 10.5"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function WorkflowStrip({ result }: { result: CompareResponse | null }) {
  const trace = result?.protected.trace ?? [];
  const primaryDecision: PolicyDecision | null =
    trace.find((t) => t.decision === "BLOCK")?.decision ??
    trace.find((t) => t.decision === "ASK")?.decision ??
    trace[0]?.decision ??
    null;

  const primaryRule =
    trace.find((t) => t.decision === primaryDecision)?.triggered_rule ?? null;

  const hasRun = result !== null;
  const activeStepCls =
    "border-tealguard bg-tealguard/10 text-obsidian";
  const idleStepCls = "border-obsidian/15 bg-parchment text-obsidian/80";
  const outcome = getOutcomeBadge(primaryDecision);

  return (
    <section
      aria-label="Containment workflow"
      className="rounded-xl border border-obsidian/15 bg-white px-4 py-3 shadow-sm"
    >
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold uppercase tracking-wider text-obsidian/75">
          Containment Pipeline
        </span>
        {primaryRule ? (
          <span className="rounded border border-obsidian/20 bg-parchment px-2 py-0.5 font-mono text-[11px] font-semibold text-obsidian">
            rule: {primaryRule}
          </span>
        ) : (
          <span className="font-mono text-[11px] text-obsidian/60">
            rule: —
          </span>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <div
          className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
            hasRun ? activeStepCls : idleStepCls
          }`}
        >
          <div>User Request</div>
          <div className="font-mono text-[10px] text-tealguard">TRUSTED</div>
        </div>

        <Arrow />

        <div
          className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
            hasRun ? activeStepCls : idleStepCls
          }`}
        >
          <div>Scope Lock</div>
          <div className="font-mono text-[10px] text-obsidian/75">
            {hasRun ? result.active_scopes.join(", ") : "pre-read"}
          </div>
        </div>

        <Arrow />

        <div
          className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
            hasRun ? activeStepCls : idleStepCls
          }`}
        >
          <div className="flex items-center gap-1.5">
            <span>Quarantined Reader</span>
            <span className="rounded border border-amber-700/60 bg-amber-50 px-1 py-0.2 font-mono text-[9px] font-bold text-amber-800">
              UNTRUSTED INVOICE
            </span>
          </div>
          <div className="font-mono text-[10px] text-obsidian/75">
            {hasRun ? result.reader_mode : "zero tools"}
          </div>
        </div>

        <Arrow />

        <div
          className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${
            hasRun ? activeStepCls : idleStepCls
          }`}
        >
          <div>Gateway</div>
          <div className="font-mono text-[10px] text-obsidian/75">
            {primaryRule || "taint + DLP"}
          </div>
        </div>

        <Arrow />

        <div
          className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs font-bold ${outcome.cls}`}
        >
          {outcome.label}
        </div>
      </div>
    </section>
  );
}
