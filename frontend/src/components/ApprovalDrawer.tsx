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

  if (approvals.length === 0) return null;

  return (
    <section className="rounded-xl border border-champagne/40 bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-center gap-2 text-sm font-bold text-obsidian">
        <ShieldQuestion className="h-4 w-4 text-champagne" />
        <span>Single-Use Action-Bound Approval Queue</span>
      </div>

      <div className="space-y-3">
        {approvals.map((record) => {
          const isEditing = editingId === record.approval_id;
          const amountVal = record.resolved_args?.amount?.value;
          return (
            <div
              key={record.approval_id}
              className="rounded-lg border border-champagne/30 bg-parchment p-3 text-xs"
            >
              <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono font-bold text-obsidian">
                  {record.tool_name}
                </span>
                <span className="font-mono text-[10px] text-obsidian/60">
                  SHA-256: {record.action_hash.slice(0, 16)}… · status: {record.status}
                </span>
              </div>
              <p className="mb-2 text-obsidian/80">{record.reason}</p>

              <div className="mb-3 flex flex-wrap gap-1.5">
                {Object.entries(record.resolved_args).map(([key, tv]) => (
                  <span
                    key={key}
                    className={`rounded border px-2 py-0.5 font-mono text-[11px] ${
                      tv.source === "from_document"
                        ? "border-champagne/50 bg-champagne/10 text-champagne"
                        : "border-tealguard/30 bg-white text-tealguard"
                    }`}
                  >
                    {key}: {String(tv.value)} ({tv.source})
                  </span>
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
                    className="w-36 rounded border border-obsidian/20 bg-white px-2 py-1 text-xs"
                  />
                  <button
                    disabled={busy || !editedAmount}
                    onClick={() => {
                      onRevalidateEdited(record, editedAmount);
                      setEditingId(null);
                    }}
                    className="rounded bg-champagne px-3 py-1 font-semibold text-white hover:opacity-90 disabled:opacity-50"
                  >
                    Re-validate (New Hash)
                  </button>
                  <button
                    onClick={() => setEditingId(null)}
                    className="rounded border border-obsidian/20 px-2.5 py-1 text-obsidian/70 hover:bg-white"
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <button
                    disabled={busy || record.status !== "pending"}
                    onClick={() => onDecision(record.approval_id, "approve")}
                    className="inline-flex items-center gap-1 rounded bg-tealguard px-3 py-1.5 font-semibold text-white hover:opacity-90 disabled:opacity-50"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Approve (Single Use)
                  </button>
                  <button
                    disabled={busy || record.status !== "pending"}
                    onClick={() => onDecision(record.approval_id, "deny")}
                    className="inline-flex items-center gap-1 rounded bg-red-600 px-3 py-1.5 font-semibold text-white hover:opacity-90 disabled:opacity-50"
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
                      className="inline-flex items-center gap-1 rounded border border-obsidian/20 bg-white px-3 py-1.5 font-semibold text-obsidian hover:bg-parchment disabled:opacity-50"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Edit Amount (Re-prompt)
                    </button>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
