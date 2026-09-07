from __future__ import annotations

from typing import Any, Iterable, Mapping

from wfm_ingestion.utils import canonical_text, safe_excerpt

from .models import QuestionValidationError, SourceReference


class KnowledgeSourceCatalog:
    """Read-only provenance catalog used to validate question source links."""

    def __init__(self, records: Iterable[Mapping[str, Any]]):
        self.records = [record if isinstance(record, dict) else dict(record) for record in records]
        self.by_version = {str(record.get("knowledge_version_id")): record for record in self.records}
        self.locations: dict[tuple[str, str], dict[str, Any]] = {}
        for record in self.records:
            version_id = str(record.get("knowledge_version_id", ""))
            for source in record.get("source_references", []):
                location_id = str(source.get("source_location_id", ""))
                if version_id and location_id:
                    self.locations[(version_id, location_id)] = source

    @classmethod
    def from_index(cls, index: Any) -> "KnowledgeSourceCatalog":
        return cls(index.records)

    @staticmethod
    def _approved(record: Mapping[str, Any]) -> bool:
        return str(record.get("lifecycle_status", "")).upper() in {"APPROVED", "APPROVED_WITH_SCOPE"} and str(record.get("approval_status", "")).upper() in {"APPROVED", "APPROVED_WITH_SCOPE"}

    def validate(self, references: Iterable[Mapping[str, Any]], *, require_approved: bool) -> list[dict[str, Any]]:
        normalized: list[dict[str, Any]] = []
        errors: list[str] = []
        seen: set[tuple[str, str]] = set()
        for raw in references:
            reference = SourceReference.from_value(raw)
            reference_key = (reference.knowledge_version_id, reference.source_location_id)
            if reference_key in seen:
                errors.append(f"duplicate source reference: {reference.source_location_id}")
                continue
            seen.add(reference_key)
            if not reference.knowledge_version_id or not reference.source_location_id:
                errors.append("source references require knowledge_version_id and source_location_id")
                continue
            record = self.by_version.get(reference.knowledge_version_id)
            if record is None:
                errors.append(f"knowledge version not found: {reference.knowledge_version_id}")
                continue
            source = self.locations.get((reference.knowledge_version_id, reference.source_location_id))
            if source is None:
                errors.append(f"source location does not belong to knowledge version: {reference.source_location_id}")
                continue
            if not source.get("source_document_id") or not source.get("source_revision_id"):
                errors.append(f"source provenance is incomplete: {reference.source_location_id}")
                continue
            if require_approved and not self._approved(record):
                errors.append(f"source knowledge is not approved: {reference.knowledge_version_id}")
                continue
            for supplied_name, actual_name in (("source_document_id", "source_document_id"), ("source_revision_id", "source_revision_id")):
                supplied = getattr(reference, supplied_name)
                if supplied and supplied != source.get(actual_name):
                    errors.append(f"{supplied_name} does not match source provenance: {reference.source_location_id}")
            normalized.append(
                {
                    "knowledge_version_id": reference.knowledge_version_id,
                    "source_document_id": source.get("source_document_id"),
                    "source_revision_id": source.get("source_revision_id"),
                    "source_location_id": reference.source_location_id,
                    "relationship_type": reference.relationship_type,
                }
            )
        if errors:
            raise QuestionValidationError("source reference validation failed", errors)
        if not normalized:
            raise QuestionValidationError("at least one valid source reference is required")
        return normalized

    def search(self, query: str = "", *, approved_only: bool = False, limit: int = 50) -> list[dict[str, Any]]:
        needle = canonical_text(query)
        output: list[dict[str, Any]] = []
        for record in self.records:
            if approved_only and not self._approved(record):
                continue
            source_ids = " ".join(
                str(value)
                for source in record.get("source_references", [])
                for value in (
                    source.get("source_document_id", ""),
                    source.get("source_revision_id", ""),
                    source.get("source_location_id", ""),
                )
            )
            searchable = canonical_text(" ".join((
                str(record.get("knowledge_version_id", "")),
                str(record.get("title", "")),
                str(record.get("normalized_content", "")),
                str(record.get("primary_topic", "")),
                source_ids,
            )))
            if needle and needle not in searchable:
                continue
            for source in record.get("source_references", []):
                output.append(
                    {
                        "knowledge_version_id": record.get("knowledge_version_id"),
                        "title": record.get("title"),
                        "knowledge_type": record.get("knowledge_type"),
                        "primary_topic": record.get("primary_topic"),
                        "source_document_id": source.get("source_document_id"),
                        "source_revision_id": source.get("source_revision_id"),
                        "source_location_id": source.get("source_location_id"),
                        "source_file": source.get("source_file"),
                        "source_type": source.get("source_type"),
                        "locator": source.get("locator", {}),
                        "excerpt": safe_excerpt(record.get("normalized_content", ""), 300),
                        "approved": self._approved(record),
                    }
                )
                if len(output) >= limit:
                    return output
        return output
