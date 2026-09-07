from __future__ import annotations

import re
from typing import Any


HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SENSITIVITY_ORDER = {
    "NORMAL_USER": 0,
    "WFM_PRACTITIONER": 1,
    "WFM_ADMIN": 2,
    "FINANCE_CONTRACT": 3,
    "HR_LEGAL": 3,
    "DATA_PRIVILEGED": 4,
    "AUDIT_ADMIN": 5,
}


def _issue(severity: str, code: str, message: str, **context: Any) -> dict[str, Any]:
    return {"severity": severity, "code": code, "message": message, **context}


def validate_report(
    discovery: dict[str, Any],
    source_records: list[dict[str, Any]],
    records: list[dict[str, Any]],
    conflicts: list[dict[str, Any]],
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    source_ids: set[str] = set()
    revision_ids: set[str] = set()
    location_ids: set[str] = set()
    version_ids: set[str] = set()

    for source in source_records:
        document = source["source_document"]
        revision = source["source_revision"]
        document_id = document.get("source_document_id")
        revision_id = revision.get("source_revision_id")
        if document_id in source_ids:
            issues.append(_issue("ERROR", "DUPLICATE_SOURCE_ID", "Source document ID is not unique", source_document_id=document_id))
        source_ids.add(document_id)
        revision_ids.add(revision_id)
        if not HEX64_RE.match(revision.get("content_hash", "")):
            issues.append(_issue("ERROR", "INVALID_SOURCE_HASH", "Source revision hash is not a SHA-256 hex digest", source_revision_id=revision_id))
        if not document.get("original_filename") or not document.get("format"):
            issues.append(_issue("ERROR", "SOURCE_METADATA_INCOMPLETE", "Source document is missing required filename or format", source_document_id=document_id))
        if source.get("errors"):
            issues.append(_issue("ERROR", "SOURCE_PARSE_ERRORS", f"Source has {len(source['errors'])} parser error(s)", source_document_id=document_id))
        blocking_by_code: dict[str, int] = {}
        for flag in source.get("quality_flags", []):
            if flag.get("severity") == "BLOCKING":
                code = flag.get("code", "UNKNOWN")
                blocking_by_code[code] = blocking_by_code.get(code, 0) + 1
        for code, count in sorted(blocking_by_code.items()):
            issues.append(
                _issue(
                    "WARNING",
                    "SOURCE_BLOCKED_FOR_REVIEW",
                    f"Source has {count} blocking {code} finding(s); affected evidence is excluded from approval until reviewed",
                    source_document_id=document_id,
                    flag_code=code,
                    occurrence_count=count,
                )
            )
        location_ids.update(source.get("source_location_ids", []))
        for location in source.get("source_locations", []):
            location_id = location.get("source_location_id")
            if location_id:
                location_ids.add(location_id)

    for record in records:
        version_id = record.get("knowledge_version_id")
        # Multiple materialized rows may share one KnowledgeItem identity because
        # the report can contain multiple immutable KnowledgeVersion records.
        if version_id in version_ids:
            issues.append(_issue("ERROR", "DUPLICATE_VERSION_ID", "Knowledge version ID is not unique", knowledge_version_id=version_id))
        version_ids.add(version_id)
        required = (
            "knowledge_item_id",
            "knowledge_version_id",
            "canonical_key",
            "knowledge_type",
            "title",
            "version_label",
            "lifecycle_status",
            "approval_status",
            "normalized_content",
            "content_hash",
            "primary_topic",
            "category",
        )
        missing = [field for field in required if not record.get(field)]
        if missing:
            issues.append(_issue("ERROR", "KNOWLEDGE_REQUIRED_FIELD", f"Knowledge record is missing: {', '.join(missing)}", knowledge_version_id=version_id))
        if record.get("lifecycle_status") != "DRAFT" or record.get("approval_status") != "NOT_STARTED":
            issues.append(_issue("ERROR", "UNSAFE_AUTO_APPROVAL", "Ingestion must create unapproved draft records only", knowledge_version_id=version_id))
        references = record.get("source_references", [])
        if not references:
            issues.append(_issue("ERROR", "KNOWLEDGE_WITHOUT_PROVENANCE", "Knowledge record has no source reference", knowledge_version_id=version_id))
        for reference in references:
            if reference.get("source_document_id") not in source_ids:
                issues.append(_issue("ERROR", "UNKNOWN_SOURCE_REFERENCE", "Knowledge reference points to an unknown source document", knowledge_version_id=version_id))
            if reference.get("source_revision_id") not in revision_ids:
                issues.append(_issue("ERROR", "UNKNOWN_REVISION_REFERENCE", "Knowledge reference points to an unknown source revision", knowledge_version_id=version_id))
            if reference.get("source_location_id") not in location_ids:
                # The report keeps location records on the candidate source; this catches
                # accidental loss of a location during normalization.
                issues.append(_issue("ERROR", "UNKNOWN_LOCATION_REFERENCE", "Knowledge reference points to an unknown source location", knowledge_version_id=version_id))
        if record.get("knowledge_type") == "FORMULA":
            metadata = record.get("content", {}).get("source_metadata", {})
            if not record.get("original_content"):
                issues.append(_issue("ERROR", "FORMULA_WITHOUT_EXPRESSION", "Formula record has no original expression", knowledge_version_id=version_id))
            if metadata.get("cached_error_count", 0):
                issues.append(_issue("WARNING", "FORMULA_CACHED_ERROR", "Formula group contains cached errors and is not calculator-ready", knowledge_version_id=version_id))

    for conflict in conflicts:
        if len(conflict.get("knowledge_version_ids", [])) < 2:
            issues.append(_issue("ERROR", "INVALID_CONFLICT", "Conflict candidate must contain at least two versions", conflict_id=conflict.get("conflict_id")))

    error_count = sum(1 for issue in issues if issue["severity"] == "ERROR")
    warning_count = sum(1 for issue in issues if issue["severity"] == "WARNING")
    status = "FAILED" if error_count else "REVIEW_REQUIRED" if warning_count or conflicts or discovery.get("unsupported") else "VALIDATED"
    return {
        "status": status,
        "error_count": error_count,
        "warning_count": warning_count,
        "issue_count": len(issues),
        "issues": issues,
        "rules": {
            "auto_approval": False,
            "source_provenance_required": True,
            "formula_recalculation": False,
            "blocking_source_flags_excluded_from_approval": True,
        },
    }
