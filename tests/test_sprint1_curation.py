"""
Automated validation tests for Sprint 1 Controlled Knowledge Curation.

Verifies:
1. Status distribution and exhaustive accounting (1,018 APPROVED, 16 IN_REVIEW, 156 REJECTED, 28,895 DRAFT = 30,085).
2. Immutable audit trail integrity (341 curator_human entries with timestamps, actors, and reasons).
3. Quality & guardrail verification of the 14 newly approved operational records.
4. Strict approved-only retrieval isolation with zero leakage of draft, in-review, or rejected records.
5. End-to-end Ask WFM retrieval and citation of newly approved knowledge.
"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from scripts.execute_sprint1_curation import APPROVED_CANDIDATES, IN_REVIEW_CANDIDATES
from tests._temp_db import isolated_database_path
from wfm_ask.app import create_application
from wfm_curation.guardrails import validate_approval_guardrails


class Sprint1CurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.knowledge_path = Path("actual_ingestion_output/knowledge_records.json")
        cls.db_path = isolated_database_path(cls)
        cls.app = create_application(cls.knowledge_path, cls.db_path)
        if not cls.app.corpus_loaded:
            raise unittest.SkipTest("LFS knowledge corpus is not loaded")

    def test_curation_status_distribution_exhaustive(self) -> None:
        """Verify the exact post-Sprint 1.5 status counts and total accounting."""
        stats = self.app.curation.get_statistics()
        counts = stats["status_counts"]

        self.assertEqual(counts["APPROVED"], 1033, "Must have exactly 1,033 APPROVED records (1,004 baseline + 14 Sprint 1 + 10 Sprint 1.5 + 5 Sprint 2)")
        self.assertEqual(counts.get("IN_REVIEW", 0), 0, "Must have exactly 0 IN_REVIEW records remaining")
        self.assertEqual(counts["REJECTED"], 595, "Must have exactly 595 REJECTED records")
        self.assertEqual(counts["DRAFT"], 28454, "Must have exactly 28,454 DRAFT records remaining")
        self.assertEqual(counts.get("ARCHIVED", 0), 3, "ARCHIVED count must be 3 from Sprint 1.5 consolidation")

        total_accounted = sum(counts.values())
        self.assertEqual(total_accounted, 30085, "Every record must be accounted for across statuses")

    def test_curator_audit_trail_integrity(self) -> None:
        """Verify that all curation transitions generated complete, immutable audit records."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        # Check total curator entries
        cur.execute("SELECT count(*) FROM knowledge_curation_audit_log WHERE actor = 'curator_human'")
        curator_entries_count = cur.fetchone()[0]
        # 341 entries from Sprint 1 + 13 entries from Sprint 1.5 = 354 entries
        self.assertEqual(curator_entries_count, 354, "Must have exactly 354 audit entries from curator_human")

        # Verify all entries have non-empty reason and valid timestamp
        cur.execute("SELECT audit_id, action, from_status, to_status, reason, created_at FROM knowledge_curation_audit_log WHERE actor = 'curator_human'")
        rows = cur.fetchall()
        for audit_id, action, from_status, to_status, reason, created_at in rows:
            self.assertTrue(audit_id.startswith("k_audit_"))
            self.assertIn(action, {"APPROVE", "SUBMIT_REVIEW", "REJECT", "ARCHIVE"})
            self.assertTrue(bool(reason and reason.strip()))
            self.assertTrue(bool(created_at and "T" in created_at))

        conn.close()

    def test_14_approved_candidates_validity_and_indexing(self) -> None:
        """Verify that all 14 newly approved records pass guardrails and are actively indexed."""
        indexed_ids = {r.get("knowledge_version_id") for r in self.app.service.index.records}
        self.assertEqual(len(indexed_ids), 1033, "Index must contain exactly 1,033 approved records")

        for item in APPROVED_CANDIDATES:
            vid = item["version_id"]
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

    def test_strict_isolation_of_unapproved_records(self) -> None:
        """Ensure zero leakage of draft, in-review, or rejected records into retrieval index."""
        indexed_ids = {r.get("knowledge_version_id") for r in self.app.service.index.records}

        # 1. Unapproved and archived records must NOT be indexed
        unapproved_ids = [
            "knowledge_version_893e4e05c5360c844052e04cc0085f01",  # Held in review
            "knowledge_version_fdbccd691a4c97de409d015eefcdf57a",  # Held in review
            "knowledge_version_32b704c32e858db19163e52f53d86fd5",  # Baseline in review
            "knowledge_version_1c388b889adbd998f7044de58b72a432",  # Consolidated & archived
            "knowledge_version_4351e8bb54e2ae5de78d3095a07417ef",  # Consolidated & archived
            "knowledge_version_300e8c19d0fea961b3883d05b18ddef2",  # Consolidated & archived
        ]
        for vid in unapproved_ids:
            self.assertNotIn(vid, indexed_ids, f"Unapproved/archived record {vid} must NOT be in retrieval index")

        # 2. Check rejected candidate is not indexed and cannot be cited
        rejected_dev_ticket_id = "knowledge_version_362ec9488bc5c04c8d2a47d87974ec4b"
        self.assertNotIn(rejected_dev_ticket_id, indexed_ids)

        resp = self.app.ask({"question": "opencode B7 holiday event overlay outlier cleaning"})
        citations = [c.get("knowledge_version_id") for c in resp.get("citations", [])]
        self.assertNotIn(rejected_dev_ticket_id, citations, "Rejected record must never appear in citations")

    def test_e2e_ask_wfm_retrieves_newly_approved_wfm_standard(self) -> None:
        """Verify that Ask WFM answers questions using newly approved knowledge."""
        # Query on Paid Production Hours
        pph_id = "knowledge_version_fe1871c31d4527a7ae6ead2a222dc0b3"
        resp = self.app.ask({"question": "What are Paid Production Hours PPH and what does the Controlling Team note?"})
        self.assertEqual(resp.get("status"), "ANSWERED")
        citations = [c.get("knowledge_version_id") for c in resp.get("citations", [])]
        self.assertIn(pph_id, citations, f"Ask WFM must cite newly approved PPH standard {pph_id}")
        self.assertIn("Paid Production Hours", resp.get("answer", ""))


if __name__ == "__main__":
    unittest.main()
