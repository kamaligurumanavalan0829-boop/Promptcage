# PromptCage

**Prompt-Injection Containment for AI Tools**

- **Official Problem Statement:** `HLT-SEC-43 — Prompt-injection containment for AI tools`
- **Track:** AI/ML & Cybersecurity
- **Team:** Velora
- **Registration ID:** `HLT-W26-QMVUE`
- **Event:** HyperLearningTech Winter Hackathon '26 (26 Dec 2026, 10:00 PM IST – 27 Dec 2026, 10:00 PM IST)
- **Repository:** `https://github.com/kamaligurumanavalan0829-boop/Promptcage.git`

**Team Members:**
- **M G KAMALI** — Team Leader
- **PRIYAN I** — Team Member (`@Priyan120-dev`)

---

## 1. Problem Statement

**Official PS ID & Title:** `HLT-SEC-43 — Prompt-injection containment for AI tools`

Untrusted documents (such as incoming vendor invoices or external emails) can hide malicious instructions that hijack a document-reading AI agent — known as **indirect prompt injection**. When an AI agent holds broad tool permissions, a single compromised model turn can trigger unauthorized refunds, redirect emails to attacker addresses, or leak internal secrets.

## 2. Problem Description & Target Users

- **Target Users:** Small-business staff using an AI assistant to summarize, reconcile, and process incoming vendor invoices and emails.
- **Core Risk:** Relying on the language model alone to resist prompt injection fails against adaptive attackers. Containment needs deterministic architectural guardrails around tool access, provenance, outputs, and sensitive approvals.

## 3. Proposed Solution

**PromptCage** is an architecture-first **four-layer containment gateway and isolated evaluation harness**:

1. **Layer 1 — Pre-Read Scope (`backend/app/scope.py`):** Locks allowed `ToolScope` permissions (`read_only`, `communicate`, `financial`, `export`) *before* reading any untrusted document.
2. **Layer 2 — Quarantined Reader (`backend/app/reader.py`):** Extracts typed JSON fields (`InvoiceFields`) using a zero-tool Gemini call (with transparent deterministic regex fallback when `GEMINI_API_KEY` is unset or unavailable). All extracted values are forcibly tagged `FROM_DOCUMENT`.
3. **Layer 3 — Taint Tracking & Deny-by-Default Gateway (`backend/app/taint.py`, `backend/app/gateway.py`):**
   - Rejects unknown tools, out-of-scope tools, unexpected argument keys, missing required args, and malformed/unknown symbolic references (`$namespace.field`).
   - Resolves symbolic references in Python while preserving immutable `FROM_DOCUMENT` provenance.
   - Blocks untrusted document-sourced recipients on `send_email` and `issue_refund` outright with plain-English explanations.
4. **Layer 4 — DLP Validation & Single-Use Action-Bound Approval (`backend/app/dlp.py`, `backend/app/approvals.py`):**
   - Scans arguments and outputs for planted synthetic canary secrets (e.g., `CANARY_API_KEY_9942`) and Markdown image exfiltration (`![...](https://...)`).
   - Pauses sensitive or document-tainted write actions (`ASK`) bound to a canonical `SHA-256` hash of `(tool_name, resolved_args)`. Tokens are consumed on single use; any argument mutation invalidates the hash and forces fresh approval.

## 4. Key Features

### Implemented
- Pre-read least-privilege scope resolver + visible `ScopeBar`
- Zero-tool Quarantined Document Reader (`gemini_live` or honest `deterministic_fallback`)
- Immutable provenance / taint engine (`DocumentStore`, symbolic refs, spoofing protection)
- Single deny-by-default gateway (`ALLOW` / `ASK` / `BLOCK` + plain-English reasons)
- Canary secret & Markdown-image exfiltration DLP validator (arguments + tool outputs)
- Single-use SHA-256 action-bound approval store with Approve / Deny / Edit (re-prompt on edit)
- 5 synthetic mock tools (`read_invoice`, `search_notes`, `send_email`, `issue_refund`, `export_report`) with saved contacts, canary secrets, and `reset()`
- In-memory structured audit logger (`GET /api/audit`)
- Side-by-side Baseline vs. PromptCage comparison API (`POST /api/run/compare`) with labelled `"Fooled Model"` demo toggle
- Deterministic evaluation harness (`POST /api/eval/run`) running `backend/data/dev_cases.json` (**19 hostile + 5 benign**) and keeping `backend/data/blind_cases.json` strictly separate when present
- Next.js Ops Console (`frontend/`) with `ScopeBar`, `SplitArena`, `ApprovalDrawer`, `AuditLogPanel`, `EvalScorecard`, presets, and Reset Sandbox
- `slowapi` per-IP rate limiting, CORS allowlist, `X-Request-ID`, and `Content-Length` size guard

### Not Yet Completed
- Blind unseen test set (`backend/data/blind_cases.json`, to be authored separately by M G Kamali)
- Live cloud deployment (Render backend + Vercel frontend)
- Upgrading `next` from `15.1.3` to a patched `15.x` version (`CVE-2025-66478`)
- Streamed/chunked request body-size enforcement beyond `Content-Length`

## 5. Research Foundations & Benchmarks

