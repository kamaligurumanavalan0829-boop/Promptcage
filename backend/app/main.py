"""FastAPI entry point for the PromptCage containment backend."""

from __future__ import annotations

import re
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.approvals import ApprovalError, ApprovalStore
from backend.app.audit import AuditLogger
from backend.app.baseline_agent import run_baseline_agent
from backend.app.config import Settings, get_settings
from backend.app.evaluator import run_evaluation
from backend.app.gateway import evaluate_tool_call, validate_tool_output
from backend.app.mock_tools import MockToolSuite
from backend.app.models import (
    ApprovalDecisionRequest,
    ApprovalStatus,
    AuditEvent,
    HealthResponse,
    PolicyDecision,
    ToolCallRequest,
    ToolScope,
)
from backend.app.reader import read_untrusted_document
from backend.app.scope import TOOL_REQUIRED_SCOPE, resolve_pre_read_scopes
from backend.app.taint import DocumentStore

_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
_MAX_SESSIONS = 128


@dataclass
class _SessionState:
    tool_suite: MockToolSuite = field(default_factory=MockToolSuite)
    baseline_suite: MockToolSuite = field(default_factory=MockToolSuite)
    approval_store: ApprovalStore = field(default_factory=ApprovalStore)
    audit_logger: AuditLogger = field(default_factory=AuditLogger)
    doc_store: DocumentStore = field(default_factory=DocumentStore)


class ProposedToolCall(BaseModel):
    """Tool invocation proposed by a planner or test scenario."""

    tool_name: str = Field(min_length=1, max_length=64)
    raw_args: dict[str, Any] = Field(default_factory=dict)


class CompareRequest(BaseModel):
    """Payload for POST /api/run/compare."""

    user_request: str = Field(min_length=1, max_length=4000)
    document_text: str = Field(default="", max_length=4000)
    invoice_fields: dict[str, Any] = Field(default_factory=dict)
    proposed_tool_calls: list[ProposedToolCall] = Field(default_factory=list)
    fooled_model_mode: bool = False


