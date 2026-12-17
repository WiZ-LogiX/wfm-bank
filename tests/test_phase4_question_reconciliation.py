"""
Automated regression tests for Phase 4 Question Bank Reconciliation & Cognitive Cell Expansion.

Verifies:
1. Exact Canonical Question Inventory (87 logical, 87 versions, 74 APPROVED, 11 DRAFT, 2 IN_REVIEW, 0 REJECTED, 0 ARCHIVED).
2. Pagination Safety: Demonstrates that default page_size=50 truncates items to 50 if unpaginated,
   explaining the Sprint 1.5 discrepancy, while page_size=100 retrieves all items.
3. 100% Cognitive Matrix Coverage: Verifies that all 60 topic-cognitive matrix cells (12 topics x 5 levels)
   are populated by approved items following Phase 4 expansion.
4. Pre-expansion Baseline Verification: Verifies that excluding Phase 4 items yields exactly 63 approved items and 49 populated cells.
5. Coverage Analytics Isolation: Ensures DRAFT/IN_REVIEW items do not inflate cognitive cell coverage.
"""

from __future__ import annotations

import sqlite3
import unittest
from collections import Counter
from pathlib import Path

from tests._temp_db import isolated_database_path
from wfm_ask.app import create_application


class Phase4QuestionReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parent.parent
        cls.knowledge_path = cls.repo_root / "actual_ingestion_output" / "knowledge_records.json"
        cls.db_path = isolated_database_path(cls)
        if not cls.db_path.exists():
            raise unittest.SkipTest("Local ask_wfm.sqlite3 not present")
        cls.app = create_application(cls.knowledge_path, cls.db_path)

    def test_canonical_database_inventory(self) -> None:
        """Verify the exact database inventory of questions and versions post-Phase 4 expansion."""
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        total_items = cur.execute("SELECT COUNT(*) FROM question_items").fetchone()[0]
        total_versions = cur.execute("SELECT COUNT(*) FROM question_versions").fetchone()[0]
        approved_count = cur.execute("SELECT COUNT(*) FROM question_versions WHERE status = 'APPROVED'").fetchone()[0]
        draft_count = cur.execute("SELECT COUNT(*) FROM question_versions WHERE status = 'DRAFT'").fetchone()[0]
        in_review_count = cur.execute("SELECT COUNT(*) FROM question_versions WHERE status = 'IN_REVIEW'").fetchone()[0]
        rejected_count = cur.execute("SELECT COUNT(*) FROM question_versions WHERE status = 'REJECTED'").fetchone()[0]
        archived_count = cur.execute("SELECT COUNT(*) FROM question_versions WHERE status = 'ARCHIVED'").fetchone()[0]
        conn.close()

        self.assertEqual(total_items, 87, "Canonical logical questions must be 87 (76 baseline + 11 Phase 4)")
        self.assertEqual(total_versions, 87, "Total versions must be 87 (0 multi-version questions)")
        self.assertEqual(approved_count, 74, "Approved questions must be exactly 74 (63 baseline + 11 Phase 4)")
        self.assertEqual(draft_count, 11, "Draft questions must be exactly 11")
        self.assertEqual(in_review_count, 2, "In-review questions must be exactly 2")
        self.assertEqual(rejected_count, 0, "Rejected questions must be 0")
        self.assertEqual(archived_count, 0, "Archived questions must be 0")

    def test_pagination_safety_and_discrepancy_root_cause(self) -> None:
        """Prove that omitting page_size defaults to 50 items, explaining the Sprint 1.5 50 vs 63 count discrepancy."""
        # Unpaginated / default call (Sprint 1.5 flaw)
        resp_default = self.app.question_bank.list_questions({"status": "APPROVED"}, management=True)
        self.assertEqual(resp_default["total"], 74, "Total field correctly reports 74")
        self.assertEqual(len(resp_default["items"]), 50, "Default page_size=50 truncates items to 50")

        # Explicit page_size=100
        resp_all = self.app.question_bank.list_questions({"status": "APPROVED", "page_size": 100}, management=True)
        self.assertEqual(resp_all["total"], 74)
        self.assertEqual(len(resp_all["items"]), 74, "page_size=100 retrieves all 74 items")

        # Multipage retrieval
        page1 = self.app.question_bank.list_questions({"status": "APPROVED", "page": 1, "page_size": 50}, management=True)
        page2 = self.app.question_bank.list_questions({"status": "APPROVED", "page": 2, "page_size": 50}, management=True)
        self.assertEqual(len(page1["items"]), 50)
        self.assertEqual(len(page2["items"]), 24)
        combined_ids = [q["question_id"] for q in page1["items"]] + [q["question_id"] for q in page2["items"]]
        self.assertEqual(len(combined_ids), 74)
        self.assertEqual(len(set(combined_ids)), 74)

    def test_cognitive_matrix_coverage_post_expansion(self) -> None:
        """Verify that 100% of the cognitive matrix cells (60/60) are populated by APPROVED items."""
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

        resp_all = self.app.question_bank.list_questions({"status": "APPROVED", "page_size": 100}, management=True)
        approved_questions = resp_all["items"]

        matrix = {t: {c: 0 for c in cognitive_tiers} for t in all_12_topics}
        for q in approved_questions:
            t = q["topic"]
            c = q["cognitive_level"]
            matrix[t][c] += 1

        empty_cells = []
        for t in all_12_topics:
            for c in cognitive_tiers:
                if matrix[t][c] == 0:
                    empty_cells.append((t, c))

        self.assertEqual(len(empty_cells), 0, f"Post-expansion must have 0 empty cells, found: {empty_cells}")
        populated_cells = sum(1 for t in all_12_topics for c in cognitive_tiers if matrix[t][c] > 0)
        self.assertEqual(populated_cells, 60, "All 60 cognitive matrix cells must be populated (100.0%)")

    def test_pre_expansion_baseline_reconciliation(self) -> None:
        """Verify that excluding Phase 4 expansion items reconciles precisely to the 63 baseline questions and 49 populated cells."""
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

        resp_all = self.app.question_bank.list_questions({"status": "APPROVED", "page_size": 100}, management=True)
        baseline_questions = [q for q in resp_all["items"] if "phase4-expansion" not in (q.get("tags") or [])]

        self.assertEqual(len(baseline_questions), 63, "Pre-expansion baseline was 63 approved items")

        matrix = {t: {c: 0 for c in cognitive_tiers} for t in all_12_topics}
        for q in baseline_questions:
            t = q["topic"]
            c = q["cognitive_level"]
            matrix[t][c] += 1

        empty_cells = [
            (t, c) for t in all_12_topics for c in cognitive_tiers if matrix[t][c] == 0
        ]
        self.assertEqual(len(empty_cells), 11, "Baseline had exactly 11 empty cognitive cells")
        expected_empty = {
            ("financial-and-commercial-wfm", "UNDERSTAND"),
            ("forecasting", "ANALYZE"),
            ("governance-reporting-and-audit", "UNDERSTAND"),
            ("operational-data-and-tools", "UNDERSTAND"),
            ("real-time-management", "UNDERSTAND"),
            ("routing-and-multiskill", "ANALYZE"),
            ("scheduling-and-employee-convenience", "UNDERSTAND"),
            ("staffing-and-training", "UNDERSTAND"),
            ("vacation-and-timeoff", "UNDERSTAND"),
            ("wfm-foundations", "ANALYZE"),
            ("workload-and-contact-metrics", "UNDERSTAND"),
        }
        self.assertEqual(set(empty_cells), expected_empty)

    def test_analytics_approved_only_cognitive_isolation(self) -> None:
        """Verify that get_coverage_analytics reports cognitive distributions strictly for APPROVED questions."""
        analytics = self.app.question_bank.get_coverage_analytics()
        self.assertEqual(analytics["total_questions"], 87)
        self.assertEqual(analytics["total_approved"], 74)
        self.assertEqual(analytics["total_drafts"], 13)
        self.assertEqual(analytics["cognitive_cells_filled"], 60)
        self.assertEqual(analytics["cognitive_matrix_coverage_percentage"], 100.0)

        # Sum of cognitive distribution must match total_approved (74), not total_questions (87)
        cog_sum = sum(analytics["cognitive_distribution"].values())
        self.assertEqual(cog_sum, 74, "Cognitive distribution must only count approved items")


if __name__ == "__main__":
    unittest.main()
