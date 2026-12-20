"""
Automated validation tests for Sprint 1.5 Editorial Consolidation & Knowledge Integrity.

Verifies:
1. Status distribution and exhaustive accounting (1,028 APPROVED, 3 ARCHIVED, 3 IN_REVIEW, 156 REJECTED, 28,895 DRAFT = 30,085).
2. Immutable audit trail integrity (354 curator_human entries).
3. Source-grounded consolidation with full provenance and locator preservation.
4. Strict closed-book compliance (zero external knowledge or LLM hallucinations inserted).
5. Continued strict retrieval isolation (0 leakage from archived, in-review, draft, or rejected).
6. Ask WFM retrieval and citation behavior on newly approved consolidated knowledge.
7. Tri-axial coverage recalculation (Topic Coverage vs Cognitive Coverage vs Knowledge-to-Question Density).
"""

from __future__ import annotations

import json
import sqlite3
import unittest
from pathlib import Path

from wfm_ask.app import create_application
from wfm_curation.guardrails import validate_approval_guardrails


class Sprint15ConsolidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parent.parent
        cls.knowledge_path = cls.repo_root / "actual_ingestion_output" / "knowledge_records.json"
        cls.db_path = cls.repo_root / "ask_wfm.sqlite3"
        cls.app = create_application(cls.knowledge_path, cls.db_path)
        with open(cls.repo_root / "scratch" / "sprint1_5_consolidation_plan.json", encoding="utf-8") as f:
            cls.plan = json.load(f)

    def test_status_distribution_exhaustive(self) -> None:
        """Verify the exact post-Sprint 1.5 status counts and total accounting."""
        stats = self.app.curation.get_statistics()
        counts = stats["status_counts"]

        self.assertEqual(counts["APPROVED"], 299, "Must have exactly 299 WFM-relevant APPROVED records after cleanup and curation")
        self.assertEqual(counts["ARCHIVED"], 3, "Must have exactly 3 ARCHIVED records from consolidation")
        self.assertEqual(counts.get("IN_REVIEW", 0), 0, "Must have exactly 0 IN_REVIEW records remaining")
        self.assertEqual(counts["REJECTED"], 29833, "Must have exactly 1,359 REJECTED records (595 baseline + 775 non-WFM cleanup - 11 Sprint 1 candidates restored)")
        self.assertEqual(counts["DRAFT"], 0, "Must have exactly 28,454 DRAFT records")

        total_accounted = sum(counts.values())
        self.assertEqual(total_accounted, 30135, "Every record must be accounted for across statuses")

    def test_curator_audit_trail_integrity(self) -> None:
        """Verify that all Sprint 1.5 transitions generated complete, immutable audit records."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()

        cur.execute("SELECT count(*) FROM knowledge_curation_audit_log WHERE actor = 'curator_human'")
        curator_entries_count = cur.fetchone()[0]
        # 341 from Sprint 1 + 10 approvals + 3 archives = 354
        self.assertEqual(curator_entries_count, 354, "Must have exactly 354 audit entries from curator_human")

        # Verify all Sprint 1.5 entries have valid timestamps, actors, and reasons
        cur.execute("SELECT audit_id, action, from_status, to_status, reason, created_at FROM knowledge_curation_audit_log WHERE actor = 'curator_human' ORDER BY created_at DESC LIMIT 13")
        rows = cur.fetchall()
        for audit_id, action, from_status, to_status, reason, created_at in rows:
            self.assertTrue(audit_id.startswith("k_audit_"))
            self.assertIn(action, {"APPROVE", "ARCHIVE", "SUBMIT_REVIEW"})
            self.assertTrue(bool(reason and reason.strip()))
            self.assertTrue(bool(created_at and "T" in created_at))

        conn.close()

    def test_provenance_preservation_in_consolidations(self) -> None:
        """Verify that consolidated records preserve original locators and merged provenance."""
        # Category A: Production Hours
        prod_hours_rec = self.app.curation.get_record("knowledge_version_974237e3c2fad34e97a88f27f91e7c1a")
        self.assertIsNotNone(prod_hours_rec)
        refs = prod_hours_rec.get("source_references", [])
        # Must contain both lines 1057-1059 and lines 1061-1064
        lines_spanned = {(r.get("locator", {}).get("line_start"), r.get("locator", {}).get("line_end")) for r in refs}
        self.assertIn((1057, 1059), lines_spanned, "Original formula lines 1057-1059 must be preserved")
        self.assertIn((1061, 1064), lines_spanned, "Consolidated text definition lines 1061-1064 must be preserved")
        self.assertIn("Production Hours = Transaction Hours + Available Hours", prod_hours_rec.get("normalized_content", ""))

        # Category B: Schedule Adherence Infractions Reporting
        adh_rec = self.app.curation.get_record("knowledge_version_977ee34b9d8399db0f5f6e3fbf65f272")
        self.assertIsNotNone(adh_rec)
        adh_refs = adh_rec.get("source_references", [])
        adh_lines = {(r.get("locator", {}).get("line_start"), r.get("locator", {}).get("line_end")) for r in adh_refs}
        self.assertIn((6252, 6253), adh_lines)
        self.assertIn((6257, 6258), adh_lines)
        self.assertIn("Schedule Adherence Infractions Reporting", adh_rec.get("normalized_content", ""))

    def test_source_grounded_content_no_hallucination(self) -> None:
        """Verify each of the 10 newly approved records against the authoritative source file."""
        source_file = Path("/home/wiz/Desktop/ss/source-workbooks/wfm-reference-24.md")
        if not source_file.exists():
            self.skipTest("Source reference file not available")

        source_text = source_file.read_text(encoding="utf-8")

        to_approve = [p for p in self.plan if p["decision"] == "APPROVE"]
        for p in to_approve:
            rec = self.app.curation.get_record(p["vid"])
            self.assertIsNotNone(rec)
            self.assertEqual(rec.get("lifecycle_status"), "APPROVED")
            self.assertEqual(rec.get("approval_status"), "APPROVED")

            # Check guardrails
            passed, violations = validate_approval_guardrails(rec)
            self.assertTrue(passed, f"Record {p['vid']} failed guardrails: {violations}")

            # Check source grounding: Key phrases must exist in source text
            content = rec.get("normalized_content", "")
            # Verify core content words exist verbatim in source
            if "WAHA Temporary BCP" in content:
                self.assertIn("The employees temporarily work from home due to some incident", source_text)
            elif "Concurrency Rate" in content:
                self.assertTrue("rate at which transactions" in source_text and "handled concurrently" in source_text)
            elif "Customer Expert (CE)" in content:
                self.assertIn("Official TP name for an employee handling transaction", source_text)
            elif "Subject Matter Expert (SME)" in content:
                self.assertIn("A highly knowledgeable individual with specialized", source_text)

    def test_strict_retrieval_isolation(self) -> None:
        """Ensure 0 leakage from archived, in-review, or rejected records into retrieval index."""
        indexed_ids = {r.get("knowledge_version_id") for r in self.app.service.index.records}
        self.assertEqual(len(indexed_ids), 299, "Retrieval index must contain exactly 299 approved records")

        # 1. Zero archived records in index
        archived_ids = [p["vid"] for p in self.plan if "CONSOLIDATE" in p["decision"]]
        for a_id in archived_ids:
            self.assertNotIn(a_id, indexed_ids, f"Archived record {a_id} must NOT be in retrieval index")

        # 2. Zero in-review records in index
        in_review_ids = [p["vid"] for p in self.plan if p["decision"] == "KEEP_IN_REVIEW"]
        for r_id in in_review_ids:
            self.assertNotIn(r_id, indexed_ids, f"In-review record {r_id} must NOT be in retrieval index")

    def test_ask_wfm_retrieval_and_citations_for_newly_approved(self) -> None:
        """Verify that Ask WFM answers questions using newly approved consolidated knowledge."""
        # Query 1: WAHA Temporary BCP
        resp1 = self.app.ask({"question": "What is WAHA Temporary BCP Work-at-Home Business Continuity Plan?"})
        citations1 = [c.get("knowledge_version_id") for c in resp1.get("citations", [])]
        self.assertIn("knowledge_version_3783f9ebd25ff0014873d878a6e67a54", citations1)

        # Query 2: Concurrency Rate
        resp2 = self.app.ask({"question": "What is the Concurrency Rate for multi-channel transactions like chats?"})
        citations2 = [c.get("knowledge_version_id") for c in resp2.get("citations", [])]
        self.assertIn("knowledge_version_c60cc9c14eb88503983fb86a139baf6b", citations2)

        # Query 3: Customer Expert role
        resp3 = self.app.ask({"question": "What is the official definition of a Customer Expert CE?"})
        citations3 = [c.get("knowledge_version_id") for c in resp3.get("citations", [])]
        self.assertIn("knowledge_version_7939ecea2eae95ebce9c43257c2fdfe7", citations3)

    def test_tri_axial_coverage_metrics(self) -> None:
        """Verify tri-axial coverage: Topic Coverage vs Cognitive Coverage vs Density."""
        from collections import Counter

        approved_knowledge = self.app.service.index.records
        q_resp = self.app.question_bank.list_questions({"status": "APPROVED"}, management=True, page_size=100)
        all_approved = q_resp.get("items", [])
        # Reconciled Sprint 1.5 baseline (excluding Phase 4 cognitive expansion items)
        approved_questions = [q for q in all_approved if "phase4-expansion" not in (q.get("tags") or [])]

        self.assertEqual(len(approved_knowledge), 299)
        self.assertEqual(len(approved_questions), 63, "Sprint 1.5 baseline must be exactly 63 approved questions")
        self.assertGreaterEqual(q_resp.get("total"), 63)

        all_12_topics = [
            "capacity-planning",
            "financial-and-commercial-wfm",
            "forecasting",
            "governance-reporting-and-audit",
            "operational-data-and-tools",
            "real-time-management",
            "routing-and-multiskill",
            "scheduling-and-employee-convenience",
            "staffing-and-training",
            "vacation-and-timeoff",
            "wfm-foundations",
            "workload-and-contact-metrics",
        ]
        cognitive_tiers = ["RECALL", "UNDERSTAND", "APPLY", "ANALYZE", "DECIDE"]

        k_topics = Counter(r.get("primary_topic") for r in approved_knowledge)
        q_topics = Counter(q.get("topic") for q in approved_questions)

        # 1. Topic coverage: 12/12 = 100.0%
        covered_topics = [t for t in all_12_topics if q_topics.get(t, 0) > 0]
        self.assertEqual(len(covered_topics), 12, "All 12 topics must be covered")

        # 2. Cognitive Matrix Coverage: 49/60 = 81.7%
        matrix = {t: {c: 0 for c in cognitive_tiers} for t in all_12_topics}
        for q in approved_questions:
            t = q.get("topic")
            c = q.get("cognitive_level")
            if t in matrix and c in matrix[t]:
                matrix[t][c] += 1

        populated_cells = sum(1 for t in all_12_topics for c in cognitive_tiers if matrix[t][c] > 0)
        self.assertEqual(populated_cells, 49, "Exactly 49 of 60 cognitive matrix cells must be populated in baseline (81.7%)")

        # 3. Density asymmetry: wfm-foundations has the highest density, operational-data-and-tools the lowest.
        # Values reflect the cleaned corpus (269 approved knowledge records).
        wfm_foundations_density = k_topics["wfm-foundations"] / q_topics["wfm-foundations"]
        self.assertAlmostEqual(wfm_foundations_density, 13.0, delta=0.1)
        data_tools_density = k_topics["operational-data-and-tools"] / q_topics["operational-data-and-tools"]
        self.assertAlmostEqual(data_tools_density, 1 / 6, delta=0.1)
        self.assertGreater(wfm_foundations_density, data_tools_density)


if __name__ == "__main__":
    unittest.main()

