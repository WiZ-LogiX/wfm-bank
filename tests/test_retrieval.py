from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from wfm_ingestion.utils import stable_id
from wfm_retrieval import INSUFFICIENT_APPROVED_KNOWLEDGE, KnowledgeIndex, RetrievalFilters


def _record(
    version: str,
    knowledge_type: str,
    title: str,
    content: str,
    *,
    topic: str = "wfm-foundations",
    source_file: str = "WFM Knowledge.md",
    sheet: str | None = None,
    lifecycle: str = "APPROVED",
    approval: str = "APPROVED",
    canonical_key: str | None = None,
    flags: list[str] | None = None,
) -> dict:
    source_document_id = stable_id("source_document", source_file)
    source_revision_id = stable_id("source_revision", source_document_id, "test-hash")
    location_id = stable_id("source_location", source_revision_id, version)
    locator = {
        "locator_type": "XLSX_RANGE" if sheet else "MARKDOWN_LINE",
        "section_path": title,
        "line_start": 10,
        "line_end": 12,
    }
    if sheet:
        locator.update({"sheet_name": sheet, "range_reference": "A2:B2"})
    return {
        "knowledge_item_id": stable_id("knowledge_item", canonical_key or title),
        "knowledge_version_id": version,
        "canonical_key": canonical_key or f"{knowledge_type.lower()}.{title.lower().replace(' ', '_')}",
        "knowledge_type": knowledge_type,
        "title": title,
        "version_label": "test-1.0",
        "lifecycle_status": lifecycle,
        "approval_status": approval,
        "authority_class": "GLOBAL_STANDARD",
        "sensitivity": "NORMAL_USER",
        "scope": {"scope_key": "GLOBAL", "scope_type": "GLOBAL"},
        "primary_topic": topic,
        "category": knowledge_type.lower(),
        "tags": [knowledge_type.lower(), "wfm"],
        "original_content": content,
        "normalized_content": content,
        "content_hash": stable_id("content", content),
        "source_quality_flags": flags or [],
        "content": {"heading_path": [title]},
        "source_references": [
            {
                "source_document_id": source_document_id,
                "source_revision_id": source_revision_id,
                "source_location_id": location_id,
                "relationship_type": "DIRECT",
                "source_file": source_file,
                "source_type": "XLSX" if sheet else "MARKDOWN",
                "locator": locator,
            }
        ],
        "claims": [{"claim_id": stable_id("claim", version), "claim_text": content}],
    }


