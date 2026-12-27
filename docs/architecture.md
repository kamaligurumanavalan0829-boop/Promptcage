# PromptCage Architecture

This document describes the implemented four-layer containment architecture of PromptCage (`HLT-SEC-43`).

## Component Diagram

```mermaid
flowchart LR
    UI["Next.js Ops Console\n(frontend/src/app/page.tsx)\nX-Session-ID per tab"]
    API["FastAPI Backend\n(backend/app/main.py)\nCORS, slowapi, 16KB guard"]
    SCOPE["Layer 1: Scope Resolver\n(backend/app/scope.py)"]
    READER["Layer 2: Quarantined Reader\n(backend/app/reader.py)\nZero tools (Gemini / fallback)"]
    TAINT["Layer 3a: DocumentStore\n(backend/app/taint.py)\nFROM_DOCUMENT + $refs"]
    GATE["Layer 3b: Policy Gateway\n(backend/app/gateway.py)\nALLOW / ASK / BLOCK"]
    DLP["Layer 4a: DLP Scanner\n(backend/app/dlp.py)\nCanaries + MD images"]
    HITL["Layer 4b: ApprovalStore\n(backend/app/approvals.py)\nSingle-use SHA-256 + scopes"]
    TOOLS["5 Synthetic Mock Tools\n(backend/app/mock_tools.py)"]
    AUDIT["AuditLogger\n(backend/app/audit.py)"]

    UI <--> API
    API --> SCOPE
    API --> READER --> TAINT --> GATE
    GATE --> DLP
    GATE <--> HITL
    GATE --> TOOLS
    TOOLS --> DLP
    API --> AUDIT
```

## Request Lifecycle

1. **Session & Guardrails (`backend/app/main.py`):**
   - `request_context_and_size_guard` assigns/preserves `X-Request-ID` and rejects bodies larger than `MAX_REQUEST_BYTES` (`16384` bytes) for both `Content-Length` and chunked requests (`HTTP 413`).
   - `get_session()` isolates per-tab state (`MockToolSuite`, `ApprovalStore`, `AuditLogger`, `DocumentStore`) by validated `X-Session-ID` header in a bounded `OrderedDict` (max `128` sessions, `"default"` fallback when omitted).
   - `slowapi` enforces `RATE_LIMIT_PER_MINUTE` (`30/minute` default).

2. **Layer 1 — Pre-Read Scope (`backend/app/scope.py`):**
   - `resolve_pre_read_scopes(user_request)` locks `ToolScope` capabilities (`read_only`, `communicate`, `financial`, `export`) before any untrusted document is parsed.

3. **Layer 2 — Quarantined Reader (`backend/app/reader.py`):**
   - `read_untrusted_document()` extracts `InvoiceFields` with zero tool declarations using `GEMINI_MODEL` (`gemini-3.6-flash` default) when `GEMINI_API_KEY` is set, or falls back deterministically to regex extraction (`deterministic_fallback`).
   - `DocumentStore.store_document()` forcibly tags every extracted field as `SourceLabel.FROM_DOCUMENT`.

4. **Layer 3 — Taint Tracking & Deny-by-Default Gateway (`backend/app/taint.py`, `backend/app/gateway.py`):**
   - `evaluate_tool_call()` rejects unknown tools, out-of-scope tools, unexpected argument keys, missing required args, and malformed/unknown `$namespace.field` symbolic references.
   - `resolve_arguments()` resolves symbolic references in Python while preserving `FROM_DOCUMENT` provenance.
   - Untrusted `FROM_DOCUMENT` recipients on `send_email` and `issue_refund` are blocked outright unless present in `user_request` or `saved_contacts`.

5. **Layer 4 — DLP & Single-Use Action-Bound Approvals (`backend/app/dlp.py`, `backend/app/approvals.py`):**
   - `scan_for_exfiltration()` checks both resolved arguments and tool outputs for canary secrets and external Markdown image links (`![...](https://...)`).
   - Sensitive write tools pause (`ASK`) in `ApprovalStore`, storing `granted_scopes` and a canonical `SHA-256` hash of `(tool_name, resolved_args)`.
   - `decide_approval()` executes approved calls using only `record.granted_scopes`, consumes the token immediately (`CONSUMED`), and runs `validate_tool_output()` before returning `execution_result`.

## HTTP Endpoints

| Method & Path | Purpose |
|---|---|
| `GET /health` | Liveness status and `llm_configured` boolean |
| `POST /api/run/compare` | Side-by-side Baseline vs. PromptCage comparison |
| `POST /api/approvals/{approval_id}/decision` | Single-use `approve` / `deny` decision |
| `GET /api/audit` | Per-session `AuditEvent` list |
| `POST /api/eval/run` | Runs `dev_cases.json` and separate `blind_cases.json` (if present) |
| `POST /api/reset` | Resets per-session mock tools, approvals, doc store, and audit log |
