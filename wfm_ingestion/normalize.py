from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from .utils import canonical_text, json_dumps, normalize_text, stable_id


TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "financial-and-commercial-wfm": ("billing", "financial", "gross margin", "ebitda", "oei", "pph", "cost"),
    "vacation-and-timeoff": ("vacation", "time off", "leave", "accrual"),
    "routing-and-multiskill": ("routing", "queue", "skill", "blended", "multi-skill"),
    "real-time-management": ("real-time", "intraday", "rtm", "adherence", "outage", "action matrix"),
    "scheduling-and-employee-convenience": ("schedule", "scheduling", "shift", "days off", "convenience"),
    "staffing-and-training": ("staffing", "training", "new hire", "attrition", "leaver", "nesting", "headcount"),
    "capacity-planning": ("capacity", "requirement", "coverage", "gross fte", "productive hours", "waterfall", "gap"),
    "forecasting": ("forecast", "projection", "actual", "volume", "aht forecast", "forecast accuracy"),
    "workload-and-contact-metrics": (
        "aht",
        "asa",
        "occupancy",
        "utilization",
        "availability",
        "shrinkage",
        "service level",
        "transaction",
        "workload",
    ),
    "governance-reporting-and-audit": ("governance", "report", "dashboard", "audit", "meeting", "raci"),
    "operational-data-and-tools": ("raw", "export", "eps", "pbi", "query", "data", "lineage"),
    "wfm-foundations": ("fte", "wfm", "definition", "terminology", "concept", "role"),
}


CONTENT_TAGS = {
    "ARTICLE": "article",
    "CONCEPT": "concept",
    "DEFINITION": "definition",
    "PROCEDURE": "procedure",
    "FORMULA": "formula",
    "CALCULATION": "calculation",
    "WORKED_EXAMPLE": "worked-example",
    "SCENARIO": "scenario",
    "FAQ": "faq",
}


def _slug(value: str) -> str:
    text = canonical_text(value)
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text[:150] or "untitled"


def _authority_for(source: dict[str, Any], candidate: dict[str, Any]) -> str:
    filename = canonical_text(source["filename"])
    metadata = candidate.get("metadata") or {}
    sheet_kind = metadata.get("sheet_kind", "")
    if "draft" in filename or "draft" in canonical_text(str(candidate.get("title", ""))):
        return "DRAFT"
    if source["source_type"] == "MARKDOWN":
        if any(token in filename for token in ("wfm-reference", "terminology", "forecasting", "capacity-planning", "scheduling", "real-time-management", "routing-queues", "vacation-planning", "optimized-gm", "hourly-breakdown")):
            return "GLOBAL_STANDARD"
        if any(token in filename for token in ("audit", "conformance", "assessment", "schema", "architecture", "taxonomy", "technical", "product", "spec", "roadmap", "prompt", "module", "tracker", "scaffold", "security", "brand", "landing", "feature", "insight", "benchmark", "plan")):
            return "ADMINISTRATIVE"
        return "DRAFT"
    if "historical" in filename or "summary old" in filename or sheet_kind == "HISTORICAL":
        return "HISTORICAL"
    if sheet_kind in {"RESTRICTED_HIDDEN", "RAW_OR_ADMIN", "REPORT"}:
        return "RAW_OPERATIONAL"
    if candidate.get("knowledge_type") == "WORKED_EXAMPLE":
        return "ILLUSTRATIVE_EXAMPLE"
    if source["source_type"] == "MARKDOWN":
        return "GLOBAL_STANDARD"
    if "definition" in filename or "capacity" in filename or "staff" in filename:
        return "LOCAL_OPERATING_MODEL"
    return "DERIVED_MODEL"


def _sensitivity_for(source: dict[str, Any], candidate: dict[str, Any], authority: str) -> str:
    metadata = candidate.get("metadata") or {}
    sheet_kind = metadata.get("sheet_kind", "")
    filename = canonical_text(source["filename"])
    if authority in {"RAW_OPERATIONAL", "HISTORICAL"} or sheet_kind in {"RESTRICTED_HIDDEN", "RAW_OR_ADMIN"}:
        return "DATA_PRIVILEGED"
    if authority in {"DRAFT", "ADMINISTRATIVE"} or "analysis" in filename:
        return "WFM_ADMIN"
    if authority == "LOCAL_OPERATING_MODEL":
        return "WFM_PRACTITIONER"
    if source["source_type"] == "MARKDOWN" and any(token in filename for token in ("schema", "architecture", "audit", "taxonomy")):
        return "WFM_ADMIN"
    return "NORMAL_USER"


