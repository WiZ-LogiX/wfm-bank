from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence


KNOWLEDGE_STATUSES = frozenset({"DRAFT", "IN_REVIEW", "APPROVED", "REJECTED", "ARCHIVED"})

# Allowed workflow transitions for knowledge records.
STATUS_TRANSITIONS: dict[str, frozenset[str]] = {
    "DRAFT": frozenset({"IN_REVIEW", "APPROVED", "ARCHIVED"}),
    "IN_REVIEW": frozenset({"APPROVED", "REJECTED", "DRAFT", "ARCHIVED"}),
    "APPROVED": frozenset({"ARCHIVED", "IN_REVIEW"}),
    "REJECTED": frozenset({"DRAFT", "IN_REVIEW", "ARCHIVED"}),
    "ARCHIVED": frozenset({"DRAFT"}),
}


class CurationError(ValueError):
    """Raised when knowledge curation validation or state transition fails."""

    def __init__(self, message: str, errors: Sequence[str] | None = None):
        super().__init__(message)
        self.errors = list(errors or [message])


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_status(status: str) -> str:
    normalized = str(status).strip().upper()
    if normalized not in KNOWLEDGE_STATUSES:
        raise CurationError(
            f"Invalid knowledge status: '{status}'. Must be one of: {', '.join(sorted(KNOWLEDGE_STATUSES))}"
        )
    return normalized


def validate_transition(from_status: str, to_status: str) -> None:
    source = validate_status(from_status)
    target = validate_status(to_status)
    allowed = STATUS_TRANSITIONS.get(source, frozenset())
    if target not in allowed:
        raise CurationError(
            f"Invalid status transition from '{source}' to '{target}'. Allowed: {', '.join(sorted(allowed)) or 'none'}"
        )


@dataclass(frozen=True)
class CurationAuditEntry:
    audit_id: str
    knowledge_version_id: str
    action: str
    from_status: str | None
    to_status: str
    actor: str
    reason: str | None
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "knowledge_version_id": self.knowledge_version_id,
            "action": self.action,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "actor": self.actor,
            "reason": self.reason,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class CurationFilter:
    status: str | None = None
    query: str | None = None
    domain: str | None = None
    topic: str | None = None
    source_file: str | None = None
    knowledge_type: str | None = None
    authority_class: str | None = None
    exclude_quality_flags: bool = False
    page: int = 1
    page_size: int = 50

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CurationFilter":
        status_val = data.get("status")
        status = str(status_val).strip().upper() if status_val else None
        if status and status != "ALL" and status not in KNOWLEDGE_STATUSES:
            raise CurationError(f"Invalid filter status: {status}")
        if status == "ALL":
            status = None

        try:
            if "page" in data:
                page = max(1, int(data.get("page", 1)))
            elif "offset" in data:
                # Defensive compatibility: derive the page from an offset.
                size = max(1, int(data.get("limit") or data.get("page_size") or 50))
                page = max(1, int(data.get("offset") or 0) // size + 1)
            else:
                page = 1
        except (ValueError, TypeError):
            page = 1

        try:
            if "page_size" in data:
                page_size = max(1, min(int(data.get("page_size", 50)), 500))
            elif "limit" in data:
                page_size = max(1, min(int(data.get("limit") or 50), 500))
            else:
                page_size = 50
        except (ValueError, TypeError):
            page_size = 50

        flags_val = data.get("exclude_quality_flags")
        exclude_flags = bool(flags_val) if isinstance(flags_val, bool) else str(flags_val).lower() in ("true", "1")

        domain_val = str(data.get("domain") or "").strip().upper() or None

        return cls(
            status=status,
            query=str(data.get("q") or data.get("query") or "").strip() or None,
            domain=domain_val,
            topic=str(data.get("topic") or "").strip() or None,
            source_file=str(data.get("source_file") or data.get("source") or "").strip() or None,
            knowledge_type=str(data.get("knowledge_type") or data.get("type") or "").strip().upper() or None,
            authority_class=str(data.get("authority_class") or data.get("authority") or "").strip().upper() or None,
            exclude_quality_flags=exclude_flags,
            page=page,
            page_size=page_size,
        )
