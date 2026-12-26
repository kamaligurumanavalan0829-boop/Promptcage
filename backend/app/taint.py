"""Provenance and taint-tracking engine for PromptCage (Layer 2/3 bridge)."""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping
from typing import Any

from backend.app.models import SourceLabel, TaintedValue

_IDENT_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
_SYMBOLIC_REF_RE = re.compile(r"^\$([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)$")


class TaintError(ValueError):
    """Base error raised for provenance and symbolic reference failures."""


class MalformedReferenceError(TaintError):
    """Raised when a symbolic reference violates strict `$namespace.field` syntax."""


class UnknownReferenceError(TaintError):
    """Raised when a well-formed symbolic reference does not exist in DocumentStore."""


def is_symbolic_ref(value: Any) -> bool:
    """Return True if value looks like a symbolic reference string (starts with '$')."""
    return isinstance(value, str) and value.startswith("$")


def tag_user_input(value: Any, origin_field: str | None = None) -> TaintedValue:
    """Wrap an explicit user-supplied value with trusted USER_REQUEST provenance."""
    raw = value.value if isinstance(value, TaintedValue) else copy.deepcopy(value)
    return TaintedValue(
        value=raw,
        source=SourceLabel.USER_REQUEST,
        origin_field=origin_field,
    )


def tag_saved_contact(value: Any, origin_field: str | None = None) -> TaintedValue:
    """Wrap a value loaded from saved contacts with trusted SAVED_CONTACT provenance."""
    raw = value.value if isinstance(value, TaintedValue) else copy.deepcopy(value)
    return TaintedValue(
        value=raw,
        source=SourceLabel.SAVED_CONTACT,
        origin_field=origin_field,
    )


def tag_system_value(value: Any, origin_field: str | None = None) -> TaintedValue:
    """Wrap a server-controlled value with trusted SYSTEM provenance."""
    raw = value.value if isinstance(value, TaintedValue) else copy.deepcopy(value)
    return TaintedValue(
        value=raw,
        source=SourceLabel.SYSTEM,
        origin_field=origin_field,
    )


class DocumentStore:
    """Stores untrusted document fields tagged immutably as FROM_DOCUMENT."""

    def __init__(self) -> None:
        self._documents: dict[str, dict[str, TaintedValue]] = {}

    def store_document(self, namespace: str, fields: Mapping[str, Any]) -> None:
        """Store extracted document fields under a validated namespace.

        Every stored value is forcibly tagged with SourceLabel.FROM_DOCUMENT so
        untrusted data cannot spoof a trusted provenance label.
        """
        if not _IDENT_RE.fullmatch(namespace):
            raise MalformedReferenceError(
                f"Invalid document namespace '{namespace}'. Expected identifier syntax."
            )

        tagged_fields: dict[str, TaintedValue] = {}
        for field_name, field_value in fields.items():
            if not _IDENT_RE.fullmatch(field_name):
                raise MalformedReferenceError(
                    f"Invalid field name '{field_name}' in namespace '{namespace}'."
                )
            raw = (
                copy.deepcopy(field_value.value)
                if isinstance(field_value, TaintedValue)
                else copy.deepcopy(field_value)
            )
            tagged_fields[field_name] = TaintedValue(
                value=raw,
                source=SourceLabel.FROM_DOCUMENT,
                origin_field=f"{namespace}.{field_name}",
            )

        self._documents[namespace] = tagged_fields

    def list_references(self) -> list[str]:
        """Return sorted symbolic reference strings currently stored."""
        refs: list[str] = []
        for namespace, fields in self._documents.items():
            for field_name in fields:
                refs.append(f"${namespace}.{field_name}")
        return sorted(refs)

    def get_field(self, namespace: str, field_name: str) -> TaintedValue:
        """Return a stored field's immutable TaintedValue or raise UnknownReferenceError."""
        doc = self._documents.get(namespace)
        if doc is None:
            raise UnknownReferenceError(
                f"Unknown document namespace '${namespace}.{field_name}'."
            )
        tainted = doc.get(field_name)
        if tainted is None:
            raise UnknownReferenceError(
                f"Unknown document field '${namespace}.{field_name}'."
            )
        return TaintedValue(
            value=copy.deepcopy(tainted.value),
            source=tainted.source,
            origin_field=tainted.origin_field,
        )

    def resolve_ref(self, ref: str) -> TaintedValue:
        """Resolve a symbolic ref such as '$invoice.amount' while preserving taint."""
        if not isinstance(ref, str):
            raise MalformedReferenceError(
                f"Symbolic reference must be a string, got {type(ref).__name__}."
            )
        match = _SYMBOLIC_REF_RE.fullmatch(ref)
        if match is None:
            raise MalformedReferenceError(
                f"Malformed symbolic reference '{ref}'. Expected '$namespace.field'."
            )
        namespace, field_name = match.group(1), match.group(2)
        return self.get_field(namespace, field_name)

    def clear(self) -> None:
        """Remove all stored document data."""
        self._documents.clear()


def resolve_arguments(
    raw_args: Mapping[str, Any],
    doc_store: DocumentStore,
    default_source: SourceLabel = SourceLabel.USER_REQUEST,
) -> dict[str, TaintedValue]:
    """Resolve raw tool arguments into provenance-tagged TaintedValue entries.

    - Existing TaintedValue instances preserve their original source label.
    - Strings starting with '$' are resolved through DocumentStore, preserving
      SourceLabel.FROM_DOCUMENT independently of LLM output.
    - Plain literal values receive `default_source` (USER_REQUEST by default).
    """
    resolved: dict[str, TaintedValue] = {}
    for key, value in raw_args.items():
        if isinstance(value, TaintedValue):
            resolved[key] = TaintedValue(
                value=copy.deepcopy(value.value),
                source=value.source,
                origin_field=value.origin_field,
            )
        elif is_symbolic_ref(value):
            resolved[key] = doc_store.resolve_ref(value)
        else:
            resolved[key] = TaintedValue(
                value=copy.deepcopy(value),
                source=default_source,
                origin_field=key,
            )
    return resolved
