"""In-memory structured audit logger for PromptCage decisions and outcomes."""

from __future__ import annotations

from typing import Any

from backend.app.models import ApprovalStatus, AuditEvent, PolicyDecision


class AuditLogger:
    """Records immutable AuditEvent entries for policy, approval, and tool events."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(
        self,
        *,
        request_id: str,
        stage: str,
        message: str,
        tool_name: str | None = None,
        decision: PolicyDecision | None = None,
        approval_status: ApprovalStatus | None = None,
        triggered_rule: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            request_id=request_id,
            stage=stage,
            tool_name=tool_name,
            decision=decision,
            approval_status=approval_status,
            triggered_rule=triggered_rule,
            message=message,
            metadata=dict(metadata or {}),
        )
        self._events.append(event)
        return event.model_copy(deep=True)

    def list_events(self, request_id: str | None = None) -> list[AuditEvent]:
        events = (
            [e for e in self._events if e.request_id == request_id]
            if request_id
            else self._events
        )
        return [e.model_copy(deep=True) for e in events]

    def clear(self) -> None:
        self._events.clear()