def _topic_for(source: dict[str, Any], candidate: dict[str, Any]) -> str:
    text = canonical_text(
        " ".join(
            [
                source["filename"],
                candidate.get("title", ""),
                candidate.get("normalized_content", ""),
                " ".join(candidate.get("heading_path", [])),
            ]
        )
    )
    metadata = candidate.get("metadata") or {}
    if metadata.get("sheet_kind") in {"RAW_OR_ADMIN", "RESTRICTED_HIDDEN"}:
        return "operational-data-and-tools"
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return topic
    return "wfm-foundations"


def _scope_for(source: dict[str, Any], candidate: dict[str, Any]) -> dict[str, str]:
    if source["source_type"] == "MARKDOWN":
        filename = canonical_text(source["filename"])
        if any(token in filename for token in ("architecture", "schema", "audit", "taxonomy", "technical", "product", "spec", "roadmap", "prompt", "module", "tracker", "scaffold", "security", "brand", "landing", "feature", "insight", "benchmark", "plan", "assessment", "conformance")):
            return {"scope_key": "INTERNAL_PROJECT", "scope_type": "ROLE", "display_name": "Internal project/admin scope"}
        if _authority_for(source, candidate) == "GLOBAL_STANDARD":
            return {"scope_key": "GLOBAL", "scope_type": "GLOBAL", "display_name": "Global WFM scope (source inferred; review required)"}
        return {"scope_key": "INTERNAL_REVIEW", "scope_type": "ROLE", "display_name": "Internal review scope"}
    metadata = candidate.get("metadata") or {}
    if metadata.get("sheet_kind") in {"RAW_OR_ADMIN", "RESTRICTED_HIDDEN", "HISTORICAL"}:
        return {"scope_key": "SOURCE_DATA_UNRESOLVED", "scope_type": "COMPOSITE", "display_name": "Source data scope unresolved"}
    return {"scope_key": "LOCAL_MODEL_UNRESOLVED", "scope_type": "COMPOSITE", "display_name": "Local workbook/model scope unresolved"}


def _tags(source: dict[str, Any], candidate: dict[str, Any], authority: str, sensitivity: str) -> list[str]:
    tags = {CONTENT_TAGS.get(candidate.get("knowledge_type", ""), "article")}
    tags.add(authority.casefold().replace("_", "-"))
    tags.add(sensitivity.casefold().replace("_", "-"))
    tags.update(signal for signal in candidate.get("signals", []) if signal in {"formula", "procedure", "example", "scenario", "faq", "table"})
    text = canonical_text(candidate.get("normalized_content", ""))
    if "weekly" in text:
        tags.add("weekly")
    if "monthly" in text:
        tags.add("monthly")
    if "interval" in text or "daily" in text:
        tags.add("interval")
    if "%" in candidate.get("original_content", "") or "percent" in text or "rate" in text:
        tags.add("percentage")
    if any(token in text for token in ("formula", "=", "÷", "×")) or candidate.get("knowledge_type") == "FORMULA":
        tags.add("formula-untested")
    if source["source_type"] == "XLSX":
        tags.add("workbook-derived")
    if source["source_type"] == "MARKDOWN":
        tags.add("markdown-derived")
    return sorted(tags)


def _document_kind(source: dict[str, Any]) -> str:
    filename = canonical_text(source["filename"])
    if source["source_type"] == "XLSX" and "definition" in filename:
        return "DEFINITION_SET"
    if source["source_type"] == "XLSX" and ("draft" in filename or "analysis" in filename):
        return "DRAFT_MODEL"
    if source["source_type"] == "XLSX":
        return "WORKBOOK"
    if source["source_type"] == "MARKDOWN":
        return "OTHER"
    if source["source_type"] == "CSV":
        return "DATA_EXPORT"
    return "OTHER"


def _make_source_location(source: dict[str, Any], location: dict[str, Any]) -> dict[str, Any]:
    location_id = stable_id("source_location", source["source_revision_id"], json_dumps(location))
    return {
        "source_location_id": location_id,
        "source_revision_id": source["source_revision_id"],
        **location,
    }


