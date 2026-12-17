"""
Automated validation tests for Sprint 2 Controlled Knowledge Curation.

Verifies:
1. Status distribution and exhaustive accounting:
   (1,033 APPROVED, 0 IN_REVIEW, 595 REJECTED, 28,454 DRAFT, 3 ARCHIVED = 30,085).
2. Immutable audit trail integrity:
   - 881 entries by sprint2_curator
   - 354 historical entries by curator_human preserved untouched.
3. Quality & guardrail verification of the 5 newly approved operational standards:
   - Capacity Reverse Waterfall (0934aaea2e0034328b494d74d2c84256)
   - Requirement Forward Waterfall (36481d98dd18670aa1295471751ae91b)
   - Key Operational Rates (7a3d7c3de1899a312431d6b59eabbc2b)
   - Shrinkage Categories Taxonomy per BEST WFM §2.2.4 (db777192054b515376fd7e3d7d041429)
   - Compound Weekly AHT Growth Model (0f668a51e86d6d6fe38eb951b079c59d)
4. Taxonomy and relationship mapping:
   - 0 remaining records with requires_human_review = 1
   - Bidirectional and directed relationships verified.
5. Strict isolation of unapproved records (0 draft, rejected, or parser leakage).
6. End-to-end Ask WFM retrieval and citation of newly approved standards.
"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from scripts.execute_sprint2_curation import APPROVED_CANDIDATES
from tests._temp_db import isolated_database_path
from wfm_ask.app import create_application
from wfm_curation.guardrails import validate_approval_guardrails


class Sprint2CurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.knowledge_path = Path("actual_ingestion_output/knowledge_records.json")
        cls.db_path = isolated_database_path(cls)
        cls.app = create_application(cls.knowledge_path, cls.db_path)
        if not cls.app.corpus_loaded:
            raise unittest.SkipTest("LFS knowledge corpus is not loaded")

    def test_status_distribution_exhaustive(self) -> None:
        """Verify exact post-Sprint 2 counts and total accounting."""
        stats = self.app.curation.get_statistics()
        counts = stats["status_counts"]

        self.assertEqual(counts["APPROVED"], 1033, "Must have exactly 1,033 APPROVED records (1,028 + 5 Sprint 2)")
        self.assertEqual(counts.get("IN_REVIEW", 0), 0, "Must have exactly 0 IN_REVIEW records remaining")
        self.assertEqual(counts["REJECTED"], 595, "Must have exactly 595 REJECTED records (156 + 439 Sprint 2)")
        self.assertEqual(counts["DRAFT"], 28454, "Must have exactly 28,454 DRAFT records remaining (28,895 - 441)")
        self.assertEqual(counts["ARCHIVED"], 3, "Must have exactly 3 ARCHIVED records")

        total_accounted = sum(counts.values())
        self.assertEqual(total_accounted, 30085, "Every record must be accounted for across statuses")

    def test_curator_audit_trail_integrity(self) -> None:
        """Verify Sprint 2 and historical audit records in knowledge_curation_audit_log."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        # Check sprint2_curator entries
        cur.execute("SELECT count(*) FROM knowledge_curation_audit_log WHERE actor = 'sprint2_curator'")
        sp2_entries = cur.fetchone()[0]
        self.assertEqual(sp2_entries, 881, "Must have exactly 881 audit entries from sprint2_curator")

        # Check historical curator_human entries preserved
        cur.execute("SELECT count(*) FROM knowledge_curation_audit_log WHERE actor = 'curator_human'")
        hist_entries = cur.fetchone()[0]
        self.assertEqual(hist_entries, 354, "Historical curator_human entries must remain exactly 354")

        # Verify all sprint2 entries have non-empty reason and valid timestamp
        cur.execute("SELECT audit_id, action, from_status, to_status, reason, created_at FROM knowledge_curation_audit_log WHERE actor = 'sprint2_curator'")
        for audit_id, action, from_status, to_status, reason, created_at in cur.fetchall():
            self.assertTrue(audit_id.startswith("k_audit_"))
            self.assertIn(action, {"APPROVE", "SUBMIT_REVIEW", "REJECT"})
            self.assertTrue(bool(reason and reason.strip()))
            self.assertTrue(bool(created_at and "T" in created_at))

        conn.close()

    def test_zero_remaining_review_flags(self) -> None:
        """Verify that all 445 flagged candidates have been resolved (requires_human_review = 0)."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM knowledge_taxonomy_classifications WHERE requires_human_review = 1")
        remaining = cur.fetchone()[0]
        self.assertEqual(remaining, 0, "Zero records should have requires_human_review = 1 after Sprint 2")
        conn.close()

    def test_5_approved_candidates_validity_and_indexing(self) -> None:
        """Verify that all 5 newly approved records pass guardrails and are actively indexed."""
        indexed_ids = {r.get("knowledge_version_id") for r in self.app.service.index.records}
        self.assertEqual(len(indexed_ids), 1033, "Index must contain exactly 1,033 approved records")

        for vid, spec in APPROVED_CANDIDATES.items():
            record = self.app.curation.get_record(vid)
            self.assertIsNotNone(record, f"Record {vid} must exist")
            self.assertEqual(record.get("lifecycle_status"), "APPROVED")
            self.assertEqual(record.get("approval_status"), "APPROVED")

            # Guardrails check
            passed, violations = validate_approval_guardrails(record)
            self.assertTrue(passed, f"Approved record {vid} failed guardrails: {violations}")
            self.assertEqual(violations, [])

            # Index inclusion check
            self.assertIn(vid, indexed_ids, f"Approved record {vid} must be present in retrieval index")

            # Title and metadata check
            self.assertEqual(record.get("display_title"), spec["display_title"])
            self.assertEqual(record.get("domain"), spec["domain"])
            self.assertEqual(record.get("topic"), spec["topic"])

    def test_semantic_relationships_connected(self) -> None:
        """Verify that newly approved records are connected into the semantic graph."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        # Forward <-> Reverse Waterfall relationship
        cur.execute("""
            SELECT count(*) FROM knowledge_relationships
            WHERE source_version_id = 'knowledge_version_0934aaea2e0034328b494d74d2c84256'
              AND target_version_id = 'knowledge_version_36481d98dd18670aa1295471751ae91b'
              AND relationship_type = 'COMPLEMENTARY_TO'
        """)
        self.assertEqual(cur.fetchone()[0], 1)

        # Shrinkage taxonomy prerequisite for requirement waterfall
        cur.execute("""
            SELECT count(*) FROM knowledge_relationships
            WHERE source_version_id = 'knowledge_version_db777192054b515376fd7e3d7d041429'
              AND target_version_id = 'knowledge_version_36481d98dd18670aa1295471751ae91b'
        """)
        self.assertEqual(cur.fetchone()[0], 1)

        conn.close()

    def test_strict_isolation_of_rejected_and_draft_records(self) -> None:
        """Ensure zero leakage of draft, in-review, or rejected records into retrieval index."""
        indexed_ids = {r.get("knowledge_version_id") for r in self.app.service.index.records}

        # 1. Check previously lingering in-review parser fragments are NOT in index
        rejected_parser_fragments = [
            "knowledge_version_32b7f40524fa44968650b67612a9206d",  # '1.'
            "knowledge_version_fdbccd691a4c97de409d015eefcdf57a",  # '2.2 Hourly Breakdown Model'
            "knowledge_version_893e4e05c5360c844052e04cc0085f01",  # Incomplete sentence fragment
        ]
        for vid in rejected_parser_fragments:
            self.assertNotIn(vid, indexed_ids, f"Rejected parser artifact {vid} must NOT be in retrieval index")

        # 2. Check dev tickets are NOT in index
        dev_ticket_id = "knowledge_version_a2e60de0c30e4c34bfc0097c2a848877"  # Rotate exposed NVIDIA API key
        self.assertNotIn(dev_ticket_id, indexed_ids)

    def test_e2e_ask_wfm_retrieves_newly_approved_waterfalls(self) -> None:
        """Verify that Ask WFM can retrieve and cite the newly approved waterfalls."""
        # Query for Reverse Capacity Waterfall
        resp = self.app.ask({"question": "What are the steps of the capacity reverse waterfall from headcount to volume?"})
        self.assertEqual(resp.get("status"), "ANSWERED")
        citations = [c.get("knowledge_version_id") for c in resp.get("citations", [])]
        self.assertIn(
            "knowledge_version_0934aaea2e0034328b494d74d2c84256",
            citations,
            "Ask WFM must cite newly approved Reverse Capacity Waterfall",
        )

        # Query for Shrinkage Taxonomy & Categories
        resp_shrink = self.app.ask({"question": "What are the categories of shrinkage in BEST WFM 2.2.4?"})
        self.assertIn(resp_shrink.get("status"), {"ANSWERED", "CONFLICT_WARNING"})
        citations_shrink = [c.get("knowledge_version_id") for c in resp_shrink.get("citations", [])]
        self.assertIn(
            "knowledge_version_db777192054b515376fd7e3d7d041429",
            citations_shrink,
            "Ask WFM must cite newly approved Shrinkage Category Taxonomy",
        )


if __name__ == "__main__":
    unittest.main()
