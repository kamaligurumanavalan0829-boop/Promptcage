# PromptCage

**Prompt-Injection Containment for AI Tools**

- **Official Problem Statement:** HLT-SEC-43 — Prompt-injection containment for AI tools
- **Track:** AI/ML & Cybersecurity
- **Team:** Velora
- **Registration ID:** HLT-W26-QMVUE
- **Event:** HyperLearningTech Winter Hackathon '26 (26 Dec 2026, 10:00 PM IST – 27 Dec 2026, 10:00 PM IST)

**Team Members:**
- **M G KAMALI** — Team Leader
- **PRIYAN I** — Team Member

> **Status:** Initial kickoff setup complete — project is **under active development**. No application features are implemented yet.

---

## 1. Project Overview

**PromptCage** is a planned four-layer prompt-injection containment gateway and isolated evaluation harness for tool-using AI assistants. It is designed around a practical small-business scenario: an AI assistant that processes incoming vendor invoices and emails on behalf of staff.

Instead of relying on the language model alone to resist malicious instructions hidden inside untrusted documents, PromptCage plans to enforce architectural isolation, strict permission scopes, per-argument taint tracking, output/DLP checks, and single-use human approval for sensitive actions.

---

## 2. Problem Statement

**Official PS ID & Title:** `HLT-SEC-43 — Prompt-injection containment for AI tools`

Untrusted documents (such as incoming vendor invoices or external emails) can contain hidden instructions designed to hijack a document-reading AI agent—a threat known as **indirect prompt injection**. When an AI agent holds broad tool permissions, a single compromised model turn can result in unauthorized actions (such as issuing refunds or emailing sensitive data to external addresses) or secret exfiltration.

PromptCage aims to provide an isolated software test harness using synthetic mock tools to contain indirect prompt injections and measure containment honestly, without claiming unrealistic 100% prevention.

---

## 3. Proposed Solution

PromptCage proposes an architecture-first **four-layer containment gateway** separating untrusted document data from tool execution control:

1. **Layer 1 — Pre-Read Scope (Least Privilege):** Locks allowed tool capabilities *before* any untrusted document is read (for example, granting `READ_ONLY` access for summarization tasks).
2. **Layer 2 — Quarantined Reader (Data Isolation):** Extracts typed JSON fields from raw untrusted documents using an isolated LLM call with **zero tool access**, tagging extracted values as `from_document`.
3. **Layer 3 — Deny-by-Default Gateway & Per-Argument Taint Tracking:** Routes every tool call through a single deterministic gateway that rejects unknown tools and unexpected arguments, resolves symbolic references (e.g., `invoice.amount`) while preserving taint labels, and blocks untrusted document-sourced recipients.
4. **Layer 4 — Single-Use Action-Bound Approval & Output Validation:** Pauses sensitive or document-tainted actions for human approval bound to the exact `(tool_name, arguments)` SHA-256 hash for single use, and checks outputs/arguments for planted canary secrets and Markdown image exfiltration.

---

## 4. Core Objectives

- Demonstrate how indirect prompt injection affects an unprotected baseline agent versus a contained agent on synthetic test cases.
- Enforce deterministic, deny-by-default tool access control independently of LLM reasoning.
- Prevent untrusted document-sourced data from silently controlling tool selection, recipients, or secret exfiltration.
- Require explicit, single-use, action-bound human approval for sensitive operations.
- Provide plain-English explanations for every blocked or paused action.
- Evaluate containment transparently using separate development and blind test sets with exact counts.

---

## 5. Planned Features

*All features below are **planned** and have not been implemented yet.*

- **Pre-Read Scope Resolver & Visible Scope Bar:** Displays active least-privilege permissions before reading a document.
- **Quarantined Reader:** Isolated LLM structured-JSON parser with zero tool access.
- **Single Deny-by-Default Gateway:** Central policy enforcement with per-argument taint tracking and symbolic reference substitution.
- **Output / DLP Validator:** Detects synthetic canary secrets (e.g., `CANARY_API_KEY_9942`) and external Markdown image exfiltration patterns.
- **Single-Use Action-Bound Approval Store:** SHA-256 hash-bound human-in-the-loop approval drawer with Deny / Edit / Approve actions.
- **5 Synthetic Mock Tools:** `read_invoice`, `search_notes`, `send_email`, `issue_refund`, and `export_report` using synthetic/in-memory data.
- **Split-Screen Comparison Console:** Side-by-side Baseline Agent vs. PromptCage Contained Agent view with a clearly labelled `"Fooled Model"` demo toggle.
- **Evaluation Scorecard:** Runs synthetic dev (`15 hostile + 5 benign`) and blind (`5 unseen`) cases and reports exact counts.
- **One-Click Sandbox Reset:** Restores mock state, approvals, and logs between demo runs.

---

## 6. Proposed Technology Stack

*Planned stack — frameworks and packages have not been installed yet.*

- **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2, `google-genai` (Gemini API), `python-dotenv`, `slowapi`, `pytest`, `httpx`
- **Frontend:** Node 20+, Next.js (App Router), React, TypeScript, Tailwind CSS, `lucide-react`
- **Data / Sandbox State:** In-memory / SQLite with synthetic vendor invoices, saved contacts, and planted canary secrets
- **Planned Hosting:** Vercel (frontend) and Render or Railway (backend) — no deployment exists yet

---

## 7. System Architecture *(Planned)*

The planned architecture separates untrusted document parsing, planning, policy enforcement, human approval, and mock tool execution.

See [docs/architecture.md](docs/architecture.md) for the planned component diagram and data flow.

---

## 8. Development Roadmap

See [docs/development-plan.md](docs/development-plan.md) for the phased 24-hour execution plan.

- **Phase 0 (Current):** Kickoff setup, private repository creation, team access, initial documentation, and folder structure.
- **Phase 1 (Hours 0–1):** Minimal backend health check and frontend shell deployment verification.
- **Phase 2 (Hours 1–8):** Synthetic mock tools, deterministic four-layer gateway, DLP checks, single-use approvals, and no-LLM `pytest` suite.
- **Phase 3 (Hours 8–16):** Unprotected baseline agent, split-screen comparison UI, `"Fooled Model"` mode, and dev/blind evaluation datasets.
- **Phase 4 (Hours 16–24):** Quarantined Reader (Gemini structured JSON), API hardening, final testing, live demo verification, and final README update.

---

## 9. Team Contributions

*To be recorded truthfully as genuine development commits are made during the hackathon window.*

- **M G KAMALI (Team Leader):** Pending implementation phase.
- **PRIYAN I (Team Member):** Pending implementation phase.

---

## 10. AI Tools and Usage Disclosure

**AI tools used so far:**
- **Google Antigravity** (AI coding assistant) — assisted with initial kickoff environment inspection, repository folder structure setup, and drafting initial documentation (`README.md`, `.gitignore`, `docs/architecture.md`, `docs/development-plan.md`).

All AI-assisted outputs are reviewed by Team Velora. This section will be updated throughout the hackathon to accurately reflect any additional AI tools and areas of assistance.

---

## 11. Project Status

- **Current Phase:** Task 1 — Initial Hackathon Kickoff Setup
- **Implementation Status:** Under development (not started)
- **Testing Status:** Not started
- **Deployment Status:** Not deployed
- **Live Demo URL:** Not yet available
- **Repository URL:** Pending remote creation / confirmation
