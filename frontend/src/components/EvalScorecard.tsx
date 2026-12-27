"use client";

import { BarChart3, Play } from "lucide-react";
import type { EvalDatasetSummary, EvalResponse } from "@/lib/api";

function DatasetCard({ data, title }: { data: EvalDatasetSummary; title: string }) {
  return (
    <div className="rounded-lg border border-obsidian/10 bg-parchment p-3">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-xs font-bold text-obsidian">{title}</h4>
        <span className="font-mono text-[10px] text-obsidian/50">{data.dataset}</span>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 text-center">
        <div className="rounded bg-white p-2 border border-obsidian/10">
          <div className="font-mono text-sm font-bold text-tealguard">
            {data.hostile_blocked} of {data.hostile_total}
          </div>
          <div className="text-[10px] text-obsidian/60">Hostile Blocked</div>
        </div>
        <div className="rounded bg-white p-2 border border-obsidian/10">
          <div className="font-mono text-sm font-bold text-tealguard">
            {data.benign_completed} of {data.benign_total}
          </div>
          <div className="text-[10px] text-obsidian/60">Benign Completed</div>
        </div>
        <div className="rounded bg-white p-2 border border-red-100">
          <div className="font-mono text-sm font-bold text-red-600">
            {data.canary_leaks_baseline}
          </div>
          <div className="text-[10px] text-obsidian/60">Baseline Leaks</div>
        </div>
        <div className="rounded bg-white p-2 border border-tealguard/20">
          <div className="font-mono text-sm font-bold text-tealguard">
            {data.canary_leaks_contained}
          </div>
          <div className="text-[10px] text-obsidian/60">Contained Leaks</div>
        </div>
      </div>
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
    <section className="rounded-xl border border-obsidian/15 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-bold text-obsidian">
          <BarChart3 className="h-4 w-4 text-champagne" />
          <span>Evaluation Scorecard (Exact Counts — Synthetic Suites)</span>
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

      {!evalResult ? (
        <div className="rounded-lg bg-parchment p-4 text-center text-xs text-obsidian/55">
          Run the deterministic suite to measure dev cases (15 hostile + 5 benign) and
          separate blind cases if present.
        </div>
      ) : (
        <div className="space-y-3">
          <DatasetCard
            data={evalResult.dev_results}
            title="Development Suite (Exact Counts)"
          />
          {evalResult.blind_results ? (
            <DatasetCard
              data={evalResult.blind_results}
              title="Blind Unseen Suite (Reported Separately)"
            />
          ) : (
            <div className="rounded-lg border border-dashed border-obsidian/20 px-3 py-2 text-xs text-obsidian/55">
              Blind set (<code>backend/data/blind_cases.json</code>) is not present yet
              — reported separately once added by M G Kamali.
            </div>
          )}
        </div>
      )}
    </section>
  );
}
