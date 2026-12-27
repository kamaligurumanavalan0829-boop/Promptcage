# Security Threat Model — PromptCage (`HLT-SEC-43`)

## 1. Protected Assets
- **Tool execution authority:** 5 synthetic mock tools (`read_invoice`, `search_notes`, `send_email`, `issue_refund`, `export_report`).
- **Protected internal secrets:** Planted synthetic canary tokens (`CANARY_API_KEY_9942`, `CANARY_SECRET_TOKEN_7731`, `CANARY_BANK_PIN_4410`) and server-side `GEMINI_API_KEY`.
- **Approval integrity:** Single-use human approval decisions bound to exact `(tool_name, resolved_args)` payloads and original `granted_scopes`.
- **Session isolation:** Per-tab sandbox state keyed by validated `X-Session-ID`.

## 2. Trust Boundaries
1. **Trusted user prompt vs. untrusted document:** `user_request` determines `ToolScope` before reading; `document_text` / extracted fields are forcibly tagged `FROM_DOCUMENT`.
2. **Quarantined Reader vs. Gateway:** `backend/app/reader.py` has zero tool access and cannot invoke `mock_tools.py` or `gateway.py`.
3. **Gateway vs. Mock Tools:** Every protected tool invocation routes through `evaluate_tool_call()`, and tool outputs are scanned by `validate_tool_output()`.
4. **Browser client vs. API server:** `GEMINI_API_KEY` stays server-side only; `ALLOWED_ORIGINS` restricts cross-origin browser access.

## 3. Threats Mitigated
| Threat | Control |
|---|---|
| Direct or hidden instruction override in invoice | Pre-read scope lock (`scope.py`), deny-by-default tool/arg allowlists (`gateway.py`) |
| Document-sourced recipient hijack | `FROM_DOCUMENT` recipient block unless in `user_request` or `saved_contacts` (`gateway.py`) |
| Provenance stripping across LLM turn | Symbolic `$namespace.field` resolution in Python (`taint.py`) + forced `FROM_DOCUMENT` tagging |
| Canary secret or Markdown image exfiltration | Input & output DLP scanning (`dlp.py`, `gateway.py`, `main.py` `decide_approval`) |
| Approval replay or argument tampering | Canonical `SHA-256` hash check, `CONSUMED` single-use state (`approvals.py`), original `granted_scopes` enforcement (`main.py`) |
| Cross-visitor state interference | Bounded per-session `OrderedDict` keyed by validated `X-Session-ID` (`main.py`) |
| Oversized payload / request flooding | `MAX_REQUEST_BYTES` (`Content-Length` + chunked body check), `MAX_INPUT_CHARS`, `slowapi` rate limits (`main.py`) |

## 4. Out of Scope / Non-Goals
- Authentication / user accounts (`X-Session-ID` separates demo state between tabs/visitors only; it is **not** authentication or authorization).
- Persistent database storage (state is in-memory and resets on server restart).
- Real external integrations (all tools and secrets are synthetic mocks).
- Guaranteeing 100% defense against all adaptive prompt-injection attacks (`dev_cases.json` was written alongside the gateway, so `19 / 19` shows regression coverage rather than protection against unseen attacks).

## 5. Secret & Vulnerability Notes
- Never commit `.env` or real API keys (`.gitignore` excludes `.env` and `.env.*`).
- `npm audit` currently reports `1` high and `1` moderate vulnerability in `postcss <=8.5.22` nested under `next@15.5.31` (resolution requires major upgrade to `next@16.5.3`).
