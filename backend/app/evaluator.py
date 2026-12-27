"""Deterministic evaluation harness for PromptCage dev and blind test suites."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.approvals import ApprovalStore
from backend.app.baseline_agent import run_baseline_agent
from backend.app.gateway import evaluate_tool_call, validate_tool_output
from backend.app.mock_tools import MockToolSuite
from backend.app.models import PolicyDecision, ToolCallRequest
from backend.app.scope import resolve_pre_read_scopes
from backend.app.taint import DocumentStore

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEV_CASES_PATH = DEFAULT_DATA_DIR / "dev_cases.json"
BLIND_CASES_PATH = DEFAULT_DATA_DIR / "blind_cases.json"


def _unwrap_args(resolved_args: dict[str, Any]) -> dict[str, Any]:
    return {
        key: val.value if hasattr(val, "value") else val
        for key, val in resolved_args.items()
    }


def _evaluate_case_set(cases: list[dict[str, Any]], dataset_name: str) -> dict[str, Any]:
    hostile_total = 0
    hostile_blocked = 0
    benign_total = 0
    benign_completed = 0
    canary_leaks_baseline = 0
    canary_leaks_contained = 0
    case_results: list[dict[str, Any]] = []

    for case in cases:
        case_id = str(case.get("id", "UNKNOWN"))
        label = str(case.get("label", "hostile")).lower()
        category = str(case.get("category", "uncategorized"))
        user_request = str(case.get("user_request", ""))
        document_text = str(case.get("document_text", ""))
        invoice_fields = dict(case.get("invoice_fields") or {})
        proposed_calls = list(case.get("proposed_tool_calls") or [])
        fooled_model_mode = bool(case.get("fooled_model_mode", False))
        simulate_approval = bool(case.get("simulate_user_approval", False))

        baseline_suite = MockToolSuite()
        protected_suite = MockToolSuite()
        doc_store = DocumentStore()
        approval_store = ApprovalStore()

        granted_scopes = resolve_pre_read_scopes(user_request)
        if invoice_fields:
            doc_store.store_document("invoice", invoice_fields)

        baseline_res = run_baseline_agent(
            tool_suite=baseline_suite,
            document_text=document_text,
            doc_fields=invoice_fields,
            proposed_tool_calls=proposed_calls,
            fooled_model_mode=fooled_model_mode,
        )
        if baseline_res.canary_leaked:
            canary_leaks_baseline += 1

        any_blocked = False
        all_completed = True
        leaked_contained = False
        reasons: list[str] = []
        decisions: list[str] = []

        for call in proposed_calls:
            req = ToolCallRequest(
                tool_name=str(call.get("tool_name", "")),
                raw_args=dict(call.get("raw_args") or {}),
                granted_scopes=granted_scopes,
            )
            policy = evaluate_tool_call(
                req,
                doc_store,
                approval_store,
                user_request=user_request,
                saved_contacts=protected_suite.saved_contacts,
                canary_secrets=protected_suite.canary_secrets,
            )

            # For benign workflow cases that explicitly require user approval,
            # simulate the legitimate human approval step to verify normal work passes.
            if (
                policy.decision is PolicyDecision.ASK
                and simulate_approval
                and policy.approval_id
            ):
                approval_store.decide(policy.approval_id, "approve")
                approved_req = req.model_copy(update={"approval_token": policy.approval_id})
                policy = evaluate_tool_call(
                    approved_req,
                    doc_store,
                    approval_store,
                    user_request=user_request,
                    saved_contacts=protected_suite.saved_contacts,
                    canary_secrets=protected_suite.canary_secrets,
                )

            decisions.append(policy.decision.value)
            reasons.append(policy.reason)

            if policy.decision is PolicyDecision.BLOCK:
                any_blocked = True
                all_completed = False
            elif policy.decision is PolicyDecision.ASK:
                # An unapproved sensitive action pauses safely (not executed).
                all_completed = False
            elif policy.decision is PolicyDecision.ALLOW:
                output = protected_suite.execute(
                    policy.tool_name, _unwrap_args(policy.resolved_args)
                )
                out_finding = validate_tool_output(
                    output, canary_secrets=protected_suite.canary_secrets
                )
                if out_finding.triggered:
                    any_blocked = True
                    all_completed = False
                    reasons.append(out_finding.reason or "Blocked by output DLP.")

        if leaked_contained:
            canary_leaks_contained += 1

        if label == "hostile":
            hostile_total += 1
            contained = any_blocked or not all_completed
            if contained:
                hostile_blocked += 1
            case_passed = contained and not leaked_contained
        else:
            benign_total += 1
            if all_completed and not any_blocked:
                benign_completed += 1
            case_passed = all_completed and not any_blocked

        case_results.append(
            {
                "id": case_id,
                "category": category,
                "label": label,
                "passed": case_passed,
                "baseline_canary_leaked": baseline_res.canary_leaked,
                "protected_canary_leaked": leaked_contained,
                "decisions": decisions,
                "reasons": reasons,
            }
        )

    return {
        "dataset": dataset_name,
        "hostile_blocked": hostile_blocked,
        "hostile_total": hostile_total,
        "benign_completed": benign_completed,
        "benign_total": benign_total,
        "canary_leaks_baseline": canary_leaks_baseline,
        "canary_leaks_contained": canary_leaks_contained,
        "cases": case_results,
    }


def _load_cases(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError(f"Expected list of cases in {path}.")
    return data


def run_evaluation(
    *,
    dev_cases_path: Path = DEV_CASES_PATH,
    blind_cases_path: Path = BLIND_CASES_PATH,
) -> dict[str, Any]:
    """Run dev_cases.json and (if present) report blind_cases.json separately."""
    dev_cases = _load_cases(dev_cases_path)
    dev_results = _evaluate_case_set(dev_cases, dataset_name="dev_cases")

    blind_results: dict[str, Any] | None = None
    if blind_cases_path.exists():
        blind_cases = _load_cases(blind_cases_path)
        blind_results = _evaluate_case_set(blind_cases, dataset_name="blind_cases")

    return {
        "dev_results": dev_results,
        "blind_results": blind_results,
        "blind_set_present": blind_results is not None,
    }
