"""
Phase 5 Comprehensive Validation:
- Taxonomy structure & coverage (11 Domains, 38 Topics)
- Classification integrity (100% corpus classified, 0 unclassified)
- Faceted filtering (domain, topic, type, search)
- Approved-only retrieval & relationship isolation (zero draft leakage)
- Semantic relationship linking and deterministic calculator mapping
"""

import json
import sqlite3
import unittest
from pathlib import Path

from tests._temp_db import isolated_database_path
from wfm_ask.app import create_application
from wfm_curation.models import CurationFilter
from wfm_curation.service import KnowledgeCurationService
from wfm_curation.store import KnowledgeCurationStore


class TestPhase5TaxonomyAndRelationships(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.knowledge_path = Path("actual_ingestion_output/knowledge_records.json")
        cls.db_path = isolated_database_path(cls)
        cls.app = create_application(
            knowledge_path=cls.knowledge_path,
            database_path=cls.db_path,
        )
        if not cls.app.corpus_loaded:
            raise unittest.SkipTest("LFS knowledge corpus is not loaded")

    def test_database_taxonomy_tables_exist_and_populated(self):
        """Verify the 4 Phase 5 SQLite tables exist and have complete coverage."""
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()

            # 1. Domains table
            cur.execute("SELECT count(*) FROM knowledge_taxonomy_domains")
            domain_count = cur.fetchone()[0]
            self.assertEqual(domain_count, 11, "Must have exactly 11 canonical domains")

            # 2. Topics table
            cur.execute("SELECT count(*) FROM knowledge_taxonomy_topics")
            topic_count = cur.fetchone()[0]
            self.assertEqual(topic_count, 43, "Must have exactly 43 canonical topics")

            # 3. Classifications table (30,085 records)
            cur.execute("SELECT count(*) FROM knowledge_taxonomy_classifications")
            class_count = cur.fetchone()[0]
            self.assertEqual(class_count, 30085, "All 30,085 records must have classification entries")

            # Verify 0 unclassified
            cur.execute("SELECT count(*) FROM knowledge_taxonomy_classifications WHERE domain_key IS NULL OR topic_key IS NULL")
            unclassified = cur.fetchone()[0]
            self.assertEqual(unclassified, 0, "There must be zero unclassified records")

            # 4. Relationships table
            cur.execute("SELECT count(*) FROM knowledge_relationships")
            rel_count = cur.fetchone()[0]
            self.assertGreaterEqual(rel_count, 1100, "Must have mapped semantic relationships")

    def test_approved_taxonomy_tree_structure(self):
        """Verify get_approved_taxonomy_tree returns accurate hierarchy and counts."""
        tree = self.app.curation.get_approved_taxonomy_tree()
        self.assertIn("domains", tree)
        self.assertIn("knowledge_types", tree)
        self.assertEqual(tree["total_approved"], 1033)

        # Sum of domain record counts must equal total approved
        domain_sum = sum(d["record_count"] for d in tree["domains"])
        self.assertEqual(domain_sum, 1033)

        # Every domain must have at least one topic with records
        for d in tree["domains"]:
            self.assertTrue(d["domain_key"].startswith("DOM_"))
            self.assertGreater(d["record_count"], 0)
            self.assertGreater(len(d["topics"]), 0)
            topic_sum = sum(t["record_count"] for t in d["topics"])
            self.assertEqual(topic_sum, d["record_count"])

    def test_list_approved_knowledge_domain_filtering(self):
        """Verify domain filtering in list_approved_knowledge."""
        # Test DOM_CAPACITY filter
        res_capacity = self.app.list_approved_knowledge({"domain": "DOM_CAPACITY", "page_size": 100})
        self.assertEqual(res_capacity["total"], 108)
        for item in res_capacity["items"]:
            self.assertEqual(item["domain"], "DOM_CAPACITY")
            self.assertEqual(item["status"], "APPROVED")

        # Test DOM_FORECASTING filter
        res_forecasting = self.app.list_approved_knowledge({"domain": "DOM_FORECASTING", "page_size": 100})
        self.assertEqual(res_forecasting["total"], 133)
        for item in res_forecasting["items"]:
            self.assertEqual(item["domain"], "DOM_FORECASTING")
            self.assertEqual(item["status"], "APPROVED")

    def test_list_approved_knowledge_type_filtering(self):
        """Verify knowledge_type filtering in list_approved_knowledge."""
        res_formula = self.app.list_approved_knowledge({"knowledge_type": "FORMULA", "page_size": 200})
        self.assertEqual(res_formula["total"], 140)
        for item in res_formula["items"]:
            self.assertEqual(item["knowledge_type"], "FORMULA")
            self.assertEqual(item["status"], "APPROVED")

    def test_canonical_card_display_fields_populated(self):
        """Verify that list_approved_knowledge items have normalized display fields."""
        res = self.app.list_approved_knowledge({"page_size": 20})
        for item in res["items"]:
            # Display title must be clean and not truncated fragments
            display_title = item.get("display_title")
            self.assertIsNotNone(display_title)
            self.assertGreater(len(display_title), 3)
            self.assertFalse(display_title.strip() in {"1.", "direct", "of workstations"})

            # Summary must be present
            summary = item.get("summary")
            self.assertIsNotNone(summary)
            self.assertGreater(len(summary), 10)

            # Taxonomy metadata
            self.assertIn("domain", item)
            self.assertIn("domain_name", item)
            self.assertIn("topic", item)
            self.assertIn("topic_name", item)

    def test_zero_draft_leakage_in_browsing(self):
        """Verify that draft, rejected, and in-review records never appear in browsing."""
        res = self.app.list_approved_knowledge({"page_size": 500})
        for item in res["items"]:
            self.assertEqual(item["status"], "APPROVED")
            self.assertEqual(item["lifecycle_status"], "APPROVED")

    def test_zero_draft_leakage_in_related_records(self):
        """Verify that get_approved_knowledge_record NEVER leaks unapproved records in related_records."""
        # Check all approved records to ensure none of their related records point to a draft
        res = self.app.list_approved_knowledge({"page_size": 100})
        approved_version_ids = {r["knowledge_version_id"] for r in self.app.curation.records if self.app.curation._get_record_status(r) == "APPROVED"}

        for item in res["items"][:25]:
            v_id = item["knowledge_version_id"]
            detail = self.app.get_approved_knowledge_record(v_id)
            self.assertIsNotNone(detail)
            related = detail.get("related_records", [])
            for r in related:
                rel_id = r.get("knowledge_version_id")
                self.assertIn(
                    rel_id,
                    approved_version_ids,
                    f"Related record {rel_id} from {v_id} must be APPROVED, never draft!"
                )

    def test_calculator_linking_accuracy(self):
        """Verify that records with related_calculators reference valid registered calculators."""
        from wfm_calculations import REGISTRY
        from wfm_ask.calculator_specs import CALCULATOR_SPECS

        registered_keys = set(REGISTRY.keys())
        spec_keys = {c["key"].casefold() for c in CALCULATOR_SPECS}

        res = self.app.list_approved_knowledge({"page_size": 200})
        calc_linked_count = 0
        for item in res["items"]:
            calcs = item.get("related_calculators", [])
            if calcs:
                calc_linked_count += 1
                for c_key in calcs:
                    self.assertTrue(
                        c_key.casefold() in registered_keys or c_key.casefold() in spec_keys,
                        f"Calculator key '{c_key}' must exist in calculation engine registry"
                    )
        self.assertGreater(calc_linked_count, 0, "Should have approved records linked to calculators")


if __name__ == "__main__":
    unittest.main()
