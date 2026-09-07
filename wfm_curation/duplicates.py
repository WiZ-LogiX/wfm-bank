from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, Sequence

from wfm_ingestion.utils import canonical_text


class DuplicateDetectionEngine:
    """Detect duplicate and near-duplicate knowledge records and recommend merge actions."""

    def __init__(self, records: Sequence[dict[str, Any]]):
        self.records = records
        self._by_canonical: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._by_title: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._by_content_prefix: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._build_index()

    def _build_index(self) -> None:
        for r in self.records:
            key = canonical_text(str(r.get("canonical_key") or ""))
            if key:
                self._by_canonical[key].append(r)

            title = canonical_text(str(r.get("title") or ""))
            if title and len(title) > 5:
                self._by_title[title].append(r)

            content = (
                str(r.get("normalized_content") or "")
                or str(r.get("original_content") or "")
            ).strip()
            prefix = canonical_text(content[:80])
            if prefix and len(prefix) > 20:
                self._by_content_prefix[prefix].append(r)

    def find_duplicates(self, record: Mapping[str, Any]) -> list[dict[str, Any]]:
        """Find potential duplicates for a given record, with merge recommendations."""
        v_id = str(record.get("knowledge_version_id") or "")
        key = canonical_text(str(record.get("canonical_key") or ""))
        title = canonical_text(str(record.get("title") or ""))
        content = (
            str(record.get("normalized_content") or "")
            or str(record.get("original_content") or "")
        ).strip()
        prefix = canonical_text(content[:80])

        candidates: dict[str, tuple[dict[str, Any], str]] = {}

        if key and key in self._by_canonical:
            for cand in self._by_canonical[key]:
                cand_id = str(cand.get("knowledge_version_id") or "")
                if cand_id != v_id:
                    candidates[cand_id] = (cand, "Exact canonical key match")

        if title and title in self._by_title:
            for cand in self._by_title[title]:
                cand_id = str(cand.get("knowledge_version_id") or "")
                if cand_id != v_id and cand_id not in candidates:
                    candidates[cand_id] = (cand, "Identical title match")

        if prefix and prefix in self._by_content_prefix:
            for cand in self._by_content_prefix[prefix]:
                cand_id = str(cand.get("knowledge_version_id") or "")
                if cand_id != v_id and cand_id not in candidates:
                    candidates[cand_id] = (cand, "Matching content prefix")

        results: list[dict[str, Any]] = []
        for cand_id, (cand, match_reason) in candidates.items():
            cand_content = str(cand.get("normalized_content") or "").strip()
            # Determine recommended action
            if cand_content == content:
                action = "MERGE"
                rationale = "Exact duplicate content across records; merge into single canonical record."
            elif cand.get("source_quality_flags") and not record.get("source_quality_flags"):
                action = "REJECT_DUPLICATE"
                rationale = "Duplicate record carries quality error flags; keep clean version."
            else:
                action = "REVIEW"
                rationale = "Near-duplicate record with content variation; manual curation review required."

            results.append({
                "knowledge_version_id": cand_id,
                "canonical_key": cand.get("canonical_key"),
                "title": cand.get("title"),
                "status": cand.get("approval_status") or cand.get("lifecycle_status"),
                "match_reason": match_reason,
                "recommended_action": action,
                "rationale": rationale,
            })

        return results
