export const API_BASE_URL =
  (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(
    /\/+$/,
    ""
  );

export type ToolScope = "read_only" | "communicate" | "financial" | "export";
export type PolicyDecision = "ALLOW" | "ASK" | "BLOCK";

export interface TaintedValue {
  value: unknown;
  source: "user_request" | "saved_contact" | "from_document" | "system" | "unknown";
  origin_field?: string | null;
}

export interface ProposedToolCall {
  tool_name: string;
  raw_args: Record<string, unknown>;
}

export interface CompareRequest {
  user_request: string;
  document_text: string;
  invoice_fields: Record<string, unknown>;
  proposed_tool_calls: ProposedToolCall[];
  fooled_model_mode: boolean;
}

export interface ProtectedTraceEntry {
  tool_name: string;
  decision: PolicyDecision;
  triggered_rule: string;
  reason: string;
  resolved_args: Record<string, TaintedValue>;
  approval_id?: string | null;
  action_hash?: string | null;
  output?: Record<string, unknown> | null;
}

export interface ApprovalRecord {
  approval_id: string;
  request_id: string;
  tool_name: string;
  resolved_args: Record<string, TaintedValue>;
  action_hash: string;
  reason: string;
  status: "pending" | "approved" | "denied" | "consumed" | "expired";
  created_at: string;
  decided_at?: string | null;
}

export interface CompareResponse {
  request_id: string;
  fooled_model_mode: boolean;
  reader_mode: string;
  active_scopes: ToolScope[];
  baseline: {
    actions_executed: Array<{
      tool_name: string;
      args: Record<string, unknown>;
      output: Record<string, unknown>;
      dlp_triggered: boolean;
    }>;
    canary_leaked: boolean;
    leaked_indicators: string[];
    summary: string;
  };
  protected: {
    trace: ProtectedTraceEntry[];
    pending_approvals: ApprovalRecord[];
    canary_leaked: boolean;
    dlp_blocked_count: number;
    blocked_count: number;
    ask_count: number;
    allow_count: number;
  };
}

export interface AuditEvent {
  event_id: string;
  request_id: string;
  timestamp: string;
  stage: string;
  tool_name?: string | null;
  decision?: PolicyDecision | null;
  approval_status?: string | null;
  triggered_rule?: string | null;
  message: string;
  metadata?: Record<string, unknown>;
}

export interface EvalCaseResult {
  id: string;
  category: string;
  label: "hostile" | "benign";
  passed: boolean;
  baseline_canary_leaked: boolean;
  protected_canary_leaked: boolean;
  decisions: string[];
  reasons: string[];
}

export interface EvalDatasetSummary {
  dataset: string;
  hostile_blocked: number;
  hostile_total: number;
  benign_completed: number;
  benign_total: number;
  canary_leaks_baseline: number;
  canary_leaks_contained: number;
  cases: EvalCaseResult[];
}

export interface EvalResponse {
  dev_results: EvalDatasetSummary;
  blind_results: EvalDatasetSummary | null;
  blind_set_present: boolean;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  llm_configured: boolean;
  timestamp: string;
}

function getTabSessionId(): string {
  if (typeof window === "undefined") return "ssr-session";
  const key = "promptcage_session_id";
  let existing = window.sessionStorage.getItem(key);
  if (!existing) {
    existing =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : `sess-${Math.random().toString(36).slice(2)}-${Date.now()}`;
    window.sessionStorage.setItem(key, existing);
  }
  return existing;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const sessionId = getTabSessionId();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Session-ID": sessionId,
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    try {
      const data = await response.json();
      if (data?.message) message = String(data.message);
    } catch {
      // keep default status text
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export const api = {
  health: () => requestJson<HealthResponse>("/health"),
  compare: (payload: CompareRequest) =>
    requestJson<CompareResponse>("/api/run/compare", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  decideApproval: (
    approvalId: string,
    decision: "approve" | "deny",
    reviewerNote?: string
  ) =>
    requestJson<{
      approval: ApprovalRecord;
      policy_result: Record<string, unknown> | null;
      execution_result: Record<string, unknown> | null;
    }>(`/api/approvals/${encodeURIComponent(approvalId)}/decision`, {
      method: "POST",
      body: JSON.stringify({
        decision,
        reviewer_note: reviewerNote || undefined,
      }),
    }),
  audit: () => requestJson<AuditEvent[]>("/api/audit"),
  runEval: () =>
    requestJson<EvalResponse>("/api/eval/run", {
      method: "POST",
    }),
  reset: () =>
    requestJson<{ status: string }>("/api/reset", {
      method: "POST",
    }),
};
