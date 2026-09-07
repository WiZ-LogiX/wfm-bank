from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.test_ask_wfm import _record
from wfm_questions.catalog import KnowledgeSourceCatalog
from wfm_questions.models import COGNITIVE_LEVELS, SCENARIO_TYPES
from wfm_questions.service import QuestionBankService
from wfm_questions.store import QuestionBankStore
from wfm_questions.validation import (
    QuestionDuplicateDetector,
    QuestionQualityValidator,
    jaccard_similarity,
)
from wfm_quiz.service import QuizService
from wfm_quiz.store import QuizStore


class QuestionQualityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        db_path = Path(self.tempdir.name) / "quality_test.sqlite3"
        self.store = QuestionBankStore(db_path)
        self.quiz_store = QuizStore(db_path)

        self.rec1 = _record(
            "kn-v1",
            "CONCEPT",
            "Workload Principle",
            "Workload is the core driver of contact center staffing requirements.",
            topic="workload-and-contact-metrics",
        )
        self.rec2 = _record(
            "kn-v2",
            "CONCEPT",
            "Shrinkage Factor",
            "Shrinkage accounts for paid non-productive time.",
            topic="capacity-planning",
        )
        self.catalog = KnowledgeSourceCatalog([self.rec1, self.rec2])
        self.service = QuestionBankService(self.store, self.catalog)
        self.quiz_service = QuizService(self.quiz_store, self.service)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_validator_detects_short_text_and_missing_sources(self) -> None:
        payload = {
            "question_type": "MULTIPLE_CHOICE",
            "question_text": "Short?",
            "correct_answer": "Yes",
            "distractors": ["No"],
            "explanation": "Short",
            "source_references": [],
        }
        errors = QuestionQualityValidator.validate_quality(payload)
        self.assertTrue(any("at least 15 characters" in e for e in errors))
        self.assertTrue(any("at least 2 distractors" in e for e in errors))
        self.assertTrue(any("at least 20 characters" in e for e in errors))
        self.assertTrue(any("at least one source reference" in e for e in errors))

    def test_validator_passes_high_fidelity_scenario(self) -> None:
        payload = {
            "question_text": "Operational Scenario: An enterprise inbound queue has 100 calls offered per hour with an AHT of 180 seconds. What is the workload in Erlangs?",
            "question_type": "SCENARIO",
            "topic": "workload-and-contact-metrics",
            "cognitive_level": "APPLY",
            "scenario_type": "WORKLOAD_CAPACITY_MISMATCH",
            "difficulty": "INTERMEDIATE",
            "correct_answer": "5.0 Erlangs",
            "distractors": ["3.0 Erlangs", "18.0 Erlangs"],
            "explanation": "Calculation: 100 * 180 / 3600 = 5.0 Erlangs. Workload requires 5 server hours of work.",
            "distractor_explanations": {
                "3.0 Erlangs": "Underestimates duration.",
                "18.0 Erlangs": "Fails to divide by 3600.",
            },
            "source_references": [{"knowledge_version_id": "kn-v1", "source_location_id": self.rec1["source_references"][0]["source_location_id"]}],
            "skills_tested": ["erlang_math"],
        }
        errors = QuestionQualityValidator.validate_quality(payload)
        self.assertEqual(len(errors), 0)

    def test_duplicate_detector_flags_identical_questions(self) -> None:
        q1 = {
            "question_id": "q1",
            "question_text": "What is the definition of workforce management shrinkage?",
            "correct_answer": "The percentage of paid time agents are not available.",
            "distractors": ["The rate of queue abandonment.", "The average handle time."],
        }
        detector = QuestionDuplicateDetector([q1])

        self.assertTrue(detector.is_exact_duplicate("What is the definition of workforce management shrinkage?"))
        self.assertTrue(detector.is_normalized_duplicate("what is the definition of workforce management shrinkage?"))
        dups = detector.find_duplicates("What is the definition of workforce management shrinkage?")
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]["match_type"], "EXACT")
        self.assertEqual(dups[0]["question"]["question_id"], "q1")

        similar = detector.find_duplicates("Can you tell me the definition of workforce management shrinkage?", threshold=0.60)
        self.assertEqual(len(similar), 1)
        self.assertEqual(similar[0]["match_type"], "SIMILAR")

    def test_coverage_analytics_calculates_correct_distribution(self) -> None:
        loc_id = self.rec2["source_references"][0]["source_location_id"]
        created = self.service.create({
            "question_text": "What does Erlang C model assume regarding caller abandonment?",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "capacity-planning",
            "subtopic": "Queuing Theory",
            "difficulty": "BEGINNER",
            "cognitive_level": "RECALL",
            "correct_answer": "Infinite caller patience",
            "distractors": ["Deterministic arrivals", "Fixed service times"],
            "explanation": "Erlang C assumes infinite patience.",
            "source_references": [{"knowledge_version_id": "kn-v2", "source_location_id": loc_id}],
            "created_by": "tester",
        })
        vid = created["question_version_id"]
        self.service.submit_for_review(vid, actor="tester")
        self.service.review(vid, action="APPROVE", actor="reviewer", reason="Verified.")

        coverage = self.service.get_coverage_analytics()
        self.assertEqual(coverage["total_approved"], 1)
        self.assertEqual(coverage["cognitive_distribution"]["RECALL"], 1)
        self.assertIn("capacity-planning", [t["topic"] for t in coverage["topics"] if t["approved_questions"] > 0])

    def test_quiz_anti_repetition_and_cognitive_filter(self) -> None:
        loc_id = self.rec2["source_references"][0]["source_location_id"]
        q1 = self.service.create({
            "question_text": "First approved question for capacity planning topic testing.",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "capacity-planning",
            "subtopic": "General",
            "difficulty": "BEGINNER",
            "cognitive_level": "RECALL",
            "correct_answer": "Answer A",
            "distractors": ["Answer B", "Answer C"],
            "explanation": "Exp 1 detailed explanation of question content.",
            "source_references": [{"knowledge_version_id": "kn-v2", "source_location_id": loc_id}],
            "created_by": "tester",
        })
        self.service.submit_for_review(q1["question_version_id"], actor="tester")
        self.service.review(q1["question_version_id"], action="APPROVE", actor="reviewer", reason="Approved")

        q2_text = "Second approved scenario question for capacity planning."
        q2 = self.service.create({
            "question_text": q2_text,
            "question_type": "SCENARIO",
            "topic": "capacity-planning",
            "subtopic": "General",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "APPLY",
            "correct_answer": "Answer X",
            "distractors": ["Answer Y", "Answer Z"],
            "explanation": "Exp 2 detailed explanation of scenario content.",
            "source_references": [{"knowledge_version_id": "kn-v2", "source_location_id": loc_id}],
            "created_by": "tester",
        })
        self.service.submit_for_review(q2["question_version_id"], actor="tester")
        self.service.review(q2["question_version_id"], action="APPROVE", actor="reviewer", reason="Approved")

        quiz = self.quiz_service.start({
            "user_id": "learner-01",
            "topic": "capacity-planning",
            "number": 1,
            "cognitive_level": "APPLY",
        })
        self.assertEqual(len(quiz["questions"]), 1)
        self.assertEqual(quiz["questions"][0]["question_text"], q2_text)

    def test_coverage_analytics_distinguishes_topic_from_cognitive_coverage(self) -> None:
        loc_id = self.rec2["source_references"][0]["source_location_id"]
        # Create an approved question in capacity-planning
        q = self.service.create({
            "question_text": "Approved question testing coverage separation logic.",
            "question_type": "MULTIPLE_CHOICE",
            "topic": "capacity-planning",
            "subtopic": "Coverage",
            "difficulty": "INTERMEDIATE",
            "cognitive_level": "APPLY",
            "correct_answer": "Opt A",
            "distractors": ["Opt B", "Opt C"],
            "explanation": "Exp explanation.",
            "source_references": [{"knowledge_version_id": "kn-v2", "source_location_id": loc_id}],
            "created_by": "tester",
        })
        self.service.submit_for_review(q["question_version_id"], actor="tester")
        self.service.review(q["question_version_id"], action="APPROVE", actor="reviewer", reason="Approved")

        analytics = self.service.get_coverage_analytics()
        self.assertIn("topic_coverage_percentage", analytics)
        self.assertIn("cognitive_matrix_coverage_percentage", analytics)
        self.assertIn("cognitive_cells_filled", analytics)
        self.assertIn("total_cognitive_cells", analytics)
        self.assertEqual(analytics["total_topics_count"], 2)
        # 1 topic covered out of 2 = 50%
        self.assertEqual(analytics["topic_coverage_percentage"], 50.0)
        # 1 cell filled out of 10 cells (2 topics * 5 levels) = 10%
        self.assertEqual(analytics["cognitive_cells_filled"], 1)
        self.assertEqual(analytics["total_cognitive_cells"], 10)
        self.assertEqual(analytics["cognitive_matrix_coverage_percentage"], 10.0)


if __name__ == "__main__":
    unittest.main()
