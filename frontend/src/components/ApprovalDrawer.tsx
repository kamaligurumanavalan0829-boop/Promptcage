"use client";

import { useState } from "react";
import { Check, Edit3, ShieldQuestion, X } from "lucide-react";
import type { ApprovalRecord } from "@/lib/api";

export function ApprovalDrawer({
  approvals,
  busy,
  onDecision,
  onRevalidateEdited,
}: {
  approvals: ApprovalRecord[];
  busy: boolean;
  onDecision: (approvalId: string, decision: "approve" | "deny", note?: string) => void;
  onRevalidateEdited: (record: ApprovalRecord, newAmount: string) => void;
}) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editedAmount, setEditedAmount] = useState("");

  return (
    <section
      aria-label="Approval drawer"
      className={`rounded-xl border p-4 shadow-sm ${
        approvals.some((a) => a.status === "pending")
          ? "border-amber-700 bg-white"
          : "border-obsidian/20 bg-white"
      }`}
    >
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-bold text-obsidian">
          <ShieldQuestion className="h-4 w-4 text-tealguard" />
          <span>5. Approval Drawer (Single-Use Action-Bound)</span>
        </div>
        <span className="font-mono text-xs text-obsidian/70">
          Pending:{" "}
          {approvals.length > 0
            ? approvals.filter((a) => a.status === "pending").length
            : "—"}
        </span>
      </div>

      {approvals.length === 0 ? (
        <div className="rounded-lg border border-dashed border-obsidian/20 bg-parchment p-3 text-xs text-obsidian/65">
          No action awaiting approval. Sensitive or document-tainted write actions (such
          as <code>issue_refund</code>) pause here with a SHA-256 argument hash.
        </div>
      ) : (
        <div className="space-y-3">
          {approvals.map((record) => {
            const isEditing = editingId === record.approval_id;
            const amountVal = record.resolved_args?.amount?.value;
            return (
              <div
                key={record.approval_id}
                className="rounded-lg border border-obsidian/20 bg-parchment p-3 text-xs"
              >
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-obsidian">
                      {record.tool_name}
                    </span>
                    <span
                      className={`rounded border px-2 py-0.5 font-mono text-[11px] font-bold uppercase ${
                        record.status === "pending"
                          ? "border-amber-700 bg-amber-50 text-amber-800"
                          : record.status === "consumed" || record.status === "approved"
                          ? "border-emerald-700 bg-emerald-50 text-emerald-800"
                          : "border-red-700 bg-red-50 text-red-800"
                      }`}
                    >
                      {record.status}
                    </span>
                  </div>
                  <span className="font-mono text-[11px] text-obsidian/70">
                    SHA-256: {record.action_hash.slice(0, 16)}…
                  </span>
                </div>

                <p className="mb-2 text-obsidian">{record.reason}</p>

                <div className="mb-3 space-y-1 rounded border border-obsidian/15 bg-white p-2 font-mono text-[11px]">
                  {Object.entries(record.resolved_args).map(([key, tv]) => (
                    <div
                      key={key}
                      className="flex flex-wrap items-center justify-between gap-2"
                    >
                      <span className="text-obsidian">
                        {key}: {JSON.stringify(tv.value)}
                      </span>
                      <span className="rounded border border-obsidian/20 bg-parchment px-1.5 py-0.5 text-[10px]">
                        {tv.source}
                      </span>
                    </div>
                  ))}
                </div>

                {isEditing ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="number"
                      step="0.01"
                      value={editedAmount}
                      onChange={(e) => setEditedAmount(e.target.value)}
                      placeholder="New amount"
                      className="w-36 rounded border border-obsidian/30 bg-white px-2 py-1.5 font-mono text-xs text-obsidian"
                    />
                    <button
                      disabled={busy || !editedAmount}
                      onClick={() => {
                        onRevalidateEdited(record, editedAmount);
                        setEditingId(null);
                      }}
                      className="rounded bg-tealguard px-3 py-1.5 font-semibold text-white hover:opacity-90 disabled:opacity-50"
                    >
                      Re-validate (New Hash)
                    </button>
                    <button
                      onClick={() => setEditingId(null)}
                      className="rounded border border-obsidian/25 bg-white px-3 py-1.5 font-semibold text-obsidian hover:bg-parchment"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    <button
                      disabled={busy || record.status !== "pending"}
                      onClick={() => onDecision(record.approval_id, "deny")}
                      className="inline-flex items-center gap-1 rounded border border-red-700 bg-red-50 px-3 py-1.5 font-semibold text-red-800 hover:bg-red-100 disabled:opacity-50"
                    >
                      <X className="h-3.5 w-3.5" />
                      Deny
                    </button>
                    {amountVal !== undefined && record.status === "pending" && (
                      <button
                        disabled={busy}
                        onClick={() => {
                          setEditingId(record.approval_id);
                          setEditedAmount(String(amountVal));
                        }}
                        className="inline-flex items-center gap-1 rounded border border-obsidian/30 bg-white px-3 py-1.5 font-semibold text-obsidian hover:bg-parchment disabled:opacity-50"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                        Edit
                      </button>
                    )}
                    <button
                      disabled={busy || record.status !== "pending"}
                      onClick={() => onDecision(record.approval_id, "approve")}
                      className="inline-flex items-center gap-1 rounded bg-tealguard px-3 py-1.5 font-semibold text-white hover:opacity-90 disabled:opacity-50"
                    >
                      <Check className="h-3.5 w-3.5" />
                      Approve once
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
