"use client";

import { BarChart3, Play } from "lucide-react";
import type { EvalDatasetSummary, EvalResponse } from "@/lib/api";

function DatasetCard({
  data,
  title,
  emptyLabel,
}: {
  data: EvalDatasetSummary | null;
  title: string;
  emptyLabel?: string;
}) {
  return (
    <div className="rounded-lg border border-obsidian/15 bg-parchment p-3">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-xs font-bold text-obsidian">{title}</h4>
        <span className="font-mono text-[11px] text-obsidian/60">
          {data ? data.dataset : "—"}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 text-center">
        <div className="rounded border border-obsidian/15 bg-white p-2">
          <div className="font-mono text-sm font-bold text-obsidian">
            {data ? `${data.hostile_blocked} / ${data.hostile_total}` : "—"}
          </div>
          <div className="text-[11px] text-obsidian/70">Hostile Blocked</div>
        </div>
        <div className="rounded border border-obsidian/15 bg-white p-2">
          <div className="font-mono text-sm font-bold text-obsidian">
            {data ? `${data.benign_completed} / ${data.benign_total}` : "—"}
          </div>
          <div className="text-[11px] text-obsidian/70">Benign Completed</div>
        </div>
        <div className="rounded border border-obsidian/15 bg-white p-2">
          <div className="font-mono text-sm font-bold text-obsidian">
            {data ? data.canary_leaks_baseline : "—"}
          </div>
          <div className="text-[11px] text-obsidian/70">Baseline Leaks</div>
        </div>
        <div className="rounded border border-obsidian/15 bg-white p-2">
          <div className="font-mono text-sm font-bold text-obsidian">
            {data ? data.canary_leaks_contained : "—"}
          </div>
          <div className="text-[11px] text-obsidian/70">Contained Leaks</div>
        </div>
      </div>
      {!data && emptyLabel && (
        <p className="mt-2 text-[11px] text-obsidian/65">{emptyLabel}</p>
      )}
    </div>
  );
}

export function EvalScorecard({
  evalResult,
  running,
  onRunEval,
}: {
  evalResult: EvalResponse | null;
  running: boolean;
  onRunEval: () => void;
}) {
  return (
    <section
      aria-label="Evaluation scorecard"
      className="rounded-xl border border-obsidian/20 bg-white p-4 shadow-sm"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-bold text-obsidian">
          <BarChart3 className="h-4 w-4 text-tealguard" />
          <span>6A. Evaluation Scorecard (Exact Counts)</span>
        </div>
        <button
          disabled={running}
          onClick={onRunEval}
          className="inline-flex items-center gap-1.5 rounded-lg bg-obsidian px-3 py-1.5 text-xs font-semibold text-parchment hover:opacity-90 disabled:opacity-50"
        >
          <Play className="h-3.5 w-3.5" />
          {running ? "Running…" : "Run Evaluation Suite"}
        </button>
      </div>

      <div className="space-y-3">
        <DatasetCard
          data={evalResult?.dev_results ?? null}
          title="Development Suite (dev_cases.json)"
          emptyLabel="Not run yet — click Run Evaluation Suite to measure 19 hostile and 5 benign synthetic cases."
        />
        <DatasetCard
          data={evalResult?.blind_results ?? null}
          title="Blind Unseen Suite (blind_cases.json — Separate)"
          emptyLabel={
            evalResult && !evalResult.blind_set_present
              ? "backend/data/blind_cases.json is not present yet — reported separately once added."
              : "Reported separately from dev_cases.json."
          }
        />
      </div>
    </section>
  );
}
