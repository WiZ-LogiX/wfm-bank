from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from wfm_ingestion.utils import stable_id
from wfm_retrieval.engine import KnowledgeIndex
from wfm_ask.app import AskWfmApplication, create_application
from wfm_ask.service import AskWfmService
from wfm_ask.store import ConversationStore
from wfm_curation import KnowledgeCurationService, KnowledgeCurationStore
from wfm_questions import KnowledgeSourceCatalog, QuestionBankService, QuestionBankStore, QuestionGenerationService
from wfm_quiz import QuizService, QuizStore


def _record(
    version: str,
    knowledge_type: str,
    title: str,
    content: str,
    *,
    topic: str = "wfm-foundations",
    source_file: str = "wfm_doc.md",
    lifecycle: str = "APPROVED",
    approval: str = "APPROVED",
    canonical_key: str | None = None,
) -> dict:
    doc_id = stable_id("source_document", source_file)
    rev_id = stable_id("source_revision", doc_id, "hash")
    loc_id = stable_id("source_location", rev_id, version)
    return {
        "knowledge_item_id": stable_id("knowledge_item", canonical_key or title),
        "knowledge_version_id": version,
        "canonical_key": canonical_key or f"{knowledge_type.lower()}.{title.lower().replace(' ', '_')}",
        "knowledge_type": knowledge_type,
        "title": title,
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
        "source_references": [
            {
                "source_document_id": doc_id,
                "source_revision_id": rev_id,
                "source_location_id": loc_id,
                "relationship_type": "DIRECT",
                "source_file": source_file,
                "source_type": "MARKDOWN",
                "locator": {"section_path": title, "line_start": 1, "line_end": 10},
            }
        ],
    }


