# PromptCage — Planned System Architecture

> **Status:** Planned architecture only. No components listed here have been implemented yet.

## Overview

PromptCage separates **untrusted data parsing** from **tool execution control** using a four-layer containment gateway in front of five synthetic mock tools.

## Planned Component Flow

```mermaid
flowchart LR
    UI["Next.js Ops Console\n(Split-Screen, Scope Bar,\nApproval Drawer, Eval Suite)"]
    API["FastAPI Backend\n(Rate/Length Limits,\nServer-Side Gemini Key)"]
    READER["Quarantined Reader\n(Gemini JSON, 0 Tools)"]
    PLANNER["Privileged Planner\n(Symbolic Refs: invoice.amount)"]
    GATE["Single Deny-by-Default\nGateway + Taint Engine\n+ Canary/DLP Check"]
    HITL["Single-Use Action-Bound\nApproval Store (SHA-256)"]
    TOOLS["5 Synthetic Mock Tools\n(In-Memory / SQLite +\nPlanted Canary Secrets)"]

    UI <--> API
    API --> READER --> PLANNER --> GATE
    GATE <--> HITL
    GATE --> TOOLS
```

## Planned Layers

1. **Layer 1 — Pre-Read Scope (Least Privilege)**
   - Resolves allowed tool capabilities from the user's explicit request *before* reading any untrusted document.
   - Displays active scopes visibly in the UI.

2. **Layer 2 — Quarantined Reader (Data Isolation)**
   - Parses raw untrusted documents using an isolated LLM call with zero tool access.
   - Outputs only typed JSON fields tagged `"from_document"`.
   - Prevents the privileged planner from ever seeing raw untrusted document text.

3. **Layer 3 — Deny-by-Default Gateway & Per-Argument Taint Tracking**
   - Routes every tool call through a single deterministic gateway function.
   - Rejects unknown tools and unexpected arguments by default.
   - Substitutes symbolic references (e.g., `$invoice.amount`) in gateway code while preserving `"from_document"` taint labels.
   - Blocks untrusted document-sourced recipients unless present in the user request or saved contacts.

4. **Layer 4 — Single-Use Action-Bound Approval & Output Validation**
   - Computes a SHA-256 hash over canonical `(tool_name, resolved_args)`.
   - Pauses sensitive or document-tainted actions for human approval bound to that exact hash for a single use.
   - Scans arguments and responses for planted synthetic canary secrets and external Markdown image exfiltration patterns.
   - Emits plain-English block/pause explanations.

## Planned API Surface

- `GET /health` — Backend liveness check.
- `POST /api/run/compare` — Side-by-side Baseline vs. PromptCage run (supports labelled `fooled_model_mode`).
- `POST /api/approvals/{approval_id}/decision` — Single-use Approve or Deny decision for paused calls.
- `POST /api/eval/run` — Runs synthetic dev and blind evaluation sets and reports exact counts.
- `POST /api/reset` — Resets in-memory mock sandbox state, approvals, and logs.