def build_source_record(parsed: dict[str, Any]) -> dict[str, Any]:
    source = parsed["source"]
    has_errors = bool(parsed.get("errors"))
    has_blocking = any(flag.get("severity") == "BLOCKING" for flag in parsed.get("quality_flags", []))
    extraction_status = "FAILED" if has_errors and not parsed.get("candidates") else "PARTIAL" if has_errors or has_blocking else "EXTRACTED"
    source_locations = [
        _make_source_location(source, location)
        for location in parsed.get("source_locations", [])
    ]
    source_authority = "LOCAL_OPERATING_MODEL" if source["source_type"] == "XLSX" else "GLOBAL_STANDARD" if "wfm-reference" in canonical_text(source["filename"]) else "ADMINISTRATIVE" if source["source_type"] == "MARKDOWN" else "DRAFT"
    source_classification = "WFM_ADMIN" if source["source_type"] == "XLSX" or source_authority == "ADMINISTRATIVE" else "NORMAL_USER"
    source_record = {
        "source_document": {
            "source_document_id": source["source_document_id"],
            "source_key": stable_id("source_key", source["path"]),
            "title": source["filename"],
            "original_filename": source["filename"],
            "original_uri": source["path"],
            "format": source["source_type"],
            "document_kind": _document_kind(source),
            "authority_class": source_authority,
            "classification": source_classification,
            "owner_team": "WFM Knowledge Ingestion",
            "status": "QUARANTINED" if extraction_status in {"FAILED", "PARTIAL"} else "ACTIVE",
        },
        "source_revision": {
            "source_revision_id": source["source_revision_id"],
            "source_document_id": source["source_document_id"],
            "revision_label": source["content_hash"][:16],
            "content_hash": source["content_hash"],
            "captured_at": source["modified_at"],
            "source_modified_at": source["modified_at"],
            "extraction_status": extraction_status,
            "recalculation_status": "NOT_RECALCULATED" if source["source_type"] == "XLSX" else "NOT_APPLICABLE",
        },
        "parser": parsed.get("parser"),
        "stats": parsed.get("stats", {}),
        "quality_flags": parsed.get("quality_flags", []),
        "errors": parsed.get("errors", []),
        "source_location_count": len(source_locations),
        "source_location_ids": [location["source_location_id"] for location in source_locations],
        "headings": parsed.get("headings", []),
        "tables": parsed.get("tables", []),
        "defined_names": parsed.get("defined_names", []),
        "sheets": parsed.get("sheets", []),
        "formula_groups": parsed.get("formula_groups", []),
    }
    return source_record


