from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from wfm_ingestion.utils import stable_id
from wfm_retrieval import KnowledgeIndex
from wfm_curation.models import CurationError, KNOWLEDGE_STATUSES, STATUS_TRANSITIONS
from wfm_curation.store import KnowledgeCurationStore
from wfm_curation.service import KnowledgeCurationService
from wfm_curation.cli import main as cli_main
from wfm_ask.app import AskWfmApplication, create_application


def _make_record(
    version: str,
    kind: str,
    title: str,
    content: str,
    *,
    source_file: str = "wfm-reference-24.md",
    topic: str = "wfm-foundations",
    lifecycle: str = "DRAFT",
    approval: str = "NOT_STARTED",
    authority: str = "GLOBAL_STANDARD",
    sensitivity: str = "NORMAL_USER",
    quality_flags: list[str] | None = None,
) -> dict:
    doc_id = stable_id("source_document", source_file)
    rev_id = stable_id("source_revision", doc_id, "test")
    loc_id = stable_id("source_location", rev_id, version)
    return {
        "knowledge_item_id": stable_id("knowledge_item", title),
        "knowledge_version_id": version,
        "canonical_key": f"{kind.lower()}.{title.lower().replace(' ', '_')}",
        "knowledge_type": kind,
        "title": title,
        "lifecycle_status": lifecycle,
        "approval_status": approval,
        "authority_class": authority,
        "sensitivity": sensitivity,
        "source_quality_flags": quality_flags or [],
        "primary_topic": topic,
        "category": kind.lower(),
        "tags": [kind.lower(), "wfm"],
        "original_content": content,
        "normalized_content": content,
        "content_hash": stable_id("content", content),
        "statement": content,
        "source_file": source_file,
        "source_references": [
            {
                "source_document_id": doc_id,
                "source_revision_id": rev_id,
                "source_location_id": loc_id,
                "relationship_type": "DIRECT",
                "source_file": source_file,
                "source_type": "MARKDOWN" if source_file.endswith(".md") else "EXCEL",
                "locator": {"section_path": title, "line_start": 10, "line_end": 20},
            }
        ],
    }


class KnowledgeCurationStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_curation.db"
        self.store = KnowledgeCurationStore(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_store_initialization_and_audit_logging(self) -> None:
        self.store.record_transition(
            knowledge_version_id="ver_001",
            from_status="DRAFT",
            to_status="IN_REVIEW",
            actor="curator_1",
            notes="Ready for review",
            metadata={"source": "test"},
        )
        history = self.store.get_audit_history("ver_001")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["knowledge_version_id"], "ver_001")
        self.assertEqual(history[0]["from_status"], "DRAFT")
        self.assertEqual(history[0]["to_status"], "IN_REVIEW")
        self.assertEqual(history[0]["actor"], "curator_1")
        self.assertEqual(history[0]["notes"], "Ready for review")

    def test_apply_to_records_updates_memory(self) -> None:
        records = [
            _make_record("v1", "DEFINITION", "Shrinkage", "Shrinkage content", lifecycle="DRAFT"),
            _make_record("v2", "FORMULA", "Erlang C", "Erlang C formula", lifecycle="DRAFT"),
        ]
        self.store.save_curation_records(records)
        self.store.record_transition("v1", "DRAFT", "APPROVED", "curator", "Approved manually")

        # Now simulate a fresh in-memory record list and apply DB state to it
        fresh_records = [
            _make_record("v1", "DEFINITION", "Shrinkage", "Shrinkage content", lifecycle="DRAFT"),
            _make_record("v2", "FORMULA", "Erlang C", "Erlang C formula", lifecycle="DRAFT"),
        ]
        fresh_records = self.store.apply_to_records(fresh_records)
        self.assertEqual(fresh_records[0]["lifecycle_status"], "APPROVED")
        self.assertEqual(fresh_records[0]["approval_status"], "APPROVED")
        self.assertEqual(fresh_records[1]["lifecycle_status"], "DRAFT")


class KnowledgeCurationServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "service_test.db"
        self.store = KnowledgeCurationStore(self.db_path)

        self.records = [
            _make_record("rec_shrinkage", "DEFINITION", "Shrinkage", "Shrinkage definition", source_file="wfm-reference-24.md"),
            _make_record("rec_aht", "FORMULA", "Average Handle Time", "AHT formula", source_file="wfm-reference-24.md"),
            _make_record(
                "rec_excel_err",
                "FORMULA",
                "Excel Formula Error",
                "Erroneous formula #REF!",
                source_file="CAP Booking TTT.xlsx",
                quality_flags=["CACHED_FORMULA_ERROR:#REF!"],
            ),
            _make_record(
                "rec_unverified",
                "CONCEPT",
                "Unverified Local Rule",
                "Local staffing rule",
                source_file="local-memo.md",
                authority="LOCAL_POLICY",
            ),
        ]
        self.service = KnowledgeCurationService(self.records, self.store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_single_record_approval_and_transitions(self) -> None:
        # 1. DRAFT -> IN_REVIEW
        res1 = self.service.submit_for_review("rec_shrinkage", actor="author1", notes="Please review")
        self.assertEqual(res1["lifecycle_status"], "IN_REVIEW")

        # 2. IN_REVIEW -> APPROVED
        res2 = self.service.approve_record("rec_shrinkage", actor="lead_curator", notes="Verified against global standard")
        self.assertEqual(res2["lifecycle_status"], "APPROVED")
        self.assertEqual(res2["approval_status"], "APPROVED")

        # 3. APPROVED -> ARCHIVED
        res3 = self.service.archive_record("rec_shrinkage", actor="qa_lead", notes="Archived old version")
        self.assertEqual(res3["lifecycle_status"], "ARCHIVED")
        self.assertEqual(res3["approval_status"], "ARCHIVED")

        # 4. Invalid transition directly from ARCHIVED to APPROVED raises CurationError
        with self.assertRaises(CurationError) as ctx:
            self.service.approve_record("rec_shrinkage", actor="lead_curator", notes="Direct approve from archived")
        self.assertIn("Invalid status transition", str(ctx.exception))

    def test_bulk_approval_guardrails(self) -> None:
        # Guardrail 1: confirm must be True
        with self.assertRaises(CurationError) as ctx:
            self.service.bulk_approve(
                {"source_file": "wfm-reference-24.md", "actor": "curator", "notes": "bulk approve", "confirm": False}
            )
        self.assertIn("confirm=True", str(ctx.exception))

        # Guardrail 2: blind bulk approval without filters is rejected
        with self.assertRaises(CurationError) as ctx:
            self.service.bulk_approve({"actor": "curator", "notes": "bulk approve everything", "confirm": True})
        self.assertIn("at least one explicit filter criterion", str(ctx.exception))

        # Preview bulk approval
        preview = self.service.preview_bulk_approve({"source_file": "wfm-reference-24.md"})
        self.assertEqual(preview["match_count"], 2)

        # Execute safe bulk approve
        result = self.service.bulk_approve(
            {"source_file": "wfm-reference-24.md", "actor": "lead_curator", "notes": "Batch approve standard docs", "confirm": True}
        )
        self.assertEqual(result["approved_count"], 2)

        # Check in-memory state updated
        shrinkage = self.service.get_record("rec_shrinkage")
        aht = self.service.get_record("rec_aht")
        excel_rec = self.service.get_record("rec_excel_err")
        self.assertEqual(shrinkage["lifecycle_status"], "APPROVED")
        self.assertEqual(aht["lifecycle_status"], "APPROVED")
        self.assertEqual(excel_rec["lifecycle_status"], "DRAFT")

    def test_deterministic_bootstrap_foundational_standards(self) -> None:
        # Requires confirm=True
        with self.assertRaises(CurationError):
            self.service.bootstrap_foundational_seed(confirm=False)

        # Execute bootstrap
        res = self.service.bootstrap_foundational_seed(confirm=True, actor="bootstrap_admin", notes="Seed bootstrap")
        self.assertEqual(res["approved_count"], 2)
        self.assertEqual(res["skipped_due_to_flags"], 1)

        # Excel record with flags and local policy remained unapproved
        excel_rec = self.service.get_record("rec_excel_err")
        local_rec = self.service.get_record("rec_unverified")
        self.assertEqual(excel_rec["lifecycle_status"], "DRAFT")
        self.assertEqual(local_rec["lifecycle_status"], "DRAFT")

    def test_curation_pagination_offset_limit_aliases(self) -> None:
        """offset/limit must resolve to the same slice as page/page_size."""
        legacy = self.service.list_records({"offset": 1, "limit": 2})
        canonical = self.service.list_records({"page": 1, "page_size": 2})
        self.assertEqual(legacy["page"], canonical["page"])
        self.assertEqual(legacy["page_size"], canonical["page_size"])
        self.assertEqual(
            [r["knowledge_version_id"] for r in legacy["items"]],
            [r["knowledge_version_id"] for r in canonical["items"]],
        )
        second = self.service.list_records({"offset": 2, "limit": 2})
        self.assertEqual(second["page"], 2)
        self.assertEqual(second["page_size"], 2)

    def test_curation_status_exhaustive_accounting(self) -> None:
        """Verify that all records are exhaustively accounted for in status distribution."""
        # Baseline check
        stats = self.service.get_statistics()
        self.assertEqual(stats["total"], 4)
        sum_statuses = sum(stats["status_counts"].values())
        self.assertEqual(sum_statuses, stats["total"])

        # Transition records to distinct states
        self.service.submit_for_review("rec_shrinkage", actor="curator_1")
        self.service.approve_record("rec_aht", actor="lead_curator")
        self.service.submit_for_review("rec_excel_err", actor="curator_2")
        self.service.reject_record("rec_excel_err", actor="qa_auditor")
        # rec_unverified remains DRAFT

        stats_after = self.service.get_statistics()
        self.assertEqual(stats_after["status_counts"]["IN_REVIEW"], 1)
        self.assertEqual(stats_after["status_counts"]["APPROVED"], 1)
        self.assertEqual(stats_after["status_counts"]["REJECTED"], 1)
        self.assertEqual(stats_after["status_counts"]["DRAFT"], 1)
        self.assertEqual(stats_after["status_counts"]["ARCHIVED"], 0)

        # Exhaustive accounting assertion:
        # approved_count + draft_count + in_review_count + rejected_count + archived_count == total
        counts = stats_after["status_counts"]
        total_accounted = (
            counts["APPROVED"]
            + counts["DRAFT"]
            + counts["IN_REVIEW"]
            + counts["REJECTED"]
            + counts["ARCHIVED"]
        )
        self.assertEqual(total_accounted, stats_after["total"])
        self.assertEqual(total_accounted, len(self.records))


class DeadlockResolutionAndRetrievalTests(unittest.TestCase):
    """
    Verifies that the Knowledge Approval Deadlock is completely resolved:
    1. Initially, Ask WFM refuses all questions when records are DRAFT.
    2. Once curated/approved, Ask WFM immediately retrieves and answers with valid citations.
    3. Question generation successfully leverages the newly approved records.
    """

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "app_test.db")

        # Create records mimicking the actual ingested state (all in DRAFT / NOT_STARTED)
        self.raw_records = [
            _make_record(
                "wfm_std_shrinkage",
                "DEFINITION",
                "Shrinkage",
                "Shrinkage represents the proportion of scheduled or paid time that staff are unavailable to handle customer interactions due to breaks, training, vacation, or illness.",
                source_file="wfm-reference-24.md",
                topic="shrinkage",
                lifecycle="DRAFT",
                approval="NOT_STARTED",
            ),
            _make_record(
                "wfm_std_aht",
                "FORMULA",
                "Average Handle Time",
                "AHT is the sum of total talk time, total hold time, and total after-call work divided by total calls handled.",
                source_file="wfm-reference-24.md",
                topic="aht",
                lifecycle="DRAFT",
                approval="NOT_STARTED",
            ),
        ]
        self.knowledge_json_path = Path(self.temp_dir.name) / "knowledge_records.json"
        self.knowledge_json_path.write_text(json.dumps(self.raw_records), encoding="utf-8")

        self.app = create_application(str(self.knowledge_json_path), self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_deadlock_reproduction_and_resolution(self) -> None:
        # Phase 1: Deadlock active - query refuses
        response = self.app.ask({"question": "What is shrinkage?"})
        self.assertEqual(response["answer"], "I couldn't find enough approved knowledge to answer this reliably.")
        self.assertEqual(response["citations"], [])

        # Phase 2: Approve the record via curation workflow
        curation_result = self.app.approve_curation_record(
            "wfm_std_shrinkage",
            {"actor": "lead_curator", "notes": "Approved after technical review against Global Standard v24.0.0"},
        )
        self.assertEqual(curation_result["lifecycle_status"], "APPROVED")

        # Phase 3: Deadlock resolved - Ask WFM now immediately retrieves and cites the approved record!
        response_after = self.app.ask({"question": "What is shrinkage?"})
        self.assertNotEqual(response_after["answer"], "I couldn't find enough approved knowledge to answer this reliably.")
        self.assertTrue(len(response_after["citations"]) >= 1)
        self.assertEqual(response_after["citations"][0]["source_file"], "wfm-reference-24.md")

        # Phase 4: Question generation now succeeds against the newly approved record
        gen_result = self.app.generate_questions({
            "topic": "shrinkage",
            "difficulty": "BEGINNER",
            "question_type": "SHORT_ANSWER",
            "number": 1,
            "created_by": "instructor",
        })
        self.assertEqual(len(gen_result["questions"]), 1)
        self.assertEqual(gen_result["questions"][0]["status"], "DRAFT")

    def test_cli_integration(self) -> None:
        # Test CLI stats
        exit_code = cli_main(["--database", self.db_path, "--knowledge-json", str(self.knowledge_json_path), "stats"])
        self.assertEqual(exit_code, 0)

        # Test CLI approve
        exit_code = cli_main([
            "--database", self.db_path,
            "--knowledge-json", str(self.knowledge_json_path),
            "approve", "wfm_std_shrinkage",
            "--actor", "cli_admin",
            "--notes", "CLI approval test",
        ])
        self.assertEqual(exit_code, 0)

        # Test CLI audit
        exit_code = cli_main([
            "--database", self.db_path,
            "--knowledge-json", str(self.knowledge_json_path),
            "audit", "--version-id", "wfm_std_shrinkage",
        ])
        self.assertEqual(exit_code, 0)

    def test_curation_api_contract_and_static_ui(self) -> None:
        health = self.app.health()
        self.assertEqual(health["curation"], "ready")

        stats = self.app.curation_stats()
        self.assertEqual(stats["total"], 2)

        records = self.app.list_curation_records({"limit": "10"})
        self.assertEqual(len(records["items"]), 2)

        record = self.app.get_curation_record("wfm_std_shrinkage")
        self.assertIsNotNone(record)
        self.assertEqual(record["canonical_key"], "definition.shrinkage")

        # Verify static files exist and contain appropriate markup
        curation_html = Path("wfm_ask/static/curation.html").read_text(encoding="utf-8")
        self.assertIn("Knowledge Curation", curation_html)
        self.assertIn("Bootstrap Standards", curation_html)

        curation_css = Path("wfm_ask/static/curation.css").read_text(encoding="utf-8")
        self.assertIn(".curation-layout", curation_css)

        curation_js = Path("wfm_ask/static/curation.js").read_text(encoding="utf-8")
        self.assertIn("loadRecords", curation_js)

        # Verify navigation topbars link to /curation
        self.assertIn('href="/curation"', Path("wfm_ask/static/index.html").read_text(encoding="utf-8"))
        self.assertIn('href="/curation"', Path("wfm_ask/static/questions.html").read_text(encoding="utf-8"))
        self.assertIn('href="/curation"', Path("wfm_ask/static/quiz.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
