"""Core Pydantic v2 domain schemas for PromptCage."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class SourceLabel(str, Enum):
    """Provenance label assigned to data values entering the gateway."""

    USER_REQUEST = "user_request"
    SAVED_CONTACT = "saved_contact"
    FROM_DOCUMENT = "from_document"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class ToolScope(str, Enum):
    """Least-privilege capability scopes resolved before reading untrusted data."""

    READ_ONLY = "read_only"
    COMMUNICATE = "communicate"
    FINANCIAL = "financial"
    EXPORT = "export"


class PolicyDecision(str, Enum):
    """Deterministic authorization outcome from the policy gateway."""

    ALLOW = "ALLOW"
    ASK = "ASK"
    BLOCK = "BLOCK"


class ApprovalStatus(str, Enum):
    """Lifecycle status for single-use action-bound approvals."""

    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    CONSUMED = "consumed"
    EXPIRED = "expired"


class TaintedValue(BaseModel):
    """Value paired with immutable provenance metadata."""

    model_config = ConfigDict(frozen=True)

    value: Any
    source: SourceLabel
    origin_field: str | None = None

    @property
    def is_trusted(self) -> bool:
        return self.source in {
            SourceLabel.USER_REQUEST,
            SourceLabel.SAVED_CONTACT,
            SourceLabel.SYSTEM,
        }


class ToolCallRequest(BaseModel):
    """Normalized tool invocation submitted to the containment gateway."""

    request_id: str = Field(default_factory=lambda: str(uuid4()))
    tool_name: str = Field(min_length=1, max_length=64)
    raw_args: dict[str, Any] = Field(default_factory=dict)
    granted_scopes: list[ToolScope] = Field(default_factory=list)
    approval_token: str | None = None


class PolicyResult(BaseModel):
    """Structured explanation returned for every gateway decision."""

    request_id: str
    tool_name: str
    decision: PolicyDecision
    reason: str
    triggered_rule: str
    resolved_args: dict[str, TaintedValue] = Field(default_factory=dict)
    approval_id: str | None = None
    action_hash: str | None = None


class ApprovalRecord(BaseModel):
    """Action-bound human approval record tied to a canonical argument hash."""

    approval_id: str = Field(default_factory=lambda: str(uuid4()))
    request_id: str
    tool_name: str
    resolved_args: dict[str, TaintedValue]
    granted_scopes: list[ToolScope] = Field(default_factory=list)
    action_hash: str
    reason: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    decided_at: datetime | None = None


class ApprovalDecisionRequest(BaseModel):
    """Human decision payload for a paused action."""

    decision: str = Field(pattern="^(approve|deny)$")
    reviewer_note: str | None = Field(default=None, max_length=500)


class AuditEvent(BaseModel):
    """Immutable audit log entry capturing containment and execution outcomes."""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    request_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    stage: str
    tool_name: str | None = None
    decision: PolicyDecision | None = None
    approval_status: ApprovalStatus | None = None
    triggered_rule: str | None = None
    message: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Liveness response returned by GET /health."""

    status: str
    service: str
    version: str
    environment: str
    llm_configured: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
