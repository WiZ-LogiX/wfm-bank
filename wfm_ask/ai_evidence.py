"""
WFM Grounded AI Evidence Packet
===============================
Extracts, structures, and sanitizes approved-only knowledge records for AI synthesis.
Enforces strict approval gating and XML-style data delimiting to prevent prompt injection.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from wfm_retrieval.models import APPROVED_STATUSES, EvidencePacket, RetrievalResult


@dataclass(frozen=True)
class EvidenceItem:
    record_id: str
    source_file: str
    source_type: str
    workbook_name: str | None
    sheet_name: str | None
    cell_range: str | None
    markdown_section: str | None
    line_range: str | None
    topic: str
    knowledge_type: str
    normalized_content: str
    relevance_score: float
    raw_citations: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "source_file": self.source_file,
            "source_type": self.source_type,
            "workbook_name": self.workbook_name,
            "sheet_name": self.sheet_name,
            "cell_range": self.cell_range,
            "markdown_section": self.markdown_section,
            "line_range": self.line_range,
            "topic": self.topic,
            "knowledge_type": self.knowledge_type,
            "normalized_content": self.normalized_content,
            "relevance_score": round(self.relevance_score, 6),
            "raw_citations": self.raw_citations,
        }


def sanitize_evidence_text(text: str) -> str:
    """Sanitize text inside evidence tags to prevent delimiter injection and prompt breakouts."""
    if not text:
        return ""
    # Neutralize closing delimiter attempts
    cleaned = text.replace("</evidence_data>", "&lt;/evidence_data&gt;")
    cleaned = cleaned.replace("</evidence_packet>", "&lt;/evidence_packet&gt;")
    cleaned = cleaned.replace("```json", "'''json")
    return cleaned.strip()


class AIEvidenceBuilder:
    """Constructs structured, approved-only evidence packets for LLM synthesis."""

    @classmethod
    def build_items(cls, results: Sequence[RetrievalResult]) -> list[EvidenceItem]:
        items: list[EvidenceItem] = []
        for res in results:
            rec = res.record
            # CRITICAL SECURITY GATE: Never pass unapproved knowledge to LLM
            approval_status = str(rec.get("approval_status", "")).upper()
            if approval_status not in APPROVED_STATUSES:
                continue

            record_id = str(rec.get("knowledge_version_id", ""))
            topic = str(rec.get("primary_topic", ""))
            knowledge_type = str(rec.get("knowledge_type", ""))
            content = str(rec.get("normalized_content") or rec.get("original_content") or "").strip()
            score = float(res.hybrid_score)

            refs = rec.get("source_references") or []
            if refs:
                for ref in refs:
                    source_file = str(ref.get("source_file", "unknown"))
                    source_type = str(ref.get("source_type", "UNKNOWN")).upper()
                    locator = ref.get("locator") or {}
                    workbook = source_file if source_type == "XLSX" else None
                    sheet = locator.get("sheet_name")
                    cell_range = (
                        locator.get("range_reference")
                        or locator.get("cell_reference")
                        or (f"Row {locator['row_number']}" if locator.get("row_number") else None)
                    )
                    section = locator.get("section_path")
                    line_start = locator.get("line_start")
                    line_end = locator.get("line_end", line_start)
                    line_range = f"{line_start}-{line_end}" if line_start is not None else None

                    items.append(
                        EvidenceItem(
                            record_id=record_id,
                            source_file=source_file,
                            source_type=source_type,
                            workbook_name=workbook,
                            sheet_name=sheet,
                            cell_range=cell_range,
                            markdown_section=section,
                            line_range=line_range,
                            topic=topic,
                            knowledge_type=knowledge_type,
                            normalized_content=content,
                            relevance_score=score,
                            raw_citations=refs,
                        )
                    )
            else:
                items.append(
                    EvidenceItem(
                        record_id=record_id,
                        source_file="unknown",
                        source_type="UNKNOWN",
                        workbook_name=None,
                        sheet_name=None,
                        cell_range=None,
                        markdown_section=None,
                        line_range=None,
                        topic=topic,
                        knowledge_type=knowledge_type,
                        normalized_content=content,
                        relevance_score=score,
                    )
                )
        return items

    @classmethod
    def format_prompt_evidence(cls, items: Sequence[EvidenceItem]) -> str:
        """Format evidence items into injection-resilient XML-style evidence delimiters."""
        if not items:
            return "<evidence_packet count=\"0\">\nNo approved evidence found.\n</evidence_packet>"

        lines = [f'<evidence_packet count="{len(items)}">']
        for i, item in enumerate(items, 1):
            meta_parts = [f'id="{item.record_id}"', f'source="{item.source_file}"']
            if item.sheet_name:
                meta_parts.append(f'sheet="{item.sheet_name}"')
            if item.cell_range:
                meta_parts.append(f'cell="{item.cell_range}"')
            if item.markdown_section:
                meta_parts.append(f'section="{item.markdown_section}"')
            if item.line_range:
                meta_parts.append(f'lines="{item.line_range}"')
            meta_parts.append(f'topic="{item.topic}"')
            meta_str = " ".join(meta_parts)

            sanitized_content = sanitize_evidence_text(item.normalized_content)
            lines.append(f"  <evidence_data {meta_str}>")
            lines.append(f"    {sanitized_content}")
            lines.append("  </evidence_data>")
        lines.append("</evidence_packet>")
        return "\n".join(lines)
