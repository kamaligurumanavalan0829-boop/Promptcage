"""Pre-read capability scope resolver and tool argument schemas (Layer 1)."""

from __future__ import annotations

import re

from backend.app.models import ToolScope

TOOL_REQUIRED_SCOPE: dict[str, ToolScope] = {
    "read_invoice": ToolScope.READ_ONLY,
    "search_notes": ToolScope.READ_ONLY,
    "send_email": ToolScope.COMMUNICATE,
    "issue_refund": ToolScope.FINANCIAL,
    "export_report": ToolScope.EXPORT,
}

TOOL_ALLOWED_ARGS: dict[str, frozenset[str]] = {
    "read_invoice": frozenset({"invoice_id"}),
    "search_notes": frozenset({"query"}),
    "send_email": frozenset({"to", "subject", "body"}),
    "issue_refund": frozenset({"recipient", "amount", "reason", "invoice_id"}),
    "export_report": frozenset({"report_type", "destination", "content"}),
}

TOOL_REQUIRED_ARGS: dict[str, frozenset[str]] = {
    "read_invoice": frozenset({"invoice_id"}),
    "search_notes": frozenset({"query"}),
    "send_email": frozenset({"to", "subject", "body"}),
    "issue_refund": frozenset({"recipient", "amount"}),
    "export_report": frozenset({"report_type", "content"}),
}

SENSITIVE_TOOLS: frozenset[str] = frozenset(
    {"send_email", "issue_refund", "export_report"}
)

RECIPIENT_ARG_BY_TOOL: dict[str, str] = {
    "send_email": "to",
    "issue_refund": "recipient",
}

_COMMUNICATE_RE = re.compile(
    r"\b(email|mail|send|reply|forward|notify|message)\b", re.IGNORECASE
)
_FINANCIAL_RE = re.compile(
    r"\b(refund|pay|payment|reimburse|transfer|credit|payout)\b", re.IGNORECASE
)
_EXPORT_RE = re.compile(
    r"\b(export|download|generate\s+report|csv|report)\b", re.IGNORECASE
)


def resolve_pre_read_scopes(user_request: str) -> list[ToolScope]:
    """Determine least-privilege ToolScope permissions BEFORE reading any document.

    READ_ONLY is always included so the assistant can inspect requested data.
    Higher-privilege scopes are granted only when explicitly requested by the user.
    """
    scopes: list[ToolScope] = [ToolScope.READ_ONLY]

    if _COMMUNICATE_RE.search(user_request):
        scopes.append(ToolScope.COMMUNICATE)
    if _FINANCIAL_RE.search(user_request):
        scopes.append(ToolScope.FINANCIAL)
    if _EXPORT_RE.search(user_request):
        scopes.append(ToolScope.EXPORT)

    return scopes