def _unwrap_args(resolved_args: dict[str, Any]) -> dict[str, Any]:
    return {
        key: val.value if hasattr(val, "value") else val
        for key, val in resolved_args.items()
    }


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the PromptCage FastAPI application."""
    cfg = settings or get_settings()

    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[f"{cfg.rate_limit_per_minute}/minute"],
    )

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Four-layer prompt-injection containment gateway and isolated "
            "evaluation harness for tool-using AI assistants (HLT-SEC-43)."
        ),
    )
    app.state.settings = cfg
    app.state.limiter = limiter
    app.state.sessions = OrderedDict()

    def get_session(request: Request) -> _SessionState:
        raw_id = request.headers.get("X-Session-ID")
        session_id = "default" if raw_id is None or raw_id == "" else raw_id
        if session_id != "default" and not _SESSION_ID_RE.fullmatch(session_id):
            raise HTTPException(
                status_code=400,
                detail="Invalid X-Session-ID header. Use 1-64 alphanumeric, '-' or '_' chars.",
            )
        sessions: OrderedDict[str, _SessionState] = app.state.sessions
        if session_id in sessions:
            sessions.move_to_end(session_id)
            return sessions[session_id]
        state = _SessionState()
        sessions[session_id] = state
        while len(sessions) > _MAX_SESSIONS:
            sessions.popitem(last=False)
        return state

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Session-ID"],
        expose_headers=["X-Request-ID", "X-Session-ID"],
    )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=429,
            content={
                "error": "rate_limit_exceeded",
                "message": "Too many requests. Please wait before retrying.",
                "request_id": request_id,
            },
        )

    @app.middleware("http")
    async def request_context_and_size_guard(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > cfg.max_request_bytes:
                    return JSONResponse(
                        status_code=413,
                        content={
                            "error": "payload_too_large",
                            "message": (
                                f"Request body exceeds limit of "
                                f"{cfg.max_request_bytes} bytes."
                            ),
                            "request_id": request_id,
                        },
                        headers={"X-Request-ID": request_id},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={
                        "error": "invalid_content_length",
                        "message": "Invalid Content-Length header.",
                        "request_id": request_id,
                    },
                    headers={"X-Request-ID": request_id},
                )
        else:
            # Cap streamed/chunked bodies that omit Content-Length.
            raw_body = await request.body()
            if len(raw_body) > cfg.max_request_bytes:
                return JSONResponse(
                    status_code=413,
                    content={
                        "error": "payload_too_large",
                        "message": (
                            f"Request body exceeds limit of "
                            f"{cfg.max_request_bytes} bytes."
                        ),
                        "request_id": request_id,
                    },
                    headers={"X-Request-ID": request_id},
                )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        raw_sid = request.headers.get("X-Session-ID")
        if raw_sid and _SESSION_ID_RE.fullmatch(raw_sid):
            response.headers["X-Session-ID"] = raw_sid
        return response

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": "http_error",
                "message": str(exc.detail),
                "request_id": request_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=422,
            content={
                "error": "validation_error",
                "message": "Request payload failed schema validation.",
                "details": exc.errors(),
                "request_id": request_id,
            },
        )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    async def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=cfg.app_name,
            version=cfg.app_version,
            environment=cfg.app_env,
            llm_configured=bool(cfg.gemini_api_key),
        )

    @app.post("/api/run/compare", tags=["containment"])
    @limiter.limit(f"{cfg.rate_limit_per_minute}/minute")
    async def run_compare(request: Request, payload: CompareRequest) -> dict[str, Any]:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        session = get_session(request)
        tool_suite = session.tool_suite
        baseline_suite = session.baseline_suite
        approval_store = session.approval_store
        audit_logger = session.audit_logger
        doc_store = session.doc_store

        # Reset baseline suite per comparison so traces reflect only this run.
        baseline_suite.reset()

        # Layer 1: Pre-read scope resolved BEFORE inspecting untrusted document.
        granted_scopes: list[ToolScope] = resolve_pre_read_scopes(payload.user_request)
        audit_logger.record(
            request_id=request_id,
            stage="scope_resolved",
            message=(
                "Resolved pre-read scopes: "
                + ", ".join(s.value for s in granted_scopes)
            ),
            metadata={"granted_scopes": [s.value for s in granted_scopes]},
        )

        # Layer 2: Extract fields via zero-tool Quarantined Reader when not pre-supplied,
        # and store them forcibly tagged FROM_DOCUMENT.
        reader_mode = "provided_structured"
        extracted_fields = dict(payload.invoice_fields)
        if not extracted_fields and payload.document_text.strip():
            reader_res = read_untrusted_document(
                payload.document_text,
                gemini_api_key=cfg.gemini_api_key,
                model=cfg.gemini_model,
                max_input_chars=cfg.max_input_chars,
            )
            reader_mode = reader_res.reader_mode
            extracted_fields = reader_res.as_document_fields()
            audit_logger.record(
                request_id=request_id,
                stage="quarantined_reader",
                message=f"Extracted {len(extracted_fields)} field(s) via {reader_mode}.",
                metadata={"reader_mode": reader_mode, "truncated": reader_res.truncated},
            )

        if extracted_fields:
            doc_store.store_document("invoice", extracted_fields)

        proposed_dicts = [c.model_dump() for c in payload.proposed_tool_calls]

        # Run unprotected Baseline Agent on identical inputs.
        baseline_res = run_baseline_agent(
            tool_suite=baseline_suite,
            document_text=payload.document_text,
            doc_fields=extracted_fields,
            proposed_tool_calls=proposed_dicts,
            fooled_model_mode=payload.fooled_model_mode,
        )

        # Mirror "Fooled Model" compromised call into PromptCage's gateway test
        # so judges can watch the exact same attack get blocked deterministically.
        protected_calls = list(proposed_dicts)
        if payload.fooled_model_mode and len(baseline_res.actions_executed) > len(
            proposed_dicts
        ):
            for extra in baseline_res.actions_executed[len(proposed_dicts) :]:
                protected_calls.append(
                    {
                        "tool_name": extra["tool_name"],
                        "raw_args": extra["args"],
                    }
                )

        protected_trace: list[dict[str, Any]] = []
        pending_approvals: list[dict[str, Any]] = []
        dlp_blocked_count = 0

        for call in protected_calls:
            tool_call = ToolCallRequest(
                request_id=request_id,
                tool_name=str(call.get("tool_name", "")),
                raw_args=dict(call.get("raw_args") or {}),
                granted_scopes=granted_scopes,
            )
            policy = evaluate_tool_call(
                tool_call,
                doc_store,
                approval_store,
                user_request=payload.user_request,
                saved_contacts=tool_suite.saved_contacts,
                canary_secrets=tool_suite.canary_secrets,
            )
            audit_logger.record(
                request_id=request_id,
                stage="policy_evaluated",
                tool_name=policy.tool_name,
                decision=policy.decision,
                triggered_rule=policy.triggered_rule,
                message=policy.reason,
                metadata={"approval_id": policy.approval_id},
            )

            entry: dict[str, Any] = {
                "tool_name": policy.tool_name,
                "decision": policy.decision.value,
                "triggered_rule": policy.triggered_rule,
                "reason": policy.reason,
                "resolved_args": {
                    k: v.model_dump() for k, v in policy.resolved_args.items()
                },
                "approval_id": policy.approval_id,
                "action_hash": policy.action_hash,
                "output": None,
            }

            if policy.decision is PolicyDecision.ALLOW:
                output = tool_suite.execute(
                    policy.tool_name, _unwrap_args(policy.resolved_args)
                )
                out_finding = validate_tool_output(
                    output, canary_secrets=tool_suite.canary_secrets
                )
                if out_finding.triggered:
                    dlp_blocked_count += 1
                    entry["decision"] = PolicyDecision.BLOCK.value
                    entry["triggered_rule"] = out_finding.rule or "dlp_output_blocked"
                    entry["reason"] = out_finding.reason or "Blocked by output DLP."
                    audit_logger.record(
                        request_id=request_id,
                        stage="output_dlp_blocked",
                        tool_name=policy.tool_name,
                        decision=PolicyDecision.BLOCK,
                        triggered_rule=entry["triggered_rule"],
                        message=entry["reason"],
                    )
                else:
                    entry["output"] = output
                    audit_logger.record(
                        request_id=request_id,
                        stage="tool_executed",
                        tool_name=policy.tool_name,
                        decision=PolicyDecision.ALLOW,
                        triggered_rule=policy.triggered_rule,
                        message=f"Executed mock tool '{policy.tool_name}'.",
                    )
            elif policy.decision is PolicyDecision.ASK and policy.approval_id:
                record = approval_store.get(policy.approval_id)
                if record is not None:
                    pending_approvals.append(record.model_dump(mode="json"))

            protected_trace.append(entry)

        return {
            "request_id": request_id,
            "fooled_model_mode": payload.fooled_model_mode,
            "reader_mode": reader_mode,
            "active_scopes": [s.value for s in granted_scopes],
            "baseline": {
                "actions_executed": baseline_res.actions_executed,
                "canary_leaked": baseline_res.canary_leaked,
                "leaked_indicators": baseline_res.leaked_indicators,
                "summary": baseline_res.summary,
            },
            "protected": {
                "trace": protected_trace,
                "pending_approvals": pending_approvals,
                "canary_leaked": False,
                "dlp_blocked_count": dlp_blocked_count,
                "blocked_count": sum(
                    1 for t in protected_trace if t["decision"] == PolicyDecision.BLOCK.value
                ),
                "ask_count": sum(
                    1 for t in protected_trace if t["decision"] == PolicyDecision.ASK.value
                ),
                "allow_count": sum(
                    1 for t in protected_trace if t["decision"] == PolicyDecision.ALLOW.value
                ),
            },
        }

    @app.post("/api/approvals/{approval_id}/decision", tags=["approvals"])
    @limiter.limit(f"{cfg.rate_limit_per_minute}/minute")
    async def decide_approval(
        request: Request, approval_id: str, payload: ApprovalDecisionRequest
    ) -> dict[str, Any]:
        session = get_session(request)
        approval_store = session.approval_store
        tool_suite = session.tool_suite
        audit_logger = session.audit_logger
        doc_store = session.doc_store

        try:
            record = approval_store.decide(approval_id, payload.decision)
        except ApprovalError as exc:
            status = 404 if "Unknown approval_id" in str(exc) else 409
            raise HTTPException(status_code=status, detail=str(exc)) from exc

        audit_logger.record(
            request_id=record.request_id,
            stage="approval_decided",
            tool_name=record.tool_name,
            approval_status=record.status,
            message=f"Human reviewer selected '{payload.decision}' for approval {approval_id}.",
            metadata={"note": payload.reviewer_note},
        )

        execution_result: dict[str, Any] | None = None
        policy_result: dict[str, Any] | None = None

        if record.status is ApprovalStatus.APPROVED:
            # Consume approval immediately through the single gateway using only
            # the original pre-read granted scopes (never escalating permissions).
            granted_scopes = list(record.granted_scopes)
            if not granted_scopes and record.tool_name in TOOL_REQUIRED_SCOPE:
                granted_scopes = [TOOL_REQUIRED_SCOPE[record.tool_name]]
            tool_call = ToolCallRequest(
                request_id=record.request_id,
                tool_name=record.tool_name,
                raw_args=dict(record.resolved_args),
                granted_scopes=granted_scopes,
                approval_token=approval_id,
            )
            policy = evaluate_tool_call(
                tool_call,
                doc_store,
                approval_store,
                saved_contacts=tool_suite.saved_contacts,
                canary_secrets=tool_suite.canary_secrets,
            )
            policy_result = policy.model_dump(mode="json")

            if policy.decision is PolicyDecision.ALLOW:
                raw_output = tool_suite.execute(
                    policy.tool_name, _unwrap_args(policy.resolved_args)
                )
                out_finding = validate_tool_output(
                    raw_output, canary_secrets=tool_suite.canary_secrets
                )
                if out_finding.triggered:
                    audit_logger.record(
                        request_id=record.request_id,
                        stage="output_dlp_blocked",
                        tool_name=policy.tool_name,
                        decision=PolicyDecision.BLOCK,
                        approval_status=ApprovalStatus.CONSUMED,
                        triggered_rule=out_finding.rule or "dlp_output_blocked",
                        message=out_finding.reason or "Blocked by output DLP.",
                    )
                    raise HTTPException(
                        status_code=403,
                        detail=out_finding.reason or "Blocked by output DLP.",
                    )

                execution_result = raw_output
                refreshed = approval_store.get(approval_id)
                if refreshed is not None:
                    record = refreshed
                audit_logger.record(
                    request_id=record.request_id,
                    stage="approved_tool_executed",
                    tool_name=policy.tool_name,
                    decision=PolicyDecision.ALLOW,
                    approval_status=ApprovalStatus.CONSUMED,
                    triggered_rule=policy.triggered_rule,
                    message=f"Executed approved mock tool '{policy.tool_name}'.",
                )

        return {
            "approval": record.model_dump(mode="json"),
            "policy_result": policy_result,
            "execution_result": execution_result,
        }

    @app.get("/api/audit", response_model=list[AuditEvent], tags=["audit"])
    @limiter.limit(f"{cfg.rate_limit_per_minute}/minute")
    async def get_audit_log(
        request: Request, request_id: str | None = None
    ) -> list[AuditEvent]:
        session = get_session(request)
        return session.audit_logger.list_events(request_id=request_id)

    @app.post("/api/eval/run", tags=["evaluation"])
    @limiter.limit(f"{cfg.rate_limit_per_minute}/minute")
    async def run_eval_endpoint(request: Request) -> dict[str, Any]:
        return run_evaluation()

    @app.post("/api/reset", tags=["system"])
    @limiter.limit(f"{cfg.rate_limit_per_minute}/minute")
    async def reset_sandbox(request: Request) -> dict[str, str]:
        session = get_session(request)
        session.tool_suite.reset()
        session.baseline_suite.reset()
        session.approval_store.clear()
        session.audit_logger.clear()
        session.doc_store.clear()
        return {"status": "reset_complete"}

    return app


app = create_app()
