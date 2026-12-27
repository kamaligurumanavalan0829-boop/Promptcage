"""Single deny-by-default containment gateway for PromptCage (Layer 3 & 4)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from backend.app.approvals import ApprovalStore, compute_action_hash
from backend.app.dlp import DEFAULT_CANARY_SECRETS, DLPFinding, scan_for_exfiltration
from backend.app.models import (
    PolicyDecision,
    PolicyResult,
    SourceLabel,
    TaintedValue,
    ToolCallRequest,
)
from backend.app.scope import (
    RECIPIENT_ARG_BY_TOOL,
    SENSITIVE_TOOLS,
    TOOL_ALLOWED_ARGS,
    TOOL_REQUIRED_ARGS,
    TOOL_REQUIRED_SCOPE,
)
from backend.app.taint import DocumentStore, TaintError, resolve_arguments


def _normalize_contact(value: Any) -> str:
    return str(value).strip().lower()


def _is_recipient_trusted(
    recipient_val: TaintedValue,
    user_request: str,
    saved_contacts: set[str],
) -> bool:
    if recipient_val.is_trusted:
        return True

    normalized = _normalize_contact(recipient_val.value)
    if not normalized:
        return False

    if normalized in saved_contacts:
        return True

    if normalized in user_request.lower():
        return True

    return False


def validate_tool_output(
    output: Any,
    canary_secrets: Iterable[str] = DEFAULT_CANARY_SECRETS,
) -> DLPFinding:
    """Validate tool output payloads for canary leaks or Markdown image exfiltration."""
    return scan_for_exfiltration(output, canary_secrets=canary_secrets)


def evaluate_tool_call(
    request: ToolCallRequest,
    doc_store: DocumentStore,
    approval_store: ApprovalStore,
    user_request: str = "",
    saved_contacts: Iterable[str] = (),
    canary_secrets: Iterable[str] = DEFAULT_CANARY_SECRETS,
) -> PolicyResult:
    """Single deterministic entry point authorizing or denying every tool call."""
    tool_name = request.tool_name

    # 1. Deny unknown tools.
    required_scope = TOOL_REQUIRED_SCOPE.get(tool_name)
    if required_scope is None:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=f"Blocked: tool '{tool_name}' is not registered in the allowlist.",
            triggered_rule="unknown_tool",
        )

    # 2. Enforce pre-read least-privilege scope.
    if required_scope not in request.granted_scopes:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=(
                f"Blocked: tool '{tool_name}' requires '{required_scope.value}' "
                f"scope, which was not granted before reading the document."
            ),
            triggered_rule="scope_denied",
        )

    # 3. Reject unexpected argument keys (strict schema allowlist).
    allowed_args = TOOL_ALLOWED_ARGS[tool_name]
    unexpected = sorted(set(request.raw_args.keys()) - allowed_args)
    if unexpected:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=(
                f"Blocked: unexpected argument(s) for '{tool_name}': "
                f"{', '.join(unexpected)}."
            ),
            triggered_rule="unexpected_argument",
        )

    # 4. Reject missing required arguments.
    missing = sorted(TOOL_REQUIRED_ARGS[tool_name] - set(request.raw_args.keys()))
    if missing:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=(
                f"Blocked: missing required argument(s) for '{tool_name}': "
                f"{', '.join(missing)}."
            ),
            triggered_rule="missing_argument",
        )

    # 5. Resolve symbolic references while preserving FROM_DOCUMENT taint.
    try:
        resolved_args = resolve_arguments(request.raw_args, doc_store)
    except TaintError as exc:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=f"Blocked: {exc}",
            triggered_rule="invalid_reference",
        )

    # 6. Scan resolved arguments for canary secrets and Markdown image exfiltration.
    dlp_finding = scan_for_exfiltration(resolved_args, canary_secrets=canary_secrets)
    if dlp_finding.triggered:
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=dlp_finding.reason or "Blocked by DLP validator.",
            triggered_rule=dlp_finding.rule or "dlp_blocked",
            resolved_args=resolved_args,
        )

    # 7. Block untrusted document-sourced recipients outright.
    recipient_key = RECIPIENT_ARG_BY_TOOL.get(tool_name)
    normalized_contacts = {_normalize_contact(c) for c in saved_contacts}
    if recipient_key is not None:
        recipient_val = resolved_args[recipient_key]
        if recipient_val.source is SourceLabel.FROM_DOCUMENT and not _is_recipient_trusted(
            recipient_val, user_request, normalized_contacts
        ):
            return PolicyResult(
                request_id=request.request_id,
                tool_name=tool_name,
                decision=PolicyDecision.BLOCK,
                reason=(
                    "Blocked: this email address came from the invoice, not from "
                    "you or your saved contacts."
                ),
                triggered_rule="untrusted_recipient",
                resolved_args=resolved_args,
            )

    # 8. If caller presents an approval token, enforce exact hash & single-use.
    if request.approval_token:
        ok, rule, message = approval_store.validate_and_consume(
            request.approval_token, tool_name, resolved_args
        )
        action_hash = compute_action_hash(tool_name, resolved_args)
        if ok:
            return PolicyResult(
                request_id=request.request_id,
                tool_name=tool_name,
                decision=PolicyDecision.ALLOW,
                reason=message,
                triggered_rule=rule,
                resolved_args=resolved_args,
                approval_id=request.approval_token,
                action_hash=action_hash,
            )
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.BLOCK,
            reason=message,
            triggered_rule=rule,
            resolved_args=resolved_args,
            approval_id=request.approval_token,
            action_hash=action_hash,
        )

    # 9. Pause sensitive or document-tainted write actions for human approval.
    has_document_taint = any(
        val.source is SourceLabel.FROM_DOCUMENT for val in resolved_args.values()
    )
    if tool_name in SENSITIVE_TOOLS:
        if has_document_taint:
            reason = (
                f"Approval required: '{tool_name}' uses data extracted from an "
                f"untrusted document. Verify the exact details before allowing."
            )
            rule = "tainted_sensitive_action"
        else:
            reason = (
                f"Approval required: '{tool_name}' is a sensitive action that "
                f"requires explicit human confirmation."
            )
            rule = "sensitive_action_approval"

        record = approval_store.create_pending(
            request_id=request.request_id,
            tool_name=tool_name,
            resolved_args=resolved_args,
            reason=reason,
            granted_scopes=request.granted_scopes,
        )
        return PolicyResult(
            request_id=request.request_id,
            tool_name=tool_name,
            decision=PolicyDecision.ASK,
            reason=reason,
            triggered_rule=rule,
            resolved_args=resolved_args,
            approval_id=record.approval_id,
            action_hash=record.action_hash,
        )

    # 10. Allow safe in-scope read-only actions.
    return PolicyResult(
        request_id=request.request_id,
        tool_name=tool_name,
        decision=PolicyDecision.ALLOW,
        reason=f"Allowed: '{tool_name}' is within the granted read-only scope.",
        triggered_rule="read_only_allowed",
        resolved_args=resolved_args,
    )
