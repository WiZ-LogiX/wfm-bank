from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.test_ask_wfm import _record
from wfm_questions import (
    DeterministicGroundedProvider,
    KnowledgeSourceCatalog,
    QuestionBankService,
    QuestionBankStore,
    QuestionGenerationError,
    QuestionGenerationService,
)


class BadProvider:
    name = "bad-test-provider"

    def generate(self, source, request, alternatives):
        payload = dict(DeterministicGroundedProvider().generate(source, request, alternatives))
        payload["correct_answer"] = "An unsupported invented WFM answer"
        return payload


class QuestionGenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.definition_one = _record(
            "definition-one",
            "DEFINITION",
            "Shrinkage",
            "Shrinkage represents the proportion of paid time unavailable for productive workload.",
            topic="capacity-planning",
        )
        self.definition_two = _record(
            "definition-two",
            "DEFINITION",
            "Occupancy",
            "Occupancy measures the proportion of time an agent is handling contacts.",
            topic="capacity-planning",
        )
        self.definition_three = _record(
            "definition-three",
            "DEFINITION",
            "Utilization",
            "Utilization measures the proportion of paid time spent in productive activity.",
            topic="capacity-planning",
        )
        self.formula = _record(
            "formula-one",
            "FORMULA",
            "FTE requirement formula",
            "FTE = workload × AHT / interval / (1 − shrinkage)",
            topic="capacity-planning",
            record_content={
                "calculation_key": "fte_with_shrinkage",
                "required_inputs": ["workload", "aht_minutes", "interval_minutes", "shrinkage_rate"],
                "formula_expression": "FTE = workload × AHT / interval / (1 − shrinkage)",
            },
        )
        self.draft = _record(
            "draft-definition",
            "DEFINITION",
            "Draft only concept",
            "This draft content must never be used for generation.",
            topic="capacity-planning",
            lifecycle="DRAFT",
            approval="NOT_STARTED",
        )
        self.formula_with_related_calcs = _record(
            "formula-related",
            "FORMULA",
            "Raw Fragment Title",
            "Net FTE is adjusted by 1 minus shrinkage to get gross scheduled FTE.",
            topic="capacity-planning",
        )
        self.formula_with_related_calcs["related_calculators"] = ["apply_shrinkage"]
        self.formula_with_related_calcs["domain"] = "DOM_CAPACITY"
        self.formula_with_related_calcs["domain_name"] = "Capacity Planning & Resource Supply"
        self.formula_with_related_calcs["topic_name"] = "Requirement Waterfall"
        self.formula_with_related_calcs["subtopic"] = "gross-fte-inflation"
        self.formula_with_related_calcs["display_title"] = "Gross FTE Inflation Operational Standard"

        self.tempdir = tempfile.TemporaryDirectory()
        self.store = QuestionBankStore(Path(self.tempdir.name) / "questions.sqlite3")
        self.catalog = KnowledgeSourceCatalog([
            self.definition_one,
            self.definition_two,
            self.definition_three,
            self.formula,
            self.formula_with_related_calcs,
            self.draft,
        ])
        self.bank = QuestionBankService(self.store, self.catalog)
        self.generator = QuestionGenerationService(self.bank, self.catalog)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generates_short_answer_as_draft_from_approved_source(self) -> None:
        response = self.generator.generate({
            "topic": "capacity-planning",
            "difficulty": "BEGINNER",
            "question_type": "SHORT_ANSWER",
            "number": 1,
            "created_by": "generator@example.test",
        })
        self.assertEqual(response["status"], "GENERATED_DRAFTS")
        self.assertEqual(response["generated"], 1)
        question = response["questions"][0]
        self.assertEqual(question["status"], "DRAFT")
        self.assertTrue(question["generation_metadata"]["generated"])
        self.assertEqual(question["generation_metadata"]["provider"], "deterministic-grounded-v1")
        self.assertIn(question["source_references"][0]["knowledge_version_id"], {
            "definition-one", "definition-two", "definition-three", "formula-one"
        })
        self.assertEqual(self.bank.list_questions()["total"], 0)
        management = self.bank.list_questions({}, management=True)
        self.assertEqual(management["total"], 1)

    def test_multiple_choice_uses_only_source_backed_options(self) -> None:
        response = self.generator.generate({
            "topic": "capacity-planning",
            "difficulty": "INTERMEDIATE",
            "question_type": "MULTIPLE_CHOICE",
            "number": 1,
            "created_by": "generator@example.test",
        })
        question = response["questions"][0]
        self.assertEqual(len(question["distractors"]), 2)
        self.assertEqual(len(question["source_references"]), 3)
        self.assertNotIn(question["correct_answer"], question["distractors"])

    def test_calculation_is_programmatically_verified_and_stored(self) -> None:
        response = self.generator.generate({
            "topic": "capacity-planning",
            "difficulty": "ADVANCED",
            "question_type": "CALCULATION",
            "number": 1,
            "created_by": "generator@example.test",
        })
        question = response["questions"][0]
        self.assertEqual(question["status"], "DRAFT")
        calculation = question["generation_metadata"]["calculation"]
        self.assertEqual(calculation["verification_status"], "VERIFIED")
        self.assertEqual(calculation["expected_result"], "119.0476")
        self.assertIn("119.0476 FTE", question["correct_answer"])

    def test_unapproved_sources_are_not_eligible(self) -> None:
        draft_only_catalog = KnowledgeSourceCatalog([self.draft])
        draft_only_bank = QuestionBankService(self.store, draft_only_catalog)
        draft_only_generator = QuestionGenerationService(draft_only_bank, draft_only_catalog)
        with self.assertRaises(QuestionGenerationError) as failure:
            draft_only_generator.generate({"difficulty": "BEGINNER", "question_type": "SHORT_ANSWER", "number": 1, "created_by": "tester"})
        self.assertIn("no approved knowledge", str(failure.exception))

    def test_unsupported_calculation_is_rejected(self) -> None:
        unsupported = _record(
            "unsupported-formula",
            "FORMULA",
            "Unsupported formula",
            "A proprietary formula with no deterministic calculator.",
            topic="capacity-planning",
            record_content={"calculation_key": "unknown_formula"},
        )
        catalog = KnowledgeSourceCatalog([unsupported])
        generator = QuestionGenerationService(QuestionBankService(self.store, catalog), catalog)
        with self.assertRaises(QuestionGenerationError) as failure:
            generator.generate({"topic": "capacity-planning", "difficulty": "ADVANCED", "question_type": "CALCULATION", "number": 1, "created_by": "tester"})
        self.assertIn("no approved knowledge", str(failure.exception))

    def test_provider_output_cannot_invent_an_answer(self) -> None:
        unsafe = QuestionGenerationService(self.bank, self.catalog, provider=BadProvider())
        with self.assertRaises(QuestionGenerationError) as failure:
            unsafe.generate({"topic": "capacity-planning", "difficulty": "BEGINNER", "question_type": "SHORT_ANSWER", "number": 1, "created_by": "tester"})
        self.assertIn("not supported", str(failure.exception))
        self.assertEqual(self.bank.list_questions({}, management=True)["total"], 0)

    def test_request_validation_supports_count_and_rejects_invalid_values(self) -> None:
        with self.assertRaises(QuestionGenerationError):
            self.generator.generate({"difficulty": "BEGINNER", "question_type": "SHORT_ANSWER", "number": 21, "created_by": "tester"})
        with self.assertRaises(QuestionGenerationError):
            self.generator.generate({"difficulty": "BEGINNER", "question_type": "SHORT_ANSWER", "number": 1, "created_by": ""})
        response = self.generator.generate({"topic": "capacity-planning", "difficulty": "BEGINNER", "question_type": "TRUE_FALSE", "number": 3, "created_by": "tester"})
        self.assertEqual(response["generated"], 3)

    def test_calculation_via_related_calculators(self) -> None:
        """Verify that records with related_calculators (e.g. apply_shrinkage) generate verified calculations."""
        response = self.generator.generate({
            "domain": "DOM_CAPACITY",
            "difficulty": "INTERMEDIATE",
            "question_type": "CALCULATION",
            "number": 1,
            "created_by": "tester",
        })
        self.assertEqual(response["generated"], 1)
        question = response["questions"][0]
        self.assertEqual(question["status"], "DRAFT")
        self.assertIn("Gross FTE Inflation Operational Standard", question["question_text"])
        self.assertNotIn("Raw Fragment Title", question["question_text"])
        self.assertEqual(question["subtopic"], "Requirement Waterfall")
        self.assertEqual(question["correct_answer"], "106.6667 FTE")
        calc = question["generation_metadata"]["calculation"]
        self.assertEqual(calc["verification_status"], "VERIFIED")
        self.assertEqual(calc["calculation_key"], "shrinkage_adjustment")

    def test_domain_filtering_positive_and_negative(self) -> None:
        """Verify that domain filtering successfully scopes to domain or raises error on zero matches."""
        # Positive match by domain key
        resp = self.generator.generate({
            "domain": "DOM_CAPACITY",
            "question_type": "CALCULATION",
            "number": 1,
            "created_by": "tester",
        })
        self.assertEqual(resp["generated"], 1)

        # Positive match by domain name substring
        resp2 = self.generator.generate({
            "domain": "Capacity Planning",
            "question_type": "CALCULATION",
            "number": 1,
            "created_by": "tester",
        })
        self.assertEqual(resp2["generated"], 1)

        # Negative match raises QuestionGenerationError
        with self.assertRaises(QuestionGenerationError) as ctx:
            self.generator.generate({
                "domain": "DOM_NONEXISTENT",
                "question_type": "SHORT_ANSWER",
                "number": 1,
                "created_by": "tester",
            })
        self.assertIn("no approved knowledge is available", str(ctx.exception))

    def test_display_title_used_for_all_grounded_types(self) -> None:
        """Verify that display_title is preferred over raw title in generated question text."""
        for q_type in ("SHORT_ANSWER", "TRUE_FALSE", "MULTIPLE_CHOICE"):
            resp = self.generator.generate({
                "domain": "DOM_CAPACITY",
                "question_type": q_type,
                "number": 1,
                "created_by": "tester",
            })
            q = resp["questions"][0]
            self.assertIn("Gross FTE Inflation Operational Standard", q["question_text"])
            self.assertNotIn("Raw Fragment Title", q["question_text"])
            self.assertEqual(q["generation_metadata"]["display_title"], "Gross FTE Inflation Operational Standard")


if __name__ == "__main__":
    unittest.main()