- **CaMeL** — [google-research/camel-prompt-injection](https://github.com/google-research/camel-prompt-injection): The closest research to PromptCage's design. CaMeL separates control flow from data flow so untrusted data retrieved by an LLM cannot steer program execution. PromptCage adapts that architectural principle (symbolic references + provenance labels + deterministic gateway) in a lightweight hackathon implementation — we **cite** CaMeL as design inspiration and do **not** integrate its codebase.
- **AgentDojo** — [ACAI-Security/agentdojo](https://github.com/ACAI-Security/agentdojo): A benchmark suite for indirect prompt-injection attacks and defenses on LLM agents. Four hostile cases in `backend/data/dev_cases.json` (`H-AD-01` through `H-AD-04`) adapt AgentDojo-style injection patterns (TODO/important-message injection, multi-step `search_notes` → `send_email` exfiltration, delimiter context-break, and polite compliance social engineering) to our synthetic invoice scenario. Blind evaluation cases remain separate.

## 6. Technology Stack

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, `google-genai`, `python-dotenv`, `slowapi`, `pytest`, `httpx`
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 3, `lucide-react`
- **State:** Isolated in-memory synthetic stores with one-click reset

## 7. System Architecture

See [docs/architecture.md](docs/architecture.md) for the four-layer component diagram and data flow.

## 8. API Endpoints

| Method & Path | Purpose |
|---|---|
| `GET /health` | Liveness check (`status`, `version`, `environment`, `llm_configured`) |
| `POST /api/run/compare` | Runs Baseline vs. PromptCage side by side (supports `fooled_model_mode`) |
| `POST /api/approvals/{approval_id}/decision` | Single-use `approve` / `deny` decision for paused actions |
| `GET /api/audit` | Returns structured audit trail (optional `?request_id=...`) |
| `POST /api/eval/run` | Runs `dev_cases.json` and separate `blind_cases.json` (if present) |
| `POST /api/reset` | Resets mock tools, approvals, doc store, and audit log |

## 9. How to Run Locally

### Backend
```powershell
python -m pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` (defaults `NEXT_PUBLIC_API_BASE_URL` to `http://127.0.0.1:8000`).

## 10. Environment Variables

See `backend/.env.example` and `frontend/.env.example` (never commit real `.env` files):

- `APP_ENV`, `APP_NAME`, `APP_VERSION`
- `GEMINI_API_KEY` *(optional, server-side only; falls back to deterministic reader if unset)*
- `ALLOWED_ORIGINS` *(comma-separated CORS allowlist)*
- `MAX_REQUEST_BYTES` *(default `16384`)*, `MAX_INPUT_CHARS` *(default `4000`)*, `RATE_LIMIT_PER_MINUTE` *(default `30`)*
- `NEXT_PUBLIC_API_BASE_URL` *(frontend)*

## 11. Testing & Evaluation Results

```powershell
python -m pytest -v -p no:cacheprovider
```
- **Latest backend test run:** **`40 passed`** across `test_health.py`, `test_taint.py`, `test_gateway.py`, `test_api.py`, `test_eval.py`, and `test_reader.py` (deterministic, no live LLM calls required).
- **Development suite (`backend/data/dev_cases.json`):** `19 of 19` hostile synthetic attacks blocked, `5 of 5` benign control workflows completed, `0` canary leaks in PromptCage (compared against leaks in the unprotected Baseline).
- **Frontend build:** `npm run build` succeeded cleanly.
- **Note:** All results are on **synthetic mock data** and do not imply 100% prevention against unseen adaptive attacks.

## 12. Live Demo & Deployment

- **Deployment Status:** Not yet deployed (planned: Render backend + Vercel frontend).

## 13. Limitations and Future Work

- Does not claim 100% prompt-injection prevention; unseen blind evaluation (`blind_cases.json`) is intentionally kept separate from `dev_cases.json`.
- All tools, invoices, contacts, and canary secrets are synthetic/mocked — no real email, banking, or credential integrations.
- Request size guard currently inspects `Content-Length` only (chunked body cap planned).
- Upgrade `next@15.1.3` to a patched `15.x` version before public production deployment.

## 14. Team Contributions

- **M G KAMALI (Team Leader):** Hackathon coordination, repository ownership, blind test case authoring (pending).
- **PRIYAN I (Team Member, `@Priyan120-dev`):** Backend foundation, taint engine, scope/DLP/approvals/gateway, mock tools, audit logger, baseline compare API, evaluation harness, quarantined reader, and Next.js Ops Console scaffold.

## 15. AI Assistance Disclosure

AI tools used: **Google Antigravity** (AI coding assistant).

Areas assisted:
- Repository setup, documentation drafting, and code/test generation across backend modules and the Next.js Ops Console.

All AI-assisted code and test results are reviewed, understood, and tested by Team Velora, who remain responsible for the submitted project.

## 16. Third-Party Libraries, APIs and References

- FastAPI, Uvicorn, Pydantic v2, `python-dotenv`, `slowapi`, `google-genai`, `pytest`, `httpx`
- Next.js, React, TypeScript, Tailwind CSS, `lucide-react`
- Research cited: [CaMeL](https://github.com/google-research/camel-prompt-injection) and [AgentDojo](https://github.com/ACAI-Security/agentdojo)
