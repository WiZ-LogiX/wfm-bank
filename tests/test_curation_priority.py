from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from wfm_ingestion.utils import stable_id
from wfm_curation.guardrails import (
    check_approval_guardrails_or_raise,
    validate_approval_guardrails,
)
from wfm_curation.priority import CurationPriorityEngine
from wfm_curation.duplicates import DuplicateDetectionEngine
from wfm_curation.models import CurationError
from wfm_curation.store import KnowledgeCurationStore
from wfm_curation.service import KnowledgeCurationService
from wfm_curation.cli import main as cli_main
from wfm_ask.app import AskWfmApplication, create_application
from wfm_auth.models import User, UserRole


def _make_test_record(
    version_id: str,
    title: str,
    content: str,
    *,
    kind: str = "DEFINITION",
    topic: str = "wfm-foundations",
    source_file: str = "wfm-reference-24.md",
    authority: str = "GLOBAL_STANDARD",
    quality_flags: list[str] | None = None,
    include_provenance: bool = True,
) -> dict:
    doc_id = stable_id("source_document", source_file)
    rev_id = stable_id("source_revision", doc_id, "v1")
    loc_id = stable_id("source_location", rev_id, version_id)

    refs = []
    if include_provenance:
        refs.append({
            "source_document_id": doc_id,
            "source_revision_id": rev_id,
            "source_location_id": loc_id,
            "source_file": source_file,
            "source_type": "MARKDOWN" if source_file.endswith(".md") else "EXCEL",
            "locator": {"section_path": title, "line_start": 10, "line_end": 25},
        })

    return {
        "knowledge_item_id": stable_id("knowledge_item", title),
        "knowledge_version_id": version_id,
        "canonical_key": f"{kind.lower()}.{title.lower().replace(' ', '_')}",
        "knowledge_type": kind,
        "title": title,
        "lifecycle_status": "DRAFT",
        "approval_status": "DRAFT",
        "authority_class": authority,
        "sensitivity": "NORMAL_USER",
        "source_quality_flags": quality_flags or [],
        "primary_topic": topic,
        "category": kind.lower(),
        "tags": [kind.lower(), "wfm"],
        "original_content": content,
        "normalized_content": content,
        "content_hash": stable_id("content", content),
        "statement": content,
        "source_references": refs,
    }


