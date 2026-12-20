#!/usr/bin/env python3
"""Clean unnecessary records out of the curation queue.

Rejects DRAFT records that cannot become curated knowledge:
- records carrying blocking source-quality flags (the retrieval gate excludes them),
- Excel formula templates (content starts with "="),
- short content fragments (< 60 characters: table cells, labels, list headers),
- development backlog / feature-tracker notes (not WFM knowledge).

Records are marked REJECTED (evidence is preserved per the architecture's
"never delete evidence" contract), which removes them from the active queue.

Run BEFORE scripts/build_phase5_knowledge_taxonomy.py.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_PATH = REPO_ROOT / "actual_ingestion_output" / "knowledge_records.json"
NOW = "2026-12-20T16:00:00+00:00"

BLOCKING_FLAGS = {
    "PROMPT_INJECTION_SUSPECTED",
    "UNSAFE_MARKUP",
    "EXTERNAL_REFERENCE",
    "CACHED_FORMULA_ERROR",
}

# Source files that are product/engineering working notes, not WFM knowledge.
DEV_SOURCE_MARKERS = (
    "feature", "spec", "product hub", "pipeline", "tracker", "landing page",
    "erlang c module", "budget capacity planner", "hiring planner", "planner scenarios",
    "golden-plan", "numerical stability",
)


def classify(record: dict) -> str | None:
    content = str(record.get("normalized_content", "")).strip()
    title = str(record.get("title", "")).strip()
    flags = {str(f).split(":")[0] for f in record.get("source_quality_flags", [])}
    sources = " ".join(str(ref.get("source_file", "")) for ref in record.get("source_references", [])).lower()

    if flags & BLOCKING_FLAGS:
        return "blocking_quality_flags"
    if content.startswith("="):
        return "formula_template"
    if len(content) < 60:
        return "short_fragment"
    if content.lower() == title.lower():
        return "content_equals_title"
    if any(marker in sources for marker in DEV_SOURCE_MARKERS) or re.search(r"status\s*=\s*\w+", content, re.IGNORECASE):
        return "dev_note"
    return "fragment_from_source"


def main() -> None:
    records = json.load(open(KNOWLEDGE_PATH, encoding="utf-8"))

    reasons: Counter[str] = Counter()
    rejected = 0
    for record in records:
        if str(record.get("lifecycle_status", "")).upper() != "DRAFT":
            continue
        reason = classify(record)
        record["lifecycle_status"] = "REJECTED"
        record["approval_status"] = "REJECTED"
        record["rejection_reason"] = reason
        record["review_comment"] = f"Curation queue cleanup: {reason.replace('_', ' ')}"
        record["rejected_at"] = NOW
        record["rejection_source"] = "curation_cleanup"
        rejected += 1
        reasons[reason] += 1

    with open(KNOWLEDGE_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)

    status = Counter(str(r.get("lifecycle_status", "")).upper() for r in records)
    print(f"Rejected {rejected} unusable drafts: {dict(reasons)}")
    print(f"Status counts: {dict(status)}")


if __name__ == "__main__":
    main()