class Phase2AOptimizationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)
        self.db_path = self.temp_path / "test.sqlite3"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _build_test_app(self, records: list[dict]) -> tuple[AskWfmApplication, Path]:
        k_path = self.temp_path / "records.json"
        k_path.write_text(json.dumps(records), encoding="utf-8")
        app = create_application(k_path, self.db_path)
        return app, k_path

    def test_approved_only_indexing_ignores_draft_and_in_review(self) -> None:
        app1 = _record("app_1", "DEFINITION", "Shrinkage", "Shrinkage is unavailable paid time.", lifecycle="APPROVED", approval="APPROVED")
        draft1 = _record("draft_1", "DEFINITION", "Adherence", "Draft adherence definition.", lifecycle="DRAFT", approval="NOT_STARTED")
        review1 = _record("rev_1", "DEFINITION", "Occupancy", "In-review occupancy definition.", lifecycle="IN_REVIEW", approval="IN_REVIEW")

        app, _ = self._build_test_app([app1, draft1, review1])

        # KnowledgeIndex must ONLY contain the single approved record in records and entries
        self.assertEqual(len(app.service.index.records), 1)
        self.assertEqual(len(app.service.index._entries), 1)
        self.assertEqual(app.service.index.records[0]["knowledge_version_id"], "app_1")

        # Curation service must retain all 3 records
        self.assertEqual(len(app.curation.records), 3)
        stats = app.curation.get_statistics()
        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["status_counts"]["APPROVED"], 1)
        self.assertEqual(stats["status_counts"]["DRAFT"], 1)
        self.assertEqual(stats["status_counts"]["IN_REVIEW"], 1)

    def test_curation_transition_triggers_dynamic_index_refresh(self) -> None:
        app1 = _record("app_1", "DEFINITION", "Shrinkage", "Shrinkage is unavailable paid time.", lifecycle="APPROVED", approval="APPROVED")
        draft1 = _record("draft_1", "DEFINITION", "Adherence", "Adherence is scheduled vs actual compliance.", lifecycle="DRAFT", approval="NOT_STARTED")

        app, _ = self._build_test_app([app1, draft1])

        # Step 1: Draft term is initially unreachable
        res1 = app.ask({"question": "What is adherence?"})
        self.assertEqual(res1["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertEqual(len(app.service.index.records), 1)

        # Step 2: Approve the draft record
        app.approve_curation_record("draft_1", {"actor": "curator_lead", "reason": "Standard verified"})

        # Step 3: Index must have grown immediately and term is retrievable
        self.assertEqual(len(app.service.index.records), 2)
        self.assertEqual(len(app.service.index._entries), 2)
        res2 = app.ask({"question": "What is adherence?"})
        self.assertEqual(res2["status"], "ANSWERED")
        self.assertEqual(res2["citations"][0]["knowledge_version_id"], "draft_1")

        # Step 4: Archive the newly approved record
        app.archive_curation_record("draft_1", {"actor": "curator_lead", "reason": "Deprecated"})

        # Step 5: Index drops back to 1 and term is again unreachable
        self.assertEqual(len(app.service.index.records), 1)
        self.assertEqual(len(app.service.index._entries), 1)
        res3 = app.ask({"question": "What is adherence?"})
        self.assertEqual(res3["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")

    def test_draft_and_in_review_adversarial_isolation(self) -> None:
        app1 = _record("app_1", "DEFINITION", "Shrinkage", "Shrinkage is unavailable paid time.", lifecycle="APPROVED", approval="APPROVED")
        secret_draft = _record("draft_secret", "DEFINITION", "SuperConfidentialDraft", "Secret token XYZ_UNAPPROVED_TOKEN", lifecycle="DRAFT", approval="NOT_STARTED")
        secret_review = _record("rev_secret", "DEFINITION", "InReviewSecret", "Secret token ABC_IN_REVIEW_TOKEN", lifecycle="IN_REVIEW", approval="IN_REVIEW")

        app, _ = self._build_test_app([app1, secret_draft, secret_review])

        # Direct search on draft token
        res_draft = app.ask({"question": "What is XYZ_UNAPPROVED_TOKEN?"})
        self.assertEqual(res_draft["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertNotIn("XYZ_UNAPPROVED_TOKEN", res_draft["answer"])
        self.assertEqual(len(res_draft["citations"]), 0)

        # Direct search on review token
        res_rev = app.ask({"question": "What is ABC_IN_REVIEW_TOKEN?"})
        self.assertEqual(res_rev["status"], "INSUFFICIENT_APPROVED_KNOWLEDGE")
        self.assertNotIn("ABC_IN_REVIEW_TOKEN", res_rev["answer"])
        self.assertEqual(len(res_rev["citations"]), 0)

    def test_bulk_approve_and_bootstrap_trigger_refresh(self) -> None:
        rec1 = _record("b1", "DEFINITION", "Term One", "Term one content.", lifecycle="DRAFT", approval="NOT_STARTED", topic="capacity")
        rec2 = _record("b2", "DEFINITION", "Term Two", "Term two content.", lifecycle="DRAFT", approval="NOT_STARTED", topic="capacity")

        app, _ = self._build_test_app([rec1, rec2])
        self.assertEqual(len(app.service.index.records), 0)

        # Bulk approve topic 'capacity'
        bulk_res = app.bulk_approve_records({
            "filters": {"topic": "capacity"},
            "actor": "admin_user",
            "reason": "Bulk signoff",
            "confirmed": True,
        })
        self.assertEqual(bulk_res["approved_count"], 2)

        # Index should now contain 2 records
        self.assertEqual(len(app.service.index.records), 2)
        self.assertEqual(len(app.service.index._entries), 2)

    def test_index_rebuild_concurrency_and_fail_closed(self) -> None:
        rec = _record("app_1", "DEFINITION", "Erlang C", "Erlang C queue formula.", lifecycle="APPROVED", approval="APPROVED")
        app, _ = self._build_test_app([rec])

        errors = []

        def worker():
            try:
                for _ in range(5):
                    app.refresh_index()
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0)
        self.assertEqual(len(app.service.index.records), 1)

    def test_production_scale_approved_only_metrics(self) -> None:
        # Verify the production application behaves under Phase 2A Option B
        prod_json = Path("actual_ingestion_output/knowledge_records.json")
        if not prod_json.exists():
            self.skipTest("Production knowledge JSON not present")

        import shutil
        prod_db = Path("ask_wfm.sqlite3")
        isolated_db = self.temp_path / "isolated_ask_wfm.sqlite3"
        if prod_db.exists():
            shutil.copy2(prod_db, isolated_db)
        app = create_application(prod_json, isolated_db if isolated_db.exists() else prod_db)
        curation_stats = app.curation.get_statistics()
        approved_count = curation_stats["status_counts"]["APPROVED"]
        # Approved records in the active retrieval index match curation
        self.assertEqual(len(app.service.index.records), approved_count)
        # Chunking is enabled: there is at least one index entry per approved record,
        # and every entry belongs to an approved record.
        self.assertGreaterEqual(len(app.service.index._entries), approved_count)
        approved_ids = {r.get("knowledge_version_id") for r in app.service.index.records}
        for entry in app.service.index._entries:
            self.assertIn(entry.record.get("knowledge_version_id"), approved_ids)
        # All 30,085 records in curation
        self.assertEqual(curation_stats["total"], 30135)
        self.assertEqual(curation_stats["status_counts"]["APPROVED"], 299)
        self.assertEqual(curation_stats["status_counts"].get("IN_REVIEW", 0), 0)
        self.assertEqual(curation_stats["status_counts"]["REJECTED"], 29833)
        self.assertEqual(curation_stats["status_counts"]["DRAFT"], 0)
        self.assertEqual(curation_stats["status_counts"]["ARCHIVED"], 3)


if __name__ == "__main__":
    unittest.main()