class RetrievalTests(unittest.TestCase):
    def test_exact_match_uses_approved_record_and_ignores_draft(self) -> None:
        approved = _record(
            "approved-shrinkage",
            "DEFINITION",
            "Shrinkage",
            "Shrinkage represents the proportion of paid time that is unavailable for productive workload.",
        )
        draft = _record(
            "draft-shrinkage",
            "DEFINITION",
            "Shrinkage",
            "Shrinkage is an unapproved draft definition.",
            lifecycle="DRAFT",
            approval="NOT_STARTED",
            canonical_key="definition.shrinkage",
        )
        response = KnowledgeIndex([approved, draft]).answer("What is shrinkage?")
        self.assertEqual(response["status"], "ANSWERED")
        self.assertEqual(response["evidence"][0]["knowledge_version_id"], "approved-shrinkage")
        self.assertNotIn("unapproved draft", response["answer"])
        self.assertEqual(response["retrieval"]["approval_gate"], "APPROVED_ONLY")
        self.assertTrue(response["citations"])

    def test_semantic_natural_language_question_matches_wfm_alias(self) -> None:
        record = _record(
            "shrinkage-semantic",
            "DEFINITION",
            "Shrinkage",
            "Shrinkage represents the proportion of paid time that is unavailable for productive workload.",
        )
        response = KnowledgeIndex([record]).answer("Which metric describes paid time that cannot be used for productive work?")
        self.assertEqual(response["status"], "ANSWERED")
        self.assertEqual(response["evidence"][0]["title"], "Shrinkage")

    def test_formula_question_returns_only_formula_evidence(self) -> None:
        record = _record(
            "coverage-formula",
            "FORMULA",
            "Coverage rate formula",
            "Coverage rate = available capacity / requirement",
            topic="capacity-planning",
            source_file="Capacity Model.xlsx",
            sheet="Formulas",
        )
        response = KnowledgeIndex([record]).answer("What formula calculates coverage rate?")
        self.assertEqual(response["status"], "ANSWERED")
        self.assertIn("Coverage rate = available capacity / requirement", response["answer"])
        self.assertEqual(response["evidence"][0]["knowledge_type"], "FORMULA")
        self.assertEqual(response["citations"][0]["sheet"], "Formulas")

    def test_ambiguous_question_is_not_forced_into_one_answer(self) -> None:
        forecasting = _record(
            "forecast-planning",
            "CONCEPT",
            "Planning",
            "Planning uses forecast volume to understand future demand.",
            topic="forecasting",
            canonical_key="concept.forecast_planning",
        )
        capacity = _record(
            "capacity-planning",
            "CONCEPT",
            "Planning",
            "Planning compares staffing capacity with workload requirement.",
            topic="capacity-planning",
            canonical_key="concept.capacity_planning",
        )
        response = KnowledgeIndex([forecasting, capacity]).answer("planning")
        self.assertEqual(response["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertEqual(response["answer"], INSUFFICIENT_APPROVED_KNOWLEDGE)

    def test_unsupported_question_returns_exact_insufficient_message(self) -> None:
        record = _record(
            "aht-definition",
            "DEFINITION",
            "AHT",
            "AHT is average handling time.",
        )
        response = KnowledgeIndex([record]).answer("What is Erlang C?")
        self.assertEqual(response["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertEqual(response["answer"], INSUFFICIENT_APPROVED_KNOWLEDGE)
        self.assertEqual(response["citations"], [])

    def test_conflicting_approved_sources_are_flagged_and_not_merged(self) -> None:
        first = _record(
            "coverage-definition-one",
            "DEFINITION",
            "Coverage",
            "Coverage is available capacity divided by requirement.",
            topic="capacity-planning",
            canonical_key="definition.coverage",
            source_file="Capacity A.md",
        )
        second = _record(
            "coverage-definition-two",
            "DEFINITION",
            "Coverage",
            "Coverage is requirement divided by available capacity.",
            topic="capacity-planning",
            canonical_key="definition.coverage",
            source_file="Capacity B.md",
        )
        response = KnowledgeIndex([first, second]).answer("What is coverage?")
        self.assertEqual(response["status"], "CONFLICT_WARNING")
        self.assertEqual(response["answer"], INSUFFICIENT_APPROVED_KNOWLEDGE)
        self.assertEqual(len(response["conflict_ids"]), 1)
        self.assertGreaterEqual(len(response["citations"]), 2)

    def test_metadata_filters_preserve_source_context(self) -> None:
        workbook = _record(
            "capacity-sheet-record",
            "DEFINITION",
            "Requirement",
            "Requirement is the staffing needed for workload.",
            topic="capacity-planning",
            source_file="Capacity Model.xlsx",
            sheet="Requirements",
        )
        other = _record(
            "capacity-other-record",
            "DEFINITION",
            "Requirement",
            "Requirement is an unrelated planning term.",
            topic="forecasting",
            source_file="Forecast.md",
        )
        results = KnowledgeIndex([workbook, other]).search(
            "What is requirement?",
            RetrievalFilters(source_files=("Capacity Model.xlsx",), sheet_names=("Requirements",)),
        )
        self.assertEqual([item.knowledge_version_id for item in results], ["capacity-sheet-record"])

    def test_json_integration_keeps_unapproved_records_out_of_normal_mode(self) -> None:
        approved = _record("json-approved", "DEFINITION", "FTE", "FTE means full-time equivalent.")
        draft = _record("json-draft", "DEFINITION", "FTE", "Draft value", lifecycle="DRAFT", approval="DRAFT")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "knowledge_records.json"
            path.write_text(json.dumps([approved, draft]), encoding="utf-8")
            response = KnowledgeIndex.from_json(path).answer("What is FTE?")
        self.assertEqual(response["status"], "ANSWERED")
        self.assertEqual(response["evidence"][0]["knowledge_version_id"], "json-approved")


if __name__ == "__main__":
    unittest.main()

