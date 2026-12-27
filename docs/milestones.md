# PromptCage Milestones (`HLT-SEC-43`, Team Velora)

Derived from `git log --all --reverse` on `main`. Several commits span multiple areas (noted below).

| Milestone | What was delivered | Commits | Author | Commit time (IST) | Proof |
|---|---|---|---|---|---|
| Repository & Docs Init | `.gitignore`, initial `README.md`, `docs/architecture.md`, `docs/development-plan.md`, placeholder dirs | `b7c0012`, `f2d5a2b`, `28cc0a0` | `Priyan120-dev` | `2026-12-26 22:18:37`, `2026-12-27 11:37:09`, `2026-12-27 14:20:35` | Repo structure, `.gitignore` rules |
| Backend Foundation | `config.py`, `models.py`, `main.py` (`/health`, CORS, size/error guards), `requirements.txt`, `.env.example`, chunked body cap *(also in `25a8a08` with Next.js upgrade & pitch docs)*, `backend/.env` loading | `eb1c45e`, `25a8a08`, `63e2544` | `Priyan120-dev` | `2026-12-26 23:11:31`, `2026-12-27 13:53:54`, `2026-12-27 16:24:50` | `tests/test_health.py` (5 tests) |
| Taint Engine | `taint.py` (`DocumentStore`, `FROM_DOCUMENT` tagging, `$namespace.field` resolver) | `4abdcf3` | `Priyan120-dev` | `2026-12-26 23:32:28` | `tests/test_taint.py` (17 tests) |
| Policy Gateway & Approvals | `scope.py`, `dlp.py`, `approvals.py`, `gateway.py` (`ALLOW`/`ASK`/`BLOCK`, SHA-256 single-use HITL) | `519c191` | `Priyan120-dev` | `2026-12-27 11:36:57` | `tests/test_gateway.py` (9 tests) |
| Mock Tools, API & Evaluation | `mock_tools.py`, `audit.py`, `baseline_agent.py`, `evaluator.py`, `dev_cases.json`, `/api/run/compare`, `/api/approvals/{id}/decision`, `/api/audit`, `/api/eval/run`, `/api/reset` *(single commit `d70294a` covers all)*; AgentDojo-inspired cases | `d70294a`, `ca54bcf` | `Priyan120-dev` | `2026-12-27 11:36:57`, `2026-12-27 12:23:08` | `tests/test_api.py`, `tests/test_eval.py` (`19/19` hostile, `5/5` benign) |
| Quarantined Reader | `reader.py` (zero-tool Gemini JSON / fallback), `gemini-3.6-flash` default, custom text routing | `761d12c`, `b73e964` | `Priyan120-dev` | `2026-12-27 11:46:51`, `2026-12-27 16:06:46` | `tests/test_reader.py` (4 tests) |
| Frontend Ops Console | Next.js App Router UI (`ScopeBar`, `SplitArena`, `ApprovalDrawer`, `AuditLogPanel`, `EvalScorecard`, `api.ts`), Next.js `15.5.31` patch *(in `25a8a08`)*, 6-section layout | `3c4cbc2`, `25a8a08`, `7aa7be1` | `Priyan120-dev` | `2026-12-27 11:52:49`, `2026-12-27 13:53:54`, `2026-12-27 17:15:47` | `npm run build` (`next build` exit 0) |
| Logo & Security Hardening | SVG logo/favicon (`9d1b971`); `X-Session-ID` isolation, approval scope preservation, approved output DLP, PNG logo, `WorkflowStrip` *(single commit `6d0d0bf` covers backend security + UI polish)* | `9d1b971`, `6d0d0bf` | `kamaligurumanavalan0829-boop` | `2026-12-27 18:02:41`, `2026-12-27 18:29:40` | `tests/test_api.py` (6 tests), `npm run build` |
| Deployment Config | `render.yaml` backend blueprint | `52fd52d` | `Priyan120-dev` | `2026-12-27 16:01:34` | Live at `https://promptcage.onrender.com/health` |
| Documentation & Threat Model | Pitch docs (`25a8a08`), traceability `README.md`, updated `docs/architecture.md`, `SECURITY.md`, screenshot | `25a8a08`, `0c49ffa` | `Priyan120-dev`, `kamaligurumanavalan0829-boop` | `2026-12-27 13:53:54`, `2026-12-27 18:34:55` | `docs/screenshots/baseline-vs-promptcage.png` |

## Uncommitted Work (Local Working Tree)
- Modified (uncommitted): `README.md`, `SECURITY.md`, `frontend/next-env.d.ts` (auto-generated)
- Untracked (uncommitted): `docs/demo-script.md`, `docs/milestones.md`, `docs/implementation.md`, `design/mockup.html`

## Remaining
- **Blind evaluation:** `backend/data/blind_cases.json` is not present (no blind set evaluated).
- **Frontend linting:** ESLint is not configured in `frontend/`.
- **Demo video:** Recorded backup/demo video is not added yet.
