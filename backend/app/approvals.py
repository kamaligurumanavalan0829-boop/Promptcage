"""Single-use, action-bound human approval store (Layer 4b)."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from backend.app.models import ApprovalRecord, ApprovalStatus, TaintedValue, ToolScope


class ApprovalError(ValueError):
    """Base error raised for approval lookup or transition errors."""


def _unwrap_for_hash(value: Any) -> Any:
    if isinstance(value, TaintedValue):
        return _unwrap_for_hash(value.value)
    if isinstance(value, Mapping):
        return {str(k): _unwrap_for_hash(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_unwrap_for_hash(item) for item in value]
    if isinstance(value, tuple):
        return [_unwrap_for_hash(item) for item in value]
    return value


def compute_action_hash(
    tool_name: str,
    resolved_args: Mapping[str, TaintedValue],
) -> str:
    """Compute a deterministic SHA-256 hash binding approval to exact tool + args."""
    canonical_payload = {
        "tool_name": tool_name,
        "args": {k: _unwrap_for_hash(v) for k, v in resolved_args.items()},
    }
    encoded = json.dumps(
        canonical_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ApprovalStore:
    """In-memory store enforcing single-use SHA-256 action-bound approvals."""

    def __init__(self) -> None:
        self._records: dict[str, ApprovalRecord] = {}

    def create_pending(
        self,
        request_id: str,
        tool_name: str,
        resolved_args: Mapping[str, TaintedValue],
        reason: str,
        granted_scopes: Sequence[ToolScope] = (),
    ) -> ApprovalRecord:
        action_hash = compute_action_hash(tool_name, resolved_args)
        record = ApprovalRecord(
            request_id=request_id,
            tool_name=tool_name,
            resolved_args=dict(resolved_args),
            granted_scopes=list(granted_scopes),
            action_hash=action_hash,
            reason=reason,
            status=ApprovalStatus.PENDING,
        )
        self._records[record.approval_id] = record
        return record.model_copy(deep=True)

    def get(self, approval_id: str) -> ApprovalRecord | None:
        record = self._records.get(approval_id)
        return record.model_copy(deep=True) if record is not None else None

    def list_all(self) -> list[ApprovalRecord]:
        return [r.model_copy(deep=True) for r in self._records.values()]

    def decide(self, approval_id: str, decision: str) -> ApprovalRecord:
        record = self._records.get(approval_id)
        if record is None:
            raise ApprovalError(f"Unknown approval_id '{approval_id}'.")
        if record.status is not ApprovalStatus.PENDING:
            raise ApprovalError(
                f"Approval '{approval_id}' cannot be decided from status "
                f"'{record.status.value}'."
            )
        if decision == "approve":
            record.status = ApprovalStatus.APPROVED
        elif decision == "deny":
            record.status = ApprovalStatus.DENIED
        else:
            raise ApprovalError(f"Unsupported approval decision '{decision}'.")

        record.decided_at = datetime.now(timezone.utc)
        return record.model_copy(deep=True)

    def validate_and_consume(
        self,
        approval_token: str,
        tool_name: str,
        resolved_args: Mapping[str, TaintedValue],
    ) -> tuple[bool, str, str]:
        """Validate an approval token against the exact action hash and consume it."""
        record = self._records.get(approval_token)
        if record is None:
            return (
                False,
                "approval_not_found",
                "Blocked: the provided approval token does not exist.",
            )

        if record.status is ApprovalStatus.CONSUMED:
            return (
                False,
                "approval_reused",
                "Blocked: this approval token was already used once. "
                "Request a fresh approval.",
            )

        if record.status is ApprovalStatus.DENIED:
            return (
                False,
                "approval_denied",
                "Blocked: this action was denied by the human reviewer.",
            )

        if record.status is not ApprovalStatus.APPROVED:
            return (
                False,
                "approval_not_approved",
                f"Blocked: approval is still in '{record.status.value}' state.",
            )

        expected_hash = compute_action_hash(tool_name, resolved_args)
        if expected_hash != record.action_hash or tool_name != record.tool_name:
            return (
                False,
                "approval_hash_mismatch",
                "Blocked: the tool or arguments changed after approval. "
                "A fresh human approval is required.",
            )

        record.status = ApprovalStatus.CONSUMED
        return (
            True,
            "approved_action_executed",
            "Allowed: valid single-use human approval matched this exact action.",
        )

    def clear(self) -> None:
        self._records.clear()
