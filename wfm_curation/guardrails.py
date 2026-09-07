from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

from .models import CurationError

CRITICAL_ERROR_FLAGS = frozenset({
    "CACHED_FORMULA_ERROR",
    "UNRESOLVED_MACRO",
})

BROKEN_TOKEN_PATTERNS = [
    (re.compile(r"#REF!"), "Record content contains broken Excel cell reference (#REF!)."),
    (re.compile(r"#VALUE!"), "Record content contains broken Excel evaluation error (#VALUE!)."),
    (re.compile(r"#NAME\?"), "Record content contains unresolved Excel formula identifier (#NAME?)."),
    (re.compile(r"\[External!"), "Record content contains unlinked external workbook reference ([External!)."),
]


def validate_approval_guardrails(record: Mapping[str, Any]) -> tuple[bool, list[str]]:
    """Validate that a knowledge record satisfies the strict approval quality checklist.

    Returns:
        (is_valid, violations): Tuple where is_valid is True if all guardrails pass,
        and violations is a list of descriptive failure messages.
    """
    violations: list[str] = []

    # 1. Content non-empty check
    raw_content = (
        str(record.get("normalized_content") or "")
        or str(record.get("original_content") or "")
        or str(record.get("statement") or "")
    ).strip()

    if not raw_content:
        violations.append("Record content is empty or contains only whitespace.")
        return False, violations

    # 2. Content minimum length & fragment prevention
    is_fragment = (
        len(raw_content) < 5
        or bool(re.match(r"^[\d\.\s\-\*\#\[\]\(\)]+$", raw_content))
        or (len(raw_content) < 10 and not any(op in raw_content for op in "=+-*/"))
    )
    if is_fragment:
        violations.append(
            f"Record content is a fragment or TOC numbering ({len(raw_content)} chars: '{raw_content[:20]}') and is not valid domain knowledge."
        )

    # 3. Provenance completeness check
    refs: Sequence[Mapping[str, Any]] = record.get("source_references") or record.get("provenance") or []
    has_valid_provenance = False

    for ref in refs:
        source_file = str(ref.get("source_file") or "").strip()
        loc_id = ref.get("source_location_id")
        locator = ref.get("locator") or {}
        has_locator_details = any(
            locator.get(k) is not None or ref.get(k) is not None
            for k in ("section_path", "line_start", "sheet_name", "cell_reference", "row_number", "range_reference")
        )
        if source_file and (loc_id or has_locator_details):
            has_valid_provenance = True
            break

    if not has_valid_provenance:
        # Also check top-level source_file if references list is absent
        top_src = str(record.get("source_file") or "").strip()
        if not top_src:
            violations.append("Record lacks complete source provenance (missing source file or locator information).")

    # 4. Critical source quality flags check
    flags = list(record.get("source_quality_flags") or []) + list(record.get("flags") or [])
    for flag in flags:
        flag_str = str(flag).upper()
        if any(crit in flag_str for crit in CRITICAL_ERROR_FLAGS):
            violations.append(f"Record contains unresolved critical quality flag: {flag}")

    # 5. Broken formula tokens in content
    for pattern, err_msg in BROKEN_TOKEN_PATTERNS:
        if pattern.search(raw_content):
            violations.append(err_msg)

    # 6. Formula knowledge type validity
    knowledge_type = str(record.get("knowledge_type") or "").upper()
    if knowledge_type == "FORMULA":
        # Must contain formula symbols or equation structure
        has_eq = "=" in raw_content or any(term in raw_content.lower() for term in ("erlang", "shrinkage", "aht", "sla", "workload", "occupancy", "conformance", "adherence", "fte"))
        if not has_eq and len(raw_content) < 30:
            violations.append("Record marked as FORMULA lacks mathematical formula syntax or known WFM equation definitions.")

    return (len(violations) == 0, violations)


def check_approval_guardrails_or_raise(record: Mapping[str, Any]) -> None:
    """Validate approval guardrails and raise CurationError if any check fails."""
    passed, violations = validate_approval_guardrails(record)
    if not passed:
        version_id = record.get("knowledge_version_id", "unknown")
        reasons_str = "; ".join(violations)
        raise CurationError(
            f"Approval rejected by quality guardrails for record '{version_id}': {reasons_str}",
            errors=violations,
        )