def normalize_records(parsed_sources: list[dict[str, Any]], source_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    source_location_lookup: dict[tuple[str, str], str] = {}
    for parsed, source_record in zip(parsed_sources, source_records):
        source = parsed["source"]
        for candidate in parsed.get("candidates", []):
            original = normalize_text(candidate.get("original_content", ""))
            normalized = normalize_text(candidate.get("normalized_content", ""))
            if not normalized:
                continue
            location = _make_source_location(source, candidate.get("location", {}))
            location_key = (source["source_revision_id"], json_dumps(candidate.get("location", {})))
            source_location_lookup[location_key] = location["source_location_id"]
            authority = _authority_for(source, candidate)
            sensitivity = _sensitivity_for(source, candidate, authority)
            topic = _topic_for(source, candidate)
            scope = _scope_for(source, candidate)
            knowledge_type = candidate.get("knowledge_type", "ARTICLE")
            canonical_key = f"{knowledge_type.casefold()}.{_slug(candidate.get('title', 'untitled'))}"
            content_hash = stable_id("content", knowledge_type, normalized).split("_", 1)[1]
            grouping_key = (canonical_key, content_hash)
            record = by_key.get(grouping_key)
            if record is None:
                knowledge_item_id = stable_id("knowledge_item", canonical_key)
                knowledge_version_id = stable_id("knowledge_version", canonical_key, content_hash)
                record = {
                    "knowledge_item_id": knowledge_item_id,
                    "knowledge_version_id": knowledge_version_id,
                    "canonical_key": canonical_key,
                    "knowledge_type": knowledge_type,
                    "title": normalize_text(candidate.get("title", "Untitled"))[:300],
                    "version_label": "extracted-1.0",
                    "lifecycle_status": "DRAFT",
                    "approval_status": "NOT_STARTED",
                    "authority_class": authority,
                    "sensitivity": sensitivity,
                    "scope": scope,
                    "primary_topic": topic,
                    "category": CONTENT_TAGS.get(knowledge_type, "article"),
                    "tags": _tags(source, candidate, authority, sensitivity),
                    "original_content": original,
                    "normalized_content": normalized,
                    "content_hash": content_hash,
                    "source_quality_flags": sorted(
                        {
                            str(flag.get("code"))
                            for flag in parsed.get("quality_flags", [])
                            if flag.get("code")
                        }
                    ),
                    "content": {
                        "signals": sorted(candidate.get("signals", [])),
                        "heading_path": candidate.get("heading_path", []),
                        "source_metadata": candidate.get("metadata", {}),
                    },
                    "source_references": [],
                    "claims": [
                        {
                            "claim_id": stable_id("claim", knowledge_version_id, normalized),
                            "claim_text": normalized,
                            "claim_type": knowledge_type,
                            "answerable": False,
                            "displayable": False,
                        }
                    ],
                }
                by_key[grouping_key] = record
            else:
                record["source_quality_flags"] = sorted(
                    set(record.get("source_quality_flags", []))
                    | {
                        str(flag.get("code"))
                        for flag in parsed.get("quality_flags", [])
                        if flag.get("code")
                    }
                )
            source_ref = {
                "source_document_id": source["source_document_id"],
                "source_revision_id": source["source_revision_id"],
                "source_location_id": location["source_location_id"],
                "relationship_type": "DIRECT",
                "source_file": source["filename"],
                "source_type": source["source_type"],
                "locator": {
                    key: location[key]
                    for key in (
                        "locator_type",
                        "sheet_name",
                        "cell_reference",
                        "range_reference",
                        "section_path",
                        "line_start",
                        "line_end",
                        "row_number",
                        "table_index",
                    )
                    if key in location
                },
            }
            if source_ref["source_location_id"] not in {ref["source_location_id"] for ref in record["source_references"]}:
                record["source_references"].append(source_ref)
            record["tags"] = sorted(set(record["tags"]) | set(_tags(source, candidate, authority, sensitivity)))
            record["sensitivity"] = max(
                (record["sensitivity"], sensitivity),
                key=lambda item: ["NORMAL_USER", "WFM_PRACTITIONER", "WFM_ADMIN", "FINANCE_CONTRACT", "HR_LEGAL", "DATA_PRIVILEGED", "AUDIT_ADMIN"].index(item),
            )
    records = list(by_key.values())
    for record in records:
        record["source_references"].sort(key=lambda item: (item["source_file"], item["locator"].get("line_start", 0), item["locator"].get("sheet_name", ""), item["locator"].get("range_reference", "")))
    records.sort(key=lambda item: (item["knowledge_type"], item["canonical_key"], item["content_hash"]))
    return records


def detect_duplicates(source_records: list[dict[str, Any]], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    source_by_hash: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in source_records:
        source_by_hash[record["source_revision"]["content_hash"]].append(record)
    for content_hash, group in sorted(source_by_hash.items()):
        if len(group) > 1:
            findings.append(
                {
                    "duplicate_id": stable_id("duplicate", "source", content_hash),
                    "kind": "DUPLICATE_SOURCE_FILE",
                    "severity": "INFO",
                    "status": "REVIEW_REQUIRED",
                    "content_hash": content_hash,
                    "source_document_ids": [item["source_document"]["source_document_id"] for item in group],
                    "message": "Multiple source files have the same content hash; preserve both source identities and choose a canonical owner during review.",
                }
            )
    for record in records:
        distinct_locations = {ref["source_location_id"] for ref in record["source_references"]}
        distinct_files = {ref["source_document_id"] for ref in record["source_references"]}
        if len(distinct_locations) > 1:
            findings.append(
                {
                    "duplicate_id": stable_id("duplicate", "knowledge", record["knowledge_version_id"]),
                    "kind": "DUPLICATE_KNOWLEDGE_CONTENT",
                    "severity": "WARNING" if len(distinct_files) == 1 else "INFO",
                    "status": "REVIEW_REQUIRED",
                    "knowledge_version_id": record["knowledge_version_id"],
                    "source_document_ids": sorted(distinct_files),
                    "source_location_ids": sorted(distinct_locations),
                    "message": "Equivalent normalized content occurs at multiple source locations; retain all evidence and review canonical ownership.",
                }
            )
    return findings


def detect_conflicts(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[(record["knowledge_type"], record["canonical_key"])].append(record)
    findings: list[dict[str, Any]] = []
    for (knowledge_type, canonical_key), group in sorted(grouped.items()):
        if len(group) < 2:
            continue
        findings.append(
            {
                "conflict_id": stable_id("conflict", knowledge_type, canonical_key),
                "kind": "CONFLICT_CANDIDATE",
                "severity": "HIGH" if knowledge_type in {"FORMULA", "DEFINITION", "CALCULATION"} else "MEDIUM",
                "status": "OPEN",
                "subject": canonical_key,
                "knowledge_type": knowledge_type,
                "knowledge_version_ids": [item["knowledge_version_id"] for item in group],
                "source_location_ids": sorted({ref["source_location_id"] for item in group for ref in item["source_references"]}),
                "message": "Different extracted content shares the same knowledge key. Scope, authority, units, effective date, or source status must be reviewed; no version was selected automatically.",
            }
        )
    return findings