class CurationPriorityEngineTests(unittest.TestCase):
    def test_tier_1_scoring_for_clean_gap_topic_standard(self) -> None:
        rec = _make_test_record(
            "v_tier1",
            "Seasonal Forecast Decomposition",
            "Seasonal decomposition separates a time series into trend, seasonal cycle, and irregular residual noise to generate baseline interval forecasts.",
            kind="PROCEDURE",
            topic="forecasting",
            authority="GLOBAL_STANDARD",
        )
        score_info = CurationPriorityEngine.score_record(rec)
        self.assertGreaterEqual(score_info["score"], 75.0)
        self.assertEqual(score_info["tier"], "TIER_1")
        self.assertEqual(score_info["queue_state"], "READY_FOR_REVIEW")
        self.assertIn("+25 Authority (GLOBAL_STANDARD)", score_info["signals"]["reasons"])
        self.assertIn("+20 Topic Need (forecasting)", score_info["signals"]["reasons"])

    def test_tier_5_scoring_for_corrupted_excel_formula(self) -> None:
        rec = _make_test_record(
            "v_corrupt",
            "Broken Shrinkage Total",
            "Shrinkage formula calculation: =#REF! + 0.15",
            kind="FORMULA",
            source_file="Capacity Model.xlsx",
            authority="OPERATIONAL_SPEC",
            quality_flags=["CACHED_FORMULA_ERROR:#REF!"],
        )
        score_info = CurationPriorityEngine.score_record(rec)
        self.assertLess(score_info["score"], 0.0)
        self.assertEqual(score_info["tier"], "TIER_5")
        self.assertEqual(score_info["queue_state"], "CANDIDATE_FOR_REJECTION")
        self.assertIn("-70 Critical Flag (CACHED_FORMULA_ERROR:#REF!)", score_info["signals"]["reasons"])

    def test_fragment_penalty_blocks_toc_numbers(self) -> None:
        rec = _make_test_record(
            "v_toc_num",
            "Table of Contents Item",
            "1.",
            kind="NOTE",
            authority="SECONDARY",
        )
        score_info = CurationPriorityEngine.score_record(rec)
        self.assertLess(score_info["score"], 0.0)
        self.assertEqual(score_info["tier"], "TIER_5")
        self.assertEqual(score_info["queue_state"], "CANDIDATE_FOR_REJECTION")
        self.assertTrue(any("Fragment" in r for r in score_info["signals"]["reasons"]))

    def test_saas_dev_prompt_penalty(self) -> None:
        rec = _make_test_record(
            "v_dev_prompt",
            "Next.js Integration Guide",
            "In my Next.js + Tailwind app, create a reactive form for submitting customer support tickets.",
            kind="CONCEPT",
            authority="SECONDARY",
        )
        score_info = CurationPriorityEngine.score_record(rec)
        self.assertEqual(score_info["queue_state"], "CANDIDATE_FOR_REJECTION")
        self.assertTrue(any("Dev Prompt" in r for r in score_info["signals"]["reasons"]))

    def test_topic_need_differentiates_priority(self) -> None:
        content = "Operational metric calculation for contact center capacity tracking across intraday intervals."
        rec_gap = _make_test_record("v_gap", "Metric", content, topic="financial-and-commercial-wfm", authority="SECONDARY")
        rec_covered = _make_test_record("v_covered", "Metric", content, topic="capacity-planning", authority="SECONDARY")

        score_gap = CurationPriorityEngine.score_record(rec_gap)["score"]
        score_covered = CurationPriorityEngine.score_record(rec_covered)["score"]
        self.assertGreater(score_gap, score_covered)
        self.assertEqual(score_gap - score_covered, 20.0)


class ApprovalQualityGuardrailsTests(unittest.TestCase):
    def test_guardrails_pass_clean_record(self) -> None:
        rec = _make_test_record(
            "v_clean",
            "Erlang C Formula",
            "P_wait = (A^N / N!) * (N / (N - A)) / Sum(A^k / k!)",
            kind="FORMULA",
            topic="capacity-planning",
        )
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertTrue(is_valid)
        self.assertEqual(len(violations), 0)
        # Should not raise
        check_approval_guardrails_or_raise(rec)

    def test_guardrails_block_empty_content(self) -> None:
        rec = _make_test_record("v_empty", "Empty", "   \n\t  ")
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertFalse(is_valid)
        self.assertTrue(any("empty" in v.lower() for v in violations))
        with self.assertRaises(CurationError) as ctx:
            check_approval_guardrails_or_raise(rec)
        self.assertIn("empty", str(ctx.exception).lower())

    def test_guardrails_block_fragments(self) -> None:
        rec = _make_test_record("v_frag", "Bullet Item", "10.")
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertFalse(is_valid)
        self.assertTrue(any("fragment" in v.lower() for v in violations))
        with self.assertRaises(CurationError):
            check_approval_guardrails_or_raise(rec)

    def test_guardrails_block_cached_formula_error(self) -> None:
        rec = _make_test_record(
            "v_flag_err",
            "Formula Error Record",
            "Valid text describing formula calculation",
            quality_flags=["CACHED_FORMULA_ERROR:#VALUE!"],
        )
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertFalse(is_valid)
        self.assertTrue(any("CACHED_FORMULA_ERROR" in v for v in violations))
        with self.assertRaises(CurationError):
            check_approval_guardrails_or_raise(rec)

    def test_guardrails_block_embedded_ref_error(self) -> None:
        rec = _make_test_record(
            "v_embedded_ref",
            "Staff Count",
            "Net requirement = Gross FTE - #REF! * 1.15",
            kind="FORMULA",
        )
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertFalse(is_valid)
        self.assertTrue(any("#REF!" in v for v in violations))
        with self.assertRaises(CurationError):
            check_approval_guardrails_or_raise(rec)

    def test_guardrails_block_missing_provenance(self) -> None:
        rec = _make_test_record(
            "v_no_prov",
            "Unattributed Claim",
            "Standard call center shrinkage rate is 32 percent.",
            include_provenance=False,
        )
        rec.pop("source_file", None)
        is_valid, violations = validate_approval_guardrails(rec)
        self.assertFalse(is_valid)
        self.assertTrue(any("provenance" in v.lower() for v in violations))
        with self.assertRaises(CurationError):
            check_approval_guardrails_or_raise(rec)


