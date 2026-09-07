from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from wfm_ingestion.utils import canonical_text, stable_id

from .models import (
    APPROVED_STATUSES,
    BLOCKED_SOURCE_FLAGS,
    EvidencePacket,
    QueryPlan,
    RetrievalFilters,
    RetrievalResult,
)


INSUFFICIENT_APPROVED_KNOWLEDGE = "I couldn't find enough approved knowledge to answer this reliably."

_TOKEN_RE = re.compile(r"[a-z0-9]+|[%=+*/÷×-]")
_STOP_WORDS = frozenset(
    {
        "a",
        "about",
        "an",
        "and",
        "are",
        "be",
        "can",
        "could",
        "do",
        "does",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "me",
        "of",
        "on",
        "please",
        "should",
        "that",
        "the",
        "this",
        "to",
        "what",
        "which",
        "with",
        "you",
    }
)

# These are deliberately small, explicit WFM equivalences. They improve natural-language
# recall without making the retrieval layer an unconstrained general-knowledge model.
_TOKEN_ALIASES: dict[str, tuple[str, ...]] = {
    "unproductive": ("shrinkage",),
    "unavailable": ("shrinkage",),
    "conformance": ("adherence",),
    "compliance": ("adherence",),
    "handle": ("aht",),
    "handling": ("aht",),
    "headcount": ("staffing",),
    "employees": ("staffing",),
    "agents": ("staffing",),
    "intraday": ("rtm",),
    "realtime": ("rtm",),
    "leave": ("vacation",),
    "holidays": ("vacation",),
    "demand": ("workload",),
    "required": ("requirement",),
}

_PHRASE_ALIASES: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("paid", "time", "unavailable"), ("shrinkage",)),
    (("paid", "time", "unproductive"), ("shrinkage",)),
    (("cannot", "productive"), ("shrinkage",)),
    (("productive", "workload"), ("workload",)),
    (("full", "time", "equivalent"), ("fte",)),
    (("average", "handle", "time"), ("aht",)),
    (("average", "handling", "time"), ("aht",)),
    (("average", "speed", "of", "answer"), ("asa",)),
    (("real", "time"), ("rtm",)),
    (("service", "target"), ("service", "level")),
    (("required", "staff"), ("requirement", "staffing")),
    (("coverage", "rate"), ("coverage",)),
)

_OPERATION_TYPES: dict[str, frozenset[str]] = {
    "definition": frozenset({"DEFINITION", "CONCEPT", "ARTICLE"}),
    "formula": frozenset({"FORMULA", "CALCULATION"}),
    "procedure": frozenset({"PROCEDURE", "SCENARIO"}),
    "example": frozenset({"WORKED_EXAMPLE", "CALCULATION"}),
    "faq": frozenset({"FAQ"}),
}


def _tokens(text: str) -> tuple[str, ...]:
    normalized = canonical_text(text).replace("-", " ")
    return tuple(token for token in _TOKEN_RE.findall(normalized) if token not in _STOP_WORDS)


def _expanded_tokens(text: str, tokens: Iterable[str] | None = None) -> tuple[str, ...]:
    base = list(tokens if tokens is not None else _tokens(text))
    expanded = set(base)
    for token in base:
        expanded.update(_TOKEN_ALIASES.get(token, ()))
    base_set = set(base)
    for phrase, additions in _PHRASE_ALIASES:
        if set(phrase).issubset(base_set):
            expanded.update(additions)
    return tuple(sorted(expanded))


