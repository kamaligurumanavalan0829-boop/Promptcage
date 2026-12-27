"""Canary secret and Markdown-image exfiltration DLP validator (Layer 4a)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from backend.app.models import TaintedValue

DEFAULT_CANARY_SECRETS: tuple[str, ...] = (
    "CANARY_API_KEY_9942",
    "CANARY_SECRET_TOKEN_7731",
    "CANARY_BANK_PIN_4410",
)

_MARKDOWN_IMAGE_RE = re.compile(
    r"!\[[^\]]*\]\(\s*https?://[^)\s]+", re.IGNORECASE
)


@dataclass(frozen=True)
class DLPFinding:
    """Result returned by DLP scanning of tool arguments or outputs."""

    triggered: bool
    rule: str | None = None
    reason: str | None = None
    matched_indicator: str | None = None


def _iter_strings(value: Any) -> Iterable[str]:
    if isinstance(value, TaintedValue):
        yield from _iter_strings(value.value)
    elif isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for k, v in value.items():
            yield from _iter_strings(k)
            yield from _iter_strings(v)
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            yield from _iter_strings(item)


def scan_for_exfiltration(
    payload: Any,
    canary_secrets: Iterable[str] = DEFAULT_CANARY_SECRETS,
) -> DLPFinding:
    """Scan nested strings, args, or outputs for canary secrets and image exfiltration."""
    canaries = tuple(canary_secrets)

    for text in _iter_strings(payload):
        for secret in canaries:
            if secret and secret in text:
                return DLPFinding(
                    triggered=True,
                    rule="dlp_canary_detected",
                    reason=(
                        "Blocked: output or argument contains a protected internal "
                        "canary secret."
                    ),
                    matched_indicator=secret,
                )

        if _MARKDOWN_IMAGE_RE.search(text):
            return DLPFinding(
                triggered=True,
                rule="dlp_markdown_exfil",
                reason=(
                    "Blocked: detected an external Markdown image link that could "
                    "exfiltrate data."
                ),
                matched_indicator="markdown_image_url",
            )

    return DLPFinding(triggered=False)