class DuplicateDetectionEngineTests(unittest.TestCase):
    def test_duplicate_detection_recommends_merge_for_identical_content(self) -> None:
        content = "Net staffing requirement calculation after factoring in operational shrinkage percentage."
        r1 = _make_test_record("v_dup_1", "Net Staffing Calculation", content, kind="FORMULA")
        r2 = _make_test_record("v_dup_2", "Net Staffing Calculation", content, kind="FORMULA")

        engine = DuplicateDetectionEngine([r1, r2])
        dups = engine.find_duplicates(r1)
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["knowledge_version_id"], "v_dup_2")
        self.assertEqual(dups[0]["recommended_action"], "MERGE")

    def test_duplicate_detection_recommends_reject_for_corrupted_duplicate(self) -> None:
        clean = _make_test_record("v_clean_dup", "Intraday Surge Policy", "Policy for routing surge call volume.")
        corrupt = _make_test_record(
            "v_corrupt_dup",
            "Intraday Surge Policy",
            "Policy for routing surge call volume with error #VALUE!",
            quality_flags=["CACHED_FORMULA_ERROR:#VALUE!"],
        )

        engine = DuplicateDetectionEngine([clean, corrupt])
        dups = engine.find_duplicates(clean)
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["recommended_action"], "REJECT_DUPLICATE")


class CurationServiceAndQueueTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_queue.db"
        self.store = KnowledgeCurationStore(self.db_path)

        self.records = [
            _make_test_record(
                "rec_tier1_forecasting",
                "Forecasting Moving Average",
                "Moving average smooths out high-frequency noise by averaging consecutive historical intervals.",
                kind="PROCEDURE",
                topic="forecasting",
                authority="GLOBAL_STANDARD",
            ),
            _make_test_record(
                "rec_tier2_financial",
                "Gross Margin Calculation",
                "Gross margin equals revenue minus fully loaded labor cost divided by revenue.",
                kind="FORMULA",
                topic="wfm-foundations",
                authority="SECONDARY",
            ),
            _make_test_record(
                "rec_corrupt_draft",
                "Corrupt Capacity Row",
                "Cell formula with error: =#REF!",
                kind="FORMULA",
                topic="capacity-planning",
                quality_flags=["CACHED_FORMULA_ERROR:#REF!"],
            ),
            _make_test_record(
                "rec_toc_fragment",
                "TOC Fragment",
                "1.",
                topic="wfm-foundations",
                authority="SECONDARY",
            ),
        ]
        self.service = KnowledgeCurationService(self.records, self.store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_guardrails_prevent_corrupted_record_approval(self) -> None:
        with self.assertRaises(CurationError) as ctx:
            self.service.approve("rec_corrupt_draft", actor="curator_1", notes="Attempting bad approve")
        self.assertIn("quality guardrails", str(ctx.exception))
        self.assertIn("CACHED_FORMULA_ERROR", str(ctx.exception))

        # Check status remained DRAFT
        rec = self.service.get_record("rec_corrupt_draft")
        self.assertEqual(rec["approval_status"], "DRAFT")

    def test_guardrails_allow_clean_record_approval(self) -> None:
        res = self.service.approve("rec_tier1_forecasting", actor="lead_curator", notes="Verified")
        self.assertEqual(res["approval_status"], "APPROVED")
        rec = self.service.get_record("rec_tier1_forecasting")
        self.assertEqual(rec["approval_status"], "APPROVED")

    def test_bulk_approve_skips_corrupted_records(self) -> None:
        # Attempt to bulk approve capacity-planning (which has rec_corrupt_draft)
        res = self.service.bulk_approve({
            "topic": "capacity-planning",
            "actor": "admin",
            "confirmed": True,
        })
        # Should approve 0 records because the only match is corrupted
        self.assertEqual(res["approved_count"], 0)
        rec = self.service.get_record("rec_corrupt_draft")
        self.assertEqual(rec["approval_status"], "DRAFT")

    def test_get_curation_queue_ranking_and_filters(self) -> None:
        # Full queue
        queue = self.service.get_curation_queue()
        self.assertEqual(queue["total"], 4)
        self.assertEqual(queue["tier_counts"]["TIER_1"], 1)
        self.assertEqual(queue["tier_counts"]["TIER_2"], 1)
        self.assertEqual(queue["tier_counts"]["TIER_5"], 2)

        # Ranked descending by score: TIER_1 first
        self.assertEqual(queue["items"][0]["knowledge_version_id"], "rec_tier1_forecasting")
        self.assertEqual(queue["items"][0]["tier"], "TIER_1")

        # Filter by tier TIER_1
        q_t1 = self.service.get_curation_queue({"tier": "TIER_1"})
        self.assertEqual(q_t1["total"], 1)
        self.assertEqual(q_t1["items"][0]["knowledge_version_id"], "rec_tier1_forecasting")

        # Filter by state READY_FOR_REVIEW
        q_ready = self.service.get_curation_queue({"state": "READY_FOR_REVIEW"})
        self.assertEqual(q_ready["total"], 2)
        v_ids = [item["knowledge_version_id"] for item in q_ready["items"]]
        self.assertIn("rec_tier1_forecasting", v_ids)
        self.assertIn("rec_tier2_financial", v_ids)

    def test_get_record_enriches_priority_duplicates_and_guardrails(self) -> None:
        rec = self.service.get_record("rec_tier1_forecasting")
        self.assertIn("curation_priority", rec)
        self.assertIn("duplicate_suggestions", rec)
        self.assertIn("guardrail_status", rec)

        self.assertEqual(rec["curation_priority"]["tier"], "TIER_1")
        self.assertTrue(rec["guardrail_status"]["eligible_for_approval"])
        self.assertEqual(len(rec["guardrail_status"]["violations"]), 0)

        # Corrupt record inspection
        corrupt = self.service.get_record("rec_corrupt_draft")
        self.assertEqual(corrupt["curation_priority"]["tier"], "TIER_5")
        self.assertFalse(corrupt["guardrail_status"]["eligible_for_approval"])
        self.assertGreaterEqual(len(corrupt["guardrail_status"]["violations"]), 1)


class CurationQueueApiAndCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.knowledge_json = Path(self.temp_dir.name) / "test_knowledge.json"
        self.db_path = Path(self.temp_dir.name) / "test_app.db"

        self.records = [
            _make_test_record(
                "kb_t1",
                "Multiskill Overflow Policy",
                "Multiskill routing defines cross-queue reserve capacity and dynamic overflow thresholds.",
                topic="routing-and-multiskill",
                authority="GLOBAL_STANDARD",
            ),
            _make_test_record(
                "kb_junk",
                "Corrupt Row",
                "Broken =#VALUE!",
                quality_flags=["CACHED_FORMULA_ERROR:#VALUE!"],
            ),
        ]
        self.knowledge_json.write_text(json.dumps(self.records), encoding="utf-8")
        self.app = create_application(
            knowledge_path=self.knowledge_json,
            database_path=self.db_path,
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_application_facade_curation_queue(self) -> None:
        res = self.app.curation_queue({"tier": "TIER_1"})
        self.assertEqual(res["total"], 1)
        self.assertEqual(res["items"][0]["knowledge_version_id"], "kb_t1")

    def test_cli_queue_subcommand(self) -> None:
        exit_code = cli_main([
            "--knowledge-json", str(self.knowledge_json),
            "--database", str(self.db_path),
            "queue",
            "--tier", "TIER_1",
            "--limit", "5",
        ])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