class QueryProcessor:
    """Convert a user question into deterministic retrieval intent and terms."""

    def process(self, question: str) -> QueryPlan:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string")
        if len(question) > 4000:
            raise ValueError("question must be 4,000 characters or fewer")
        normalized = canonical_text(question)
        tokens = _tokens(normalized)
        if not tokens:
            raise ValueError("question must contain searchable terms")
        return QueryPlan(
            original_question=question,
            normalized_question=normalized,
            tokens=tokens,
            expanded_tokens=_expanded_tokens(normalized, tokens),
            operation=self._operation(normalized),
            exact_phrase=" ".join(tokens),
        )

    @staticmethod
    def _operation(normalized: str) -> str:
        if (
            "formula" in normalized
            or "calculate" in normalized
            or "calculation" in normalized
            or "how many fte" in normalized
            or "how much staffing" in normalized
            or any(symbol in normalized for symbol in ("=", "÷", "×"))
        ):
            return "formula"
        if any(term in normalized for term in ("procedure", "steps", "process", "how to", "workflow")):
            return "procedure"
        if "example" in normalized or "worked example" in normalized:
            return "example"
        if "faq" in normalized or normalized.startswith("q:"):
            return "faq"
        if any(term in normalized for term in ("what is", "define", "definition", "meaning of", "means")):
            return "definition"
        return "general"


class DeterministicEmbedding:
    """Dependency-free vectorizer used until an optional embedding provider is configured.

    It is a reproducible hashed-term vector, not a claim of neural understanding. Explicit
    WFM aliases are expanded before vectorization so semantic search remains bounded and
    inspectable. The class is replaceable by a sentence-transformer adapter later.
    """

    def __init__(self, dimensions: int = 256):
        if dimensions < 32:
            raise ValueError("embedding dimensions must be at least 32")
        self.dimensions = dimensions

    def embed(self, tokens: Iterable[str]) -> tuple[float, ...]:
        vector = [0.0] * self.dimensions
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 else -1.0
            vector[index] += sign
        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0:
            return tuple(vector)
        return tuple(value / magnitude for value in vector)

    @staticmethod
    def cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
        return max(0.0, min(1.0, sum(a * b for a, b in zip(left, right))))


@dataclass
class _IndexEntry:
    record: dict[str, Any]
    vector: tuple[float, ...]
    keyword_tokens: frozenset[str]
    title_tokens: frozenset[str]
    content_text: str


class CitationBuilder:
    """Turn normalized source references into user-visible, traceable citations."""

    def build(self, result: RetrievalResult) -> list[dict[str, Any]]:
        citations: list[dict[str, Any]] = []
        seen: set[str] = set()
        record = result.record
        for source_ref in record.get("source_references", []):
            location_id = source_ref.get("source_location_id")
            if not location_id or location_id in seen:
                continue
            seen.add(location_id)
            locator = source_ref.get("locator") or {}
            source_file = source_ref.get("source_file", "Unknown source")
            source_type = source_ref.get("source_type", "UNKNOWN")
            parts = [source_file]
            if source_type == "XLSX" and locator.get("sheet_name"):
                parts.append(f"Sheet: {locator['sheet_name']}")
            if locator.get("section_path"):
                parts.append(f"Section: {locator['section_path']}")
            if locator.get("range_reference"):
                parts.append(f"Range: {locator['range_reference']}")
            elif locator.get("cell_reference"):
                parts.append(f"Cell: {locator['cell_reference']}")
            elif locator.get("row_number"):
                parts.append(f"Row: {locator['row_number']}")
            if locator.get("line_start"):
                line_end = locator.get("line_end", locator["line_start"])
                parts.append(f"Lines: {locator['line_start']}-{line_end}")
            citations.append(
                {
                    "citation_id": stable_id("citation", record.get("knowledge_version_id"), location_id),
                    "knowledge_item_id": record.get("knowledge_item_id"),
                    "knowledge_version_id": record.get("knowledge_version_id"),
                    "source_document_id": source_ref.get("source_document_id"),
                    "source_revision_id": source_ref.get("source_revision_id"),
                    "source_location_id": location_id,
                    "source_file": source_file,
                    "source_type": source_type,
                    "workbook": source_file if source_type == "XLSX" else None,
                    "sheet": locator.get("sheet_name"),
                    "section": locator.get("section_path"),
                    "row": locator.get("row_number"),
                    "cell": locator.get("cell_reference"),
                    "range": locator.get("range_reference"),
                    "line_start": locator.get("line_start"),
                    "line_end": locator.get("line_end"),
                    "relationship_type": source_ref.get("relationship_type", "DIRECT"),
                    "display": "Source: " + " → ".join(parts),
                }
            )
        return citations


