from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from wfm_ingestion.utils import canonical_text, stable_id

from wfm_retrieval.chunking import chunk_record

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


class SentenceTransformerAdapter:
    """Sentence Transformers embedding adapter for production semantic retrieval.

    Wraps a `sentence-transformers` model behind the same interface as
    `DeterministicEmbedding`, enabling drop-in replacement. Records embedding model
    identity per `RAG_ARCHITECTURE.md §9.2` so the index can be versioned and rebuilt.

    Falls back gracefully if the sentence-transformers package or model is not
    available, returning a zero vector with a logged warning rather than crashing.
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        dimensions: int | None = None,
    ):
        self.model_name = model_name
        self._model = None
        self._embedding_dim: int | None = None
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(model_name)
            # Get embedding dimension by encoding a probe string
            probe = self._model.encode(["__probe__"], convert_to_numpy=True)
            self._embedding_dim = int(probe.shape[1])
            if dimensions is not None and self._embedding_dim != dimensions:
                raise ValueError(
                    f"Model {model_name} has dimension {self._embedding_dim}, "
                    f"but requested dimensions={dimensions}"
                )
        except Exception as exc:  # noqa: BLE001 - degradation path
            import logging

            logging.getLogger(__name__).warning(
                "SentenceTransformerAdapter could not load model %s: %s. "
                "Falling back to deterministic hashing embeddings.",
                model_name,
                exc,
            )
            self._model = None
            self._embedding_dim = dimensions or 256

    @property
    def dimensions(self) -> int:
        return self._embedding_dim or 256

    @property
    def model_identity(self) -> dict[str, str]:
        """Return embedding model identity per RAG_ARCHITECTURE.md §9.2."""
        return {
            "embedding_model_id": self.model_name,
            "model_revision": "1.0",
            "dimension": str(self.dimensions),
            "distance_metric": "cosine",
            "normalization_policy": "L2-normalized cosine",
            "query_document_encoding_policy": "same-encoder",
            "chunking_policy_version": "1.0",
            "knowledge_snapshot": "2026-12-20",
        }

    def embed(self, tokens: Iterable[str]) -> tuple[float, ...]:
        """Embed a list of tokens into a dense vector.

        Joins tokens into a single text string for the sentence transformer,
        then L2-normalizes the result for cosine similarity.
        """
        token_list = list(tokens)
        text = " ".join(token_list)

        if self._model is None:
            # Degradation fallback: deterministic hashed embedding
            vector = [0.0] * self.dimensions
            for token in token_list:
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "big") % self.dimensions
                sign = 1.0 if digest[4] % 2 else -1.0
                vector[index] += sign
            magnitude = math.sqrt(sum(value * value for value in vector))
            if magnitude == 0:
                return tuple(vector)
            return tuple(value / magnitude for value in vector)

        try:
            import numpy as np

            embedding = self._model.encode([text], convert_to_numpy=True)[0]
            embedding = embedding.astype(np.float64)
            magnitude = float(np.linalg.norm(embedding))
            if magnitude == 0:
                return tuple(0.0 for _ in embedding)
            return tuple(float(value / magnitude) for value in embedding)
        except Exception:  # noqa: BLE001 - degradation path
            vector = [0.0] * self.dimensions
            for token in token_list:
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
    chunk_id: str = ""
    chunk_index: int = 0
    chunk_type: str = ""
    chunk_text: str = ""
    title_sequence: tuple[str, ...] = ()


class CitationBuilder:
    """Turn normalized source references into user-visible, traceable citations."""

    def build(self, result: RetrievalResult) -> list[dict[str, Any]]:
        citations: list[dict[str, Any]] = []
        seen: set[str] = set()
        record = result.record
        for source_ref in record.get("source_references", []):
            location_id = source_ref.get("source_location_id")
            doc_id = source_ref.get("source_document_id", "")
            rev_id = source_ref.get("source_revision_id", "")
            dedupe_key = location_id or f"{doc_id}:{rev_id}:{source_ref.get('locator', {})}"
            if not dedupe_key or dedupe_key in seen:
                continue
            seen.add(dedupe_key)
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
                    "citation_id": stable_id("citation", record.get("knowledge_version_id"), dedupe_key),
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
                    "location_unresolved": location_id is None,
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
        chunk_enabled: bool = False,
    ):
        raw_records = [dict(record) for record in records]
        self.approved_only = bool(approved_only)
        if self.approved_only:
            self.records = [record for record in raw_records if self._record_is_approved(record)]
        else:
            self.records = raw_records
        self.processor = QueryProcessor()
        self.embedding = embedding or SentenceTransformerAdapter()
        self.blocked_source_document_ids = set(blocked_source_document_ids or ())
        self._conflicts_by_record: dict[str, list[str]] = defaultdict(list)
        self._conflict_status: dict[str, str] = {}
        self._conflicts: dict[str, dict[str, Any]] = {}
        self._register_conflicts(conflicts or ())
        self.chunk_enabled = bool(chunk_enabled)
        if self.chunk_enabled:
            self._entries = self._make_chunk_entries(self.records)
        else:
            self._entries = [self._make_entry(record) for record in self.records]
        # Document frequency for IDF-weighted keyword scoring
        self._doc_freq: Counter[str] = Counter()
        for entry in self._entries:
            for token in entry.keyword_tokens:
                self._doc_freq[token] += 1

    @classmethod
    def from_json(
        cls,
        path: str | Path,
        approved_only: bool = True,
        curation_store: Any | None = None,
        chunk_enabled: bool = False,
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
            records = curation_store.apply_to_records(records)

        return cls(
            records,
            conflicts=conflicts,
            blocked_source_document_ids=blocked_ids,
            approved_only=approved_only,
            chunk_enabled=chunk_enabled,
        )

    @classmethod
    def from_report(
        cls,
        report: Mapping[str, Any],
        approved_only: bool = True,
        curation_store: Any | None = None,
        chunk_enabled: bool = False,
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
            records = curation_store.apply_to_records(records)
        return cls(
            records,
            conflicts=report.get("conflicts", []),
            blocked_source_document_ids=blocked_ids,
            approved_only=approved_only,
            chunk_enabled=chunk_enabled,
        )

    def _make_entry(
        self,
        record: dict[str, Any],
        chunk: dict[str, Any] | None = None,
    ) -> _IndexEntry:
        if chunk is None:
            title = str(record.get("title", ""))
            content = str(record.get("normalized_content", ""))
        else:
            title = str(chunk.get("title", "") or record.get("title", ""))
            content = str(chunk.get("content", "") or record.get("normalized_content", ""))
        canonical_key = str(record.get("canonical_key", ""))
        topic = str(record.get("primary_topic", ""))
        category = str(record.get("category", ""))
        tags = " ".join(str(tag) for tag in record.get("tags", []))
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
        # Title for the subject-match signal: drop parenthetical cross-references
        # (e.g. "(vs. Utilization)", "(Line M)") but keep every remaining word,
        # so "Scheduled Hours Net (Line M) & Gross (Line O)" still matches "gross".
        primary_title = re.sub(r"\([^)]*\)", " ", title)
        primary_title = primary_title.split(" vs")[0].strip()
        return _IndexEntry(
            record=record,
            vector=self.embedding.embed(vector_tokens),
            keyword_tokens=frozenset(raw_tokens),
            title_tokens=frozenset(_tokens(f"{primary_title} {canonical_key}")),
            title_sequence=tuple(_tokens(primary_title)),
            content_text=canonical_text(f"{title} {canonical_key} {topic} {category} {tags} {bounded_content}"),
            chunk_id=str(chunk.get("chunk_id", "")) if chunk else "",
            chunk_index=int(chunk.get("chunk_index", 0)) if chunk else 0,
            chunk_type=str(chunk.get("chunk_type", "")) if chunk else "",
            chunk_text=str(chunk.get("content", "") or content) if chunk else content,
        )

    def _make_chunk_entries(self, records: list[dict[str, Any]]) -> list[_IndexEntry]:
        """Split each record into claim-aware chunks and create one index entry per chunk."""
        entries: list[_IndexEntry] = []
        for record in records:
            chunks = chunk_record(record)
            for chunk in chunks:
                entries.append(self._make_entry(record, chunk))
        return entries

    def _register_conflicts(self, supplied: Iterable[Mapping[str, Any]]) -> None:
        for conflict in supplied:
            conflict_id = str(conflict.get("conflict_id", ""))
            if not conflict_id:
                continue
            status = str(conflict.get("status", "OPEN")).upper()
            self._conflict_status[conflict_id] = status
            self._conflicts[conflict_id] = dict(conflict)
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
            # A short fragment sharing a key with a full definition is complementary
            # (same subject, incomplete extraction), not a conflicting convention.
            contents = [str(item.get("normalized_content", "")).strip() for item in group]
            longest = max((len(c) for c in contents), default=0)
            substantive = {c for c in contents if longest and len(c) >= 0.5 * longest}
            if len(substantive) < 2:
                continue
            conflict_id = stable_id("conflict", knowledge_type, canonical_key)
            self._conflict_status.setdefault(conflict_id, "OPEN")
            for record in group:
                version_id = str(record.get("knowledge_version_id", ""))
                if version_id:
                    self._conflicts_by_record[version_id].append(conflict_id)
        for version_id, conflict_ids in list(self._conflicts_by_record.items()):
            self._conflicts_by_record[version_id] = sorted(set(conflict_ids))

    def get_conflict_details(self, conflict_id: str) -> dict[str, Any] | None:
        """Return the stored conflict definition by conflict_id, or None."""
        return self._conflicts.get(conflict_id)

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
        # Sensitivity ceiling: user role determines maximum sensitivity visible.
        if not self._role_allows_sensitivity(filters.user_role, filters.sensitivity_ceiling, record.get("sensitivity", "NORMAL_USER")):
            return False
        # Effective-date gate: record must be effective at the request date.
        # If filters provide an effective date range, the record's effective range must overlap it.
        if not self._record_is_effective(record, filters.effective_from, filters.effective_to):
            return False
        return self._matches_filters(record, record_sources, filters)

    @staticmethod
    def _record_is_effective(record: Mapping[str, Any], request_from: str | None, request_to: str | None) -> bool:
        """Return True if the record is effective for the given request date range.

        Records carry optional effective_from/effective_to (ISO date strings). A missing
        field means the record is always effective (no constraint). If the caller provides
        a request date range, the record must overlap it.
        """
        from datetime import date, datetime

        def parse_iso(value: str | None) -> date | None:
            if not value:
                return None
            try:
                return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
            except (ValueError, TypeError):
                return None

        rec_from = parse_iso(record.get("effective_from"))
        rec_to = parse_iso(record.get("effective_to"))

        # Record has no effective range -> always effective
        if rec_from is None and rec_to is None:
            return True

        # Resolve request date bounds (default to today if not specified)
        today = date.today()
        req_from = parse_iso(request_from) or today
        req_to = parse_iso(request_to) or today

        # Record must be effective at some point within the request range.
        # Record starts after request ends -> not effective yet.
        if rec_from is not None and rec_from > req_to:
            return False
        # Record ended before request starts -> expired.
        if rec_to is not None and rec_to < req_from:
            return False
        return True

    @staticmethod
    def _role_allows_sensitivity(user_role: str, ceiling: str, record_sensitivity: str) -> bool:
        """Return True if a user with the given role and ceiling may see a record of the given sensitivity."""
        role_order = {"LEARNER": 0, "PRACTITIONER": 1, "ADMIN": 2}
        sensitivity_order = {
            "NORMAL_USER": 0,
            "WFM_PRACTITIONER": 1,
            "WFM_ADMIN": 2,
            "FINANCE_CONTRACT": 3,
            "HR_LEGAL": 4,
            "DATA_PRIVILEGED": 5,
            "AUDIT_ADMIN": 6,
        }
        role_level = role_order.get(str(user_role).upper(), 0)
        ceiling_level = sensitivity_order.get(str(ceiling).upper(), 0)
        record_level = sensitivity_order.get(str(record_sensitivity).upper(), 0)
        # User can see records at or below both their role level and their ceiling.
        return record_level <= role_level and record_level <= ceiling_level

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
            allowed = normalized_set(filters.scope_keys)
            # Global-scope records are visible to all authorized users.
            if scope_key != "GLOBAL" and scope_key not in allowed:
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
        total_weight = sum(self._token_weight(t) for t in query_terms) or 1.0
        matched_weight = sum(self._token_weight(t) for t in query_terms & entry.keyword_tokens)
        title_weight = sum(self._token_weight(t) for t in query_terms & entry.title_tokens)
        overlap = matched_weight / total_weight
        title_overlap = title_weight / total_weight
        phrase_score = 1.0 if plan.exact_phrase and plan.exact_phrase in entry.content_text else 0.0
        # Title match is the strongest subject signal: a term in the record's own
        # primary title outweighs the same term appearing in a cross-reference note.
        score = 0.40 * overlap + 0.50 * title_overlap + 0.05 * phrase_score
        # Title-prefix bonus: a record whose title *begins* with query terms is the
        # definition being asked for ("Utilization Definition" for "what is utilization"),
        # while a record that merely mentions the term in passing is not.
        prefix_hits = 0
        for token in entry.title_sequence:
            if token in query_terms:
                prefix_hits += 1
            else:
                break
        if entry.title_sequence:
            score += 0.30 * (prefix_hits / len(entry.title_sequence))
        # Subject gate: the rarest query term is the question's subject
        # ("Utilization Definition" for "what is utilization"). A record whose
        # title starts with it is the canonical answer; one that merely contains
        # it gets a smaller bonus.
        subject = max(query_terms, key=self._token_weight) if query_terms else ""
        if subject and entry.title_sequence[:1] == (subject,):
            score += 0.50
        elif subject and subject in entry.title_tokens:
            score += 0.15
        if plan.operation in _OPERATION_TYPES and str(entry.record.get("knowledge_type")) in _OPERATION_TYPES[plan.operation]:
            score += 0.10
        # Not capped here: the subject-prefix bonus must be able to separate a
        # canonical definition from fragments that all match every query term.
        # The hybrid score is capped when composed.
        return score

    def _token_weight(self, token: str) -> float:
        """IDF-style weight: rare terms matter more than common ones like 'formula'."""
        total = max(1, len(self._entries))
        df = self._doc_freq.get(token, 0)
        return math.log((total + 1) / (df + 1)) + 1.0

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
            if plan.operation in {"formula", "procedure", "definition"}:
                keyword_weight, semantic_weight = 0.75, 0.25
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
        return [result for result in ranked if result.hybrid_score >= retrieval_filters.min_score][: retrieval_filters.top_k]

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
        return gap <= 0.015 and first.record.get("primary_topic") != second.record.get("primary_topic")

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
        # Only an OPEN conflict on the top-ranked answer blocks the response;
        # peripheral conflicts on lower-ranked records do not prevent answering
        # from the best evidence.
        primary_conflict_ids: list[str] = []
        if selected:
            top_score = selected[0].hybrid_score
            primary = [r for r in selected if r.hybrid_score >= top_score - 1e-9]
            primary_conflict_ids = sorted({
                conflict_id
                for result in primary
                for conflict_id in result.conflict_ids
                if self._conflict_status.get(conflict_id, "OPEN") not in {"RESOLVED", "ACCEPTED_DIFFERENCE", "CLOSED"}
            })
        if primary_conflict_ids:
            return EvidencePacket(
                question=question,
                query=plan,
                results=selected,
                status="CONFLICT_WARNING",
                reason="Approved records contain unresolved conflicting source content on the primary evidence.",
                conflict_ids=primary_conflict_ids,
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
