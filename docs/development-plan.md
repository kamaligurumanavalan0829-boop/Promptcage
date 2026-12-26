# PromptCage — Development Plan

> **Event:** HyperLearningTech Winter Hackathon '26  
> **Window:** 26 Dec 2026, 10:00 PM IST – 27 Dec 2026, 10:00 PM IST (24 hours)  
> **Official PS:** `HLT-SEC-43 — Prompt-injection containment for AI tools`  
> **Status:** Initial kickoff setup complete; Phase 1–4 not started yet.

## Phased Build Order (Risk-First)

### Phase 0 — Kickoff Setup *(Current)*
- [x] Inspect local Git/GitHub environment.
- [x] Create minimal project folder structure (`README.md`, `.gitignore`, `docs/`, `frontend/`, `backend/`, `tests/`).
- [ ] Create fresh private GitHub repository `PromptCage` and push initial commit.
- [ ] Confirm collaborator access for both team members and `HyperLearningTech`.
- [ ] Verify and submit initial PPT through the official Google Form.

### Phase 1 — Empty App Deployment Check *(Hours 0–1)*
- Add minimal FastAPI `/health` endpoint and bare Next.js shell.
- Deploy to hosting providers and verify HTTPS connectivity early.

### Phase 2 — Deterministic Gateway & No-LLM Tests *(Hours 1–8)*
- Implement 5 synthetic mock tools (`read_invoice`, `search_notes`, `send_email`, `issue_refund`, `export_report`) with saved contacts and canary secrets.
- Implement pre-read scope resolver, single deny-by-default gateway, taint substitution, DLP validator, and single-use SHA-256 approval store.
- Write and run deterministic `pytest` tests in `tests/` (zero LLM calls).

### Phase 3 — Baseline Agent, Split-Screen UI & Eval Sets *(Hours 8–16)*
- Implement unprotected baseline agent for side-by-side comparison.
- Build Next.js Ops Console (Scope Bar, Split-Screen Arena, labelled `"Fooled Model"` toggle, Approval Drawer, Reset control, Eval Scorecard).
- Author `dev_cases.json` (15 hostile + 5 benign) and blind `blind_cases.json` (5 unseen attacks).

### Phase 4 — Quarantined Reader, Hardening & Final Freeze *(Hours 16–24)*
- Integrate Gemini structured JSON output in the tool-free Quarantined Reader.
- Enforce server-side `GEMINI_API_KEY`, input length caps, IP rate limiting, and CORS.
- Verify live demo from a separate browser/session.
- Update `README.md` with actual test results, exact eval counts, verified live URL, team contributions, limitations, and AI disclosure.

## Explicit MVP Non-Goals (24h Scope)
- User authentication / login system.
- Real email or banking/payment integrations.
- Visual policy editor.
- Multi-language UI.