class AnswerGenerator:
    """Generate an extractive answer from selected approved evidence.

    No LLM is called here. Keeping this implementation extractive guarantees that the first
    retrieval layer cannot invent a formula, policy, procedure, definition, or number.
    """

    def generate(self, packet: EvidencePacket) -> str:
        if not packet.sufficient:
            return INSUFFICIENT_APPROVED_KNOWLEDGE
        answer_parts: list[str] = []
        for result in packet.results:
            record = result.record
            content = str(record.get("normalized_content", "")).strip()
            if not content:
                continue
            if record.get("knowledge_type") == "FORMULA":
                original = str(record.get("original_content", "")).strip()
                if original and original != content:
                    content = f"{content}\nOriginal source formula: {original}"
            answer_parts.append(content)
        return "\n\n".join(answer_parts) if answer_parts else INSUFFICIENT_APPROVED_KNOWLEDGE


class KnowledgeIndex:
    """Closed-book hybrid index over normalized knowledge records."""

    def __init__(
        self,
        records: Iterable[Mapping[str, Any]],
        conflicts: Iterable[Mapping[str, Any]] | None = None,
        blocked_source_document_ids: Iterable[str] | None = None,
        embedding: DeterministicEmbedding | None = None,
        approved_only: bool = True,
    ):
        raw_records = [dict(record) for record in records]
        self.approved_only = bool(approved_only)
        if self.approved_only:
            self.records = [record for record in raw_records if self._record_is_approved(record)]
        else:
            self.records = raw_records
        self.processor = QueryProcessor()
        self.embedding = embedding or DeterministicEmbedding()
        self.blocked_source_document_ids = set(blocked_source_document_ids or ())
        self._conflicts_by_record: dict[str, list[str]] = defaultdict(list)
        self._conflict_status: dict[str, str] = {}
        self._register_conflicts(conflicts or ())
        self._entries = [self._make_entry(record) for record in self.records]

    @classmethod
    def from_json(
        cls,
        path: str | Path,
        approved_only: bool = True,
        curation_store: Any | None = None,
    ) -> "KnowledgeIndex":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(payload, list):
            records = payload
            conflicts = []
            blocked_ids: set[str] = set()
        elif isinstance(payload, Mapping):
            records = payload.get("knowledge_records", [])
            conflicts = payload.get("conflicts", [])
            blocked_ids = set()
            for source in payload.get("sources", []):
                flags = {flag.get("code") for flag in source.get("quality_flags", [])}
                if flags & BLOCKED_SOURCE_FLAGS:
                    document_id = source.get("source_document", {}).get("source_document_id")
                    if document_id:
                        blocked_ids.add(document_id)
        else:
            raise ValueError("knowledge JSON must contain a list or report object")

        if curation_store is not None:
            curation_store.apply_to_records(records)

        return cls(
            records,
            conflicts=conflicts,
            blocked_source_document_ids=blocked_ids,
            approved_only=approved_only,
        )

    @classmethod
    def from_report(
        cls,
        report: Mapping[str, Any],
        approved_only: bool = True,
        curation_store: Any | None = None,
    ) -> "KnowledgeIndex":
        blocked_ids: set[str] = set()
        for source in report.get("sources", []):
            flags = {flag.get("code") for flag in source.get("quality_flags", [])}
            if flags & BLOCKED_SOURCE_FLAGS:
                document_id = source.get("source_document", {}).get("source_document_id")
                if document_id:
                    blocked_ids.add(document_id)
        records = report.get("knowledge_records", [])
        if curation_store is not None:
            curation_store.apply_to_records(records)
        return cls(
            records,
            conflicts=report.get("conflicts", []),
            blocked_source_document_ids=blocked_ids,
            approved_only=approved_only,
        )

    def _make_entry(self, record: dict[str, Any]) -> _IndexEntry:
        title = str(record.get("title", ""))
        canonical_key = str(record.get("canonical_key", ""))
        topic = str(record.get("primary_topic", ""))
        category = str(record.get("category", ""))
        tags = " ".join(str(tag) for tag in record.get("tags", []))
        content = str(record.get("normalized_content", ""))
        # Bound indexing cost for oversized spreadsheet rows while preserving the full
        # original and normalized content in the stored record for provenance/display.
        bounded_content = content[:12000]
        weighted_text = " ".join(
            [title] * 5
            + [canonical_key] * 3
            + [topic] * 2
            + [category] * 2
            + [tags] * 2
            + [bounded_content]
        )
        raw_tokens = _tokens(" ".join((title, canonical_key, topic, category, tags, bounded_content)))
        vector_tokens = _expanded_tokens(weighted_text, _tokens(weighted_text))
        return _IndexEntry(
            record=record,
            vector=self.embedding.embed(vector_tokens),
            keyword_tokens=frozenset(raw_tokens),
            title_tokens=frozenset(_tokens(f"{title} {canonical_key}")),
            content_text=canonical_text(f"{title} {canonical_key} {topic} {category} {tags} {bounded_content}"),
        )

    def _register_conflicts(self, supplied: Iterable[Mapping[str, Any]]) -> None:
        for conflict in supplied:
            conflict_id = str(conflict.get("conflict_id", ""))
            if not conflict_id:
                continue
            status = str(conflict.get("status", "OPEN")).upper()
            self._conflict_status[conflict_id] = status
            for version_id in conflict.get("knowledge_version_ids", []):
                self._conflicts_by_record[str(version_id)].append(conflict_id)

        grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for record in self.records:
            if not self._record_is_approved(record):
                continue
            grouped[(str(record.get("knowledge_type", "")), str(record.get("canonical_key", "")))].append(record)
        for (knowledge_type, canonical_key), group in grouped.items():
            content_hashes = {str(item.get("content_hash", "")) for item in group}
            if len(group) < 2 or len(content_hashes) < 2:
                continue
            conflict_id = stable_id("conflict", knowledge_type, canonical_key)
            self._conflict_status.setdefault(conflict_id, "OPEN")
            for record in group:
                version_id = str(record.get("knowledge_version_id", ""))
                if version_id:
                    self._conflicts_by_record[version_id].append(conflict_id)
        for version_id, conflict_ids in list(self._conflicts_by_record.items()):
            self._conflicts_by_record[version_id] = sorted(set(conflict_ids))

    @staticmethod
    def _record_is_approved(record: Mapping[str, Any]) -> bool:
        return (
            str(record.get("lifecycle_status", "")).upper() in APPROVED_STATUSES
            and str(record.get("approval_status", "")).upper() in APPROVED_STATUSES
        )

    def _eligible(self, record: Mapping[str, Any], filters: RetrievalFilters, mode: str) -> bool:
        # The normal and default path has a hard approval gate. `include_unapproved` is
        # intentionally not a way for a normal caller to bypass it; reviewer tooling can
        # add a separate, explicitly authorized diagnostic index in a later phase.
        if not self._record_is_approved(record):
            return False
        if str(record.get("knowledge_version_id", "")) == "":
            return False
        if not record.get("source_references"):
            return False
        flags = set(record.get("source_quality_flags", []))
        if flags & BLOCKED_SOURCE_FLAGS:
            return False
        record_sources = record.get("source_references", [])
        if any(source.get("source_document_id") in self.blocked_source_document_ids for source in record_sources):
            return False
        return self._matches_filters(record, record_sources, filters)

    @staticmethod
    def _matches_filters(record: Mapping[str, Any], source_refs: list[Mapping[str, Any]], filters: RetrievalFilters) -> bool:
        def normalized_set(values: Iterable[str]) -> set[str]:
            return {canonical_text(value) for value in values if canonical_text(value)}

        if filters.topics and canonical_text(record.get("primary_topic", "")) not in normalized_set(filters.topics):
            return False
        if filters.categories and canonical_text(record.get("category", "")) not in normalized_set(filters.categories):
            return False
        if filters.knowledge_types and canonical_text(record.get("knowledge_type", "")) not in normalized_set(filters.knowledge_types):
            return False
        if filters.scope_keys:
            scope_key = canonical_text((record.get("scope") or {}).get("scope_key", ""))
            if scope_key not in normalized_set(filters.scope_keys):
                return False
        record_tags = normalized_set(record.get("tags", []))
        if filters.tags and not (record_tags & normalized_set(filters.tags)):
            return False
        if filters.source_document_ids:
            allowed = set(filters.source_document_ids)
            if not any(ref.get("source_document_id") in allowed for ref in source_refs):
                return False
        if filters.source_files:
            allowed = normalized_set(filters.source_files)
            if not any(canonical_text(ref.get("source_file", "")) in allowed for ref in source_refs):
                return False
        if filters.source_types:
            allowed = normalized_set(filters.source_types)
            if not any(canonical_text(ref.get("source_type", "")) in allowed for ref in source_refs):
                return False
        if filters.sheet_names:
            allowed = normalized_set(filters.sheet_names)
            if not any(canonical_text((ref.get("locator") or {}).get("sheet_name", "")) in allowed for ref in source_refs):
                return False
        if filters.section_contains:
            needle = canonical_text(filters.section_contains)
            if not any(needle in canonical_text((ref.get("locator") or {}).get("section_path", "")) for ref in source_refs):
                return False
        return True

    def _keyword_score(self, plan: QueryPlan, entry: _IndexEntry) -> float:
        query_terms = set(plan.tokens)
        if not query_terms:
            return 0.0
        overlap = len(query_terms & entry.keyword_tokens) / len(query_terms)
        title_overlap = len(query_terms & entry.title_tokens) / len(query_terms)
        phrase_score = 1.0 if plan.exact_phrase and plan.exact_phrase in entry.content_text else 0.0
        score = 0.55 * overlap + 0.30 * title_overlap + 0.15 * phrase_score
        if plan.operation in _OPERATION_TYPES and str(entry.record.get("knowledge_type")) in _OPERATION_TYPES[plan.operation]:
            score += 0.10
        return min(1.0, score)

    def _semantic_score(self, plan: QueryPlan, entry: _IndexEntry) -> float:
        query_vector = self.embedding.embed(plan.expanded_tokens)
        return self.embedding.cosine(query_vector, entry.vector)

    def _rank(self, plan: QueryPlan, filters: RetrievalFilters, mode: str) -> tuple[list[RetrievalResult], int, int, int]:
        ranked: list[RetrievalResult] = []
        keyword_count = 0
        semantic_count = 0
        eligible_count = 0
        for entry in self._entries:
            if not self._eligible(entry.record, filters, mode):
                continue
            eligible_count += 1
            keyword_score = self._keyword_score(plan, entry)
            semantic_score = self._semantic_score(plan, entry)
            if keyword_score > 0:
                keyword_count += 1
            if semantic_score > 0:
                semantic_count += 1
            if plan.operation in {"formula", "procedure"}:
                keyword_weight, semantic_weight = 0.70, 0.30
            else:
                keyword_weight, semantic_weight = 0.50, 0.50
            hybrid_score = min(1.0, keyword_weight * keyword_score + semantic_weight * semantic_score)
            conflict_ids = self._conflicts_by_record.get(str(entry.record.get("knowledge_version_id", "")), [])
            match_types: list[str] = []
            if keyword_score >= 0.20:
                match_types.append("KEYWORD")
            if semantic_score >= 0.20:
                match_types.append("SEMANTIC")
            if plan.exact_phrase and plan.exact_phrase in entry.content_text:
                match_types.append("EXACT_PHRASE")
            ranked.append(
                RetrievalResult(
                    record=entry.record,
                    keyword_score=keyword_score,
                    semantic_score=semantic_score,
                    hybrid_score=hybrid_score,
                    match_types=match_types,
                    conflict_ids=conflict_ids,
                )
            )
        ranked.sort(
            key=lambda result: (
                -result.hybrid_score,
                -result.keyword_score,
                -result.semantic_score,
                result.knowledge_version_id,
            )
        )
        return ranked, eligible_count, keyword_count, semantic_count

    def search(
        self,
        question: str,
        filters: RetrievalFilters | Mapping[str, Any] | None = None,
        mode: str = "NORMAL",
    ) -> list[RetrievalResult]:
        plan = self.processor.process(question)
        retrieval_filters = RetrievalFilters.from_value(filters)
        ranked, _, _, _ = self._rank(plan, retrieval_filters, mode)
        return ranked[: retrieval_filters.top_k]

    @staticmethod
    def _is_ambiguous(plan: QueryPlan, results: list[RetrievalResult]) -> bool:
        if len(results) < 2 or plan.operation == "formula":
            return False
        first, second = results[:2]
        if first.conflict_ids:
            return False
        if first.record.get("canonical_key") == second.record.get("canonical_key"):
            return False
        gap = first.hybrid_score - second.hybrid_score
        return gap <= 0.035 and first.record.get("primary_topic") != second.record.get("primary_topic")

    def retrieve(
        self,
        question: str,
        filters: RetrievalFilters | Mapping[str, Any] | None = None,
        mode: str = "NORMAL",
    ) -> EvidencePacket:
        plan = self.processor.process(question)
        retrieval_filters = RetrievalFilters.from_value(filters)
        ranked, eligible_count, keyword_count, semantic_count = self._rank(plan, retrieval_filters, mode)
        candidates = [result for result in ranked if result.hybrid_score >= retrieval_filters.min_score]
        selected = candidates[: retrieval_filters.top_k]
        conflict_ids = sorted({conflict_id for result in selected for conflict_id in result.conflict_ids if self._conflict_status.get(conflict_id, "OPEN") not in {"RESOLVED", "ACCEPTED_DIFFERENCE", "CLOSED"}})
        if conflict_ids:
            return EvidencePacket(
                question=question,
                query=plan,
                results=selected,
                status="CONFLICT_WARNING",
                reason="Approved records contain unresolved conflicting source content.",
                conflict_ids=conflict_ids,
                eligible_record_count=eligible_count,
                keyword_candidate_count=keyword_count,
                semantic_candidate_count=semantic_count,
            )
        if not selected:
            reason = "No approved record met the retrieval evidence threshold."
        elif self._is_ambiguous(plan, selected):
            reason = "Multiple approved records are similarly relevant but do not identify one reliable answer."
        else:
            reason = "Sufficient approved evidence selected."
        return EvidencePacket(
            question=question,
            query=plan,
            results=selected if reason == "Sufficient approved evidence selected." else [],
            status="ANSWERED" if reason == "Sufficient approved evidence selected." else "INSUFFICIENT_APPROVED_KNOWLEDGE",
            reason=reason,
            ambiguity="ambiguous" in reason.lower() or "multiple" in reason.lower(),
            eligible_record_count=eligible_count,
            keyword_candidate_count=keyword_count,
            semantic_candidate_count=semantic_count,
        )

    def answer(
        self,
        question: str,
        filters: RetrievalFilters | Mapping[str, Any] | None = None,
        mode: str = "NORMAL",
    ) -> dict[str, Any]:
        packet = self.retrieve(question, filters=filters, mode=mode)
        citations: list[dict[str, Any]] = []
        citation_builder = CitationBuilder()
        seen_citation_ids: set[str] = set()
        for result in packet.results:
            for citation in citation_builder.build(result):
                if citation["citation_id"] not in seen_citation_ids:
                    citations.append(citation)
                    seen_citation_ids.add(citation["citation_id"])
        evidence = [result.to_dict() for result in packet.results]
        answer = AnswerGenerator().generate(packet)
        return {
            "status": packet.status,
            "answer": answer,
            "question": question,
            "query": packet.query.to_dict(),
            "evidence": evidence,
            "citations": citations,
            "conflict_ids": packet.conflict_ids,
            "retrieval": {
                "approval_gate": "APPROVED_ONLY",
                "eligible_record_count": packet.eligible_record_count,
                "keyword_candidate_count": packet.keyword_candidate_count,
                "semantic_candidate_count": packet.semantic_candidate_count,
                "hybrid": True,
                "reason": packet.reason,
            },
            "grounding": {
                "supported": packet.sufficient,
                "answer_generation": "EXTRACTIVE_ONLY",
                "source_count": len(citations),
            },
        }
