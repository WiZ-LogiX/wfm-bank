from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.test_ask_wfm import _record
from wfm_questions import KnowledgeSourceCatalog, QuestionBankService, QuestionBankStore, QuestionValidationError


def _question(source_record: dict | None = None, **overrides: object) -> dict:
    payload = {
        "question_type": "SHORT_ANSWER",
        "topic": "Capacity Planning",
        "subtopic": "Staffing fundamentals",
        "difficulty": "BEGINNER",
        "question_text": "What does FTE mean?",
        "correct_answer": "Full-time equivalent.",
        "explanation": "The approved source defines the term.",
        "tags": ["fte", "staffing"],
        "created_by": "author@example.test",
        "source_references": [],
    }
    if source_record:
        source = source_record["source_references"][0]
        payload["source_references"] = [{
            "knowledge_version_id": source_record["knowledge_version_id"],
            "source_location_id": source["source_location_id"],
        }]
    payload.update(overrides)
    return payload


class QuestionBankTests(unittest.TestCase):
    def setUp(self) -> None:
        self.record = _record("fte-approved", "DEFINITION", "FTE", "FTE means full-time equivalent.")
        self.draft_record = _record("fte-draft", "DEFINITION", "FTE", "Draft FTE definition.", lifecycle="DRAFT", approval="NOT_STARTED")
        self.tempdir = tempfile.TemporaryDirectory()
        self.store = QuestionBankStore(Path(self.tempdir.name) / "questions.sqlite3")
        self.service = QuestionBankService(self.store, KnowledgeSourceCatalog([self.record, self.draft_record]))

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def _approve(self, version_id: str) -> dict:
        self.service.submit_for_review(version_id, "author@example.test")
        return self.service.review(version_id, "APPROVE", "reviewer@example.test")

    def test_question_lifecycle_and_normal_visibility(self) -> None:
        draft = self.service.create(_question(self.record))
        self.assertEqual(draft["status"], "DRAFT")
        self.assertEqual(self.service.list_questions()["total"], 0)
        approved = self._approve(draft["question_version_id"])
        self.assertEqual(approved["status"], "APPROVED")
        public = self.service.list_questions()
        self.assertEqual(public["visibility"], "APPROVED_ONLY")
        self.assertEqual(public["total"], 1)
        self.assertIsNotNone(self.service.get_question(draft["question_id"]))

    def test_approval_requires_valid_source_reference_and_approved_source(self) -> None:
        no_source = self.service.create(_question())
        self.service.submit_for_review(no_source["question_version_id"], "author@example.test")
        with self.assertRaises(QuestionValidationError) as missing:
            self.service.review(no_source["question_version_id"], "APPROVE", "reviewer@example.test")
        self.assertIn("source reference", str(missing.exception))

        draft_source = self.service.create(_question(self.draft_record, question_text="Which FTE definition applies?"))
        self.service.submit_for_review(draft_source["question_version_id"], "author@example.test")
        with self.assertRaises(QuestionValidationError) as unapproved:
            self.service.review(draft_source["question_version_id"], "APPROVE", "reviewer@example.test")
        self.assertIn("not approved", " ".join(unapproved.exception.errors))

    def test_invalid_source_location_is_rejected_before_save(self) -> None:
        with self.assertRaises(QuestionValidationError) as invalid:
            self.service.create(_question(self.record, source_references=[{
                "knowledge_version_id": self.record["knowledge_version_id"],
                "source_location_id": "missing-location",
            }]))
        self.assertIn("does not belong", " ".join(invalid.exception.errors))

    def test_versioning_keeps_approved_version_and_creates_new_draft(self) -> None:
        first = self._approve(self.service.create(_question(self.record))["question_version_id"])
        second = self.service.create_version(first["question_id"], _question(self.record, question_text="How is FTE used?"))
        self.assertEqual(second["version_number"], 2)
        self.assertEqual(second["status"], "DRAFT")
        self.assertEqual(self.service.list_questions()["total"], 1)
        management = self.service.list_questions({}, management=True)
        self.assertEqual(management["total"], 2)
        question = self.service.get_question(first["question_id"], management=True)
        self.assertEqual(len(question["versions"]), 2)

    def test_status_transitions_and_review_audit(self) -> None:
        question = self.service.create(_question(self.record))
        self.service.submit_for_review(question["question_version_id"], "author@example.test")
        with self.assertRaises(QuestionValidationError):
            self.service.review(question["question_version_id"], "REJECT", "reviewer@example.test")
        rejected = self.service.review(question["question_version_id"], "REJECT", "reviewer@example.test", "Needs clearer wording")
        self.assertEqual(rejected["status"], "REJECTED")
        self.assertEqual(len(self.service.audit(question["question_id"])), 2)
        self.service._transition(question["question_version_id"], "DRAFT", "reviewer@example.test", "Returned for edits")
        self.assertEqual(self.service.get_version(question["question_version_id"], management=True)["status"], "DRAFT")

    def test_question_type_validation(self) -> None:
        with self.assertRaises(QuestionValidationError):
            self.service.create(_question(self.record, question_type="MULTIPLE_CHOICE", distractors=["Only one"]))
        true_false = self.service.create(_question(self.record, question_type="TRUE_FALSE", correct_answer=True))
        self.assertEqual(true_false["question_type"], "TRUE_FALSE")
        with self.assertRaises(QuestionValidationError):
            self.service.create(_question(self.record, question_type="TRUE_FALSE", correct_answer="maybe"))

    def test_search_and_filters(self) -> None:
        first = self.service.create(_question(self.record, topic="Capacity Planning", question_text="What does FTE mean?"))
        second = self.service.create(_question(self.record, topic="Forecasting", question_text="What is forecast accuracy?"))
        self._approve(first["question_version_id"])
        self._approve(second["question_version_id"])
        found = self.service.list_questions({"q": "forecast", "topic": "Forecasting"})
        self.assertEqual(found["total"], 1)
        self.assertEqual(found["items"][0]["topic"], "Forecasting")


if __name__ == "__main__":
    unittest.main()
