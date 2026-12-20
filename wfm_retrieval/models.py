from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


APPROVED_STATUSES = frozenset({"APPROVED", "APPROVED_WITH_SCOPE"})
BLOCKED_SOURCE_FLAGS = frozenset(
    {
        "PROMPT_INJECTION_SUSPECTED",
        "UNSAFE_MARKUP",
        "EXTERNAL_REFERENCE",
        "CACHED_FORMULA_ERROR",
    }
)


@dataclass(frozen=True)
class RetrievalFilters:
    """Optional filters applied after the mandatory approval gate."""

    topics: tuple[str, ...] = ()
    categories: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    knowledge_types: tuple[str, ...] = ()
    source_document_ids: tuple[str, ...] = ()
    source_files: tuple[str, ...] = ()
    source_types: tuple[str, ...] = ()
    sheet_names: tuple[str, ...] = ()
    section_contains: str = ""
    scope_keys: tuple[str, ...] = ()
    user_role: str = "LEARNER"
    sensitivity_ceiling: str = "NORMAL_USER"
    effective_from: str | None = None
    effective_to: str | None = None
    top_k: int = 5
    min_score: float = 0.30
    include_unapproved: bool = False

    @classmethod
    def from_value(cls, value: "RetrievalFilters | Mapping[str, Any] | None") -> "RetrievalFilters":
        if value is None:
            return cls()
        if isinstance(value, cls):
            return value
        if not isinstance(value, Mapping):
            raise TypeError("filters must be RetrievalFilters, a mapping, or None")

        def values(name: str) -> tuple[str, ...]:
            raw = value.get(name, ())
            if raw is None:
                return ()
            if isinstance(raw, str):
                raw = (raw,)
            return tuple(str(item) for item in raw if str(item).strip())

        top_k = int(value.get("top_k", 5))
        if top_k < 1 or top_k > 50:
            raise ValueError("top_k must be between 1 and 50")
        min_score = float(value.get("min_score", 0.30))
        if not 0.0 <= min_score <= 1.0:
            raise ValueError("min_score must be between 0 and 1")
        return cls(
            topics=values("topics"),
            categories=values("categories"),
            tags=values("tags"),
            knowledge_types=values("knowledge_types"),
            source_document_ids=values("source_document_ids"),
            source_files=values("source_files"),
            source_types=values("source_types"),
            sheet_names=values("sheet_names"),
            section_contains=str(value.get("section_contains", "") or ""),
            scope_keys=values("scope_keys"),
            user_role=str(value.get("user_role", "LEARNER") or "LEARNER"),
            sensitivity_ceiling=str(value.get("sensitivity_ceiling", "NORMAL_USER") or "NORMAL_USER"),
            effective_from=value.get("effective_from"),
            effective_to=value.get("effective_to"),
            top_k=top_k,
            min_score=min_score,
            include_unapproved=bool(value.get("include_unapproved", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "topics": list(self.topics),
            "categories": list(self.categories),
            "tags": list(self.tags),
            "knowledge_types": list(self.knowledge_types),
            "source_document_ids": list(self.source_document_ids),
            "source_files": list(self.source_files),
            "source_types": list(self.source_types),
            "sheet_names": list(self.sheet_names),
            "section_contains": self.section_contains,
            "scope_keys": list(self.scope_keys),
            "user_role": self.user_role,
            "sensitivity_ceiling": self.sensitivity_ceiling,
            "effective_from": self.effective_from,
            "effective_to": self.effective_to,
            "top_k": self.top_k,
            "min_score": self.min_score,
            "include_unapproved": self.include_unapproved,
        }


@dataclass(frozen=True)
class QueryPlan:
    original_question: str
    normalized_question: str
    tokens: tuple[str, ...]
    expanded_tokens: tuple[str, ...]
    operation: str
    exact_phrase: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_question": self.original_question,
            "normalized_question": self.normalized_question,
            "tokens": list(self.tokens),
            "expanded_tokens": list(self.expanded_tokens),
            "operation": self.operation,
            "exact_phrase": self.exact_phrase,
        }


@dataclass
class RetrievalResult:
    record: dict[str, Any]
    keyword_score: float
    semantic_score: float
    hybrid_score: float
    match_types: list[str] = field(default_factory=list)
    conflict_ids: list[str] = field(default_factory=list)

    @property
    def knowledge_version_id(self) -> str:
        return str(self.record.get("knowledge_version_id", ""))

    def to_dict(self) -> dict[str, Any]:
        return {
            "knowledge_item_id": self.record.get("knowledge_item_id"),
            "knowledge_version_id": self.record.get("knowledge_version_id"),
            "canonical_key": self.record.get("canonical_key"),
            "knowledge_type": self.record.get("knowledge_type"),
            "title": self.record.get("title"),
            "primary_topic": self.record.get("primary_topic"),
            "category": self.record.get("category"),
            "tags": list(self.record.get("tags", [])),
            "lifecycle_status": self.record.get("lifecycle_status"),
            "approval_status": self.record.get("approval_status"),
            "keyword_score": round(self.keyword_score, 6),
            "semantic_score": round(self.semantic_score, 6),
            "hybrid_score": round(self.hybrid_score, 6),
            "match_types": list(self.match_types),
            "conflict_ids": list(self.conflict_ids),
            "normalized_content": self.record.get("normalized_content", ""),
            "source_references": self.record.get("source_references", []),
        }


@dataclass
class EvidencePacket:
    question: str
    query: QueryPlan
    results: list[RetrievalResult]
    status: str
    reason: str
    conflict_ids: list[str] = field(default_factory=list)
    ambiguity: bool = False
    eligible_record_count: int = 0
    keyword_candidate_count: int = 0
    semantic_candidate_count: int = 0

    @property
    def sufficient(self) -> bool:
        return self.status == "ANSWERED"
