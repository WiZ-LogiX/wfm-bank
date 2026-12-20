from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.test_ask_wfm import _record
from wfm_questions import KnowledgeSourceCatalog, QuestionBankService, QuestionBankStore
from wfm_quiz import QuizAccessError, QuizService, QuizStore, QuizValidationError
from wfm_quiz.models import CANONICAL_TOPICS, TOPIC_ALIASES


class QuizEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sources = [
            _record("source-1", "DEFINITION", "Shrinkage", "Shrinkage is paid time unavailable for productive workload.", topic="capacity-planning"),
            _record("source-2", "DEFINITION", "Occupancy", "Occupancy is the proportion of time spent handling contacts.", topic="capacity-planning"),
            _record("source-3", "DEFINITION", "Forecasting", "Forecasting estimates future workload and staffing requirements.", topic="forecasting"),
            _record("source-4", "DEFINITION", "Adherence", "Adherence measures whether an employee follows the planned schedule.", topic="intraday-management"),
        ]
        self.tempdir = tempfile.TemporaryDirectory()
        database = Path(self.tempdir.name) / "quiz.sqlite3"
        self.catalog = KnowledgeSourceCatalog(self.sources)
        self.question_store = QuestionBankStore(database)
        self.bank = QuestionBankService(self.question_store, self.catalog)
        self.quiz = QuizService(QuizStore(database), self.bank)
        self.questions: list[dict] = []

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def add_question(self, source_index: int, question_type: str, correct_answer, *, topic: str, text: str, distractors=None) -> dict:
        source = self.sources[source_index]
        source_ref = source["source_references"][0]
        draft = self.bank.create({
            "question_type": question_type,
            "topic": topic,
            "subtopic": "Practice",
            "difficulty": "BEGINNER",
            "question_text": text,
            "correct_answer": correct_answer,
            "distractors": distractors or [],
            "explanation": f"Approved explanation for {text}",
            "created_by": "author",
            "source_references": [{"knowledge_version_id": source["knowledge_version_id"], "source_location_id": source_ref["source_location_id"]}],
        })
        self.bank.submit_for_review(draft["question_version_id"], "author")
        approved = self.bank.review(draft["question_version_id"], "APPROVE", "reviewer")
        self.questions.append(approved)
        return approved

    def add_standard_questions(self) -> None:
        self.add_question(0, "SHORT_ANSWER", "Shrinkage is paid time unavailable for productive workload.", topic="capacity-planning", text="Define shrinkage.")
        self.add_question(1, "MULTIPLE_CHOICE", "Occupancy is the proportion of time spent handling contacts.", topic="capacity-planning", text="What is occupancy?", distractors=["Occupancy is forecast workload.", "Occupancy is planned schedule adherence."])
        self.add_question(2, "TRUE_FALSE", True, topic="forecasting", text="Forecasting estimates future workload and staffing requirements.")
        self.add_question(3, "SHORT_ANSWER", "Adherence measures whether an employee follows the planned schedule.", topic="intraday-management", text="What does adherence measure?")

    def test_start_returns_randomized_approved_questions_without_answer_keys(self) -> None:
        self.add_standard_questions()
        attempt = self.quiz.start({"user_id": "employee-1", "topic": "capacity-planning", "difficulty": "BEGINNER", "number": 2})
        self.assertEqual(attempt["status"], "IN_PROGRESS")
        self.assertEqual(len(attempt["questions"]), 2)
        self.assertTrue(attempt["access_token"])
        encoded = json.dumps(attempt)
        self.assertNotIn("correct_answer", encoded)
        self.assertNotIn("explanation", encoded)
        self.assertNotIn("question_version_id", encoded)
        self.assertEqual({question["topic"] for question in attempt["questions"]}, {"capacity-planning"})

    def test_draft_questions_are_not_selected(self) -> None:
        self.add_standard_questions()
        source = self.sources[0]
        draft = self.bank.create({
            "question_type": "SHORT_ANSWER", "topic": "capacity-planning", "subtopic": "Practice",
            "difficulty": "BEGINNER", "question_text": "Draft question", "correct_answer": "Draft",
            "explanation": "Draft explanation", "created_by": "author",
            "source_references": [{"knowledge_version_id": source["knowledge_version_id"], "source_location_id": source["source_references"][0]["source_location_id"]}],
        })
        attempt = self.quiz.start({"user_id": "employee-1", "topic": "capacity-planning", "number": 2})
        self.assertNotIn("Draft question", json.dumps(attempt))
        self.assertEqual(len(attempt["questions"]), 2)
        self.assertEqual(draft["status"], "DRAFT")

    def test_server_scores_answers_and_returns_incorrect_review(self) -> None:
        self.add_standard_questions()
        attempt = self.quiz.start({"user_id": "employee-1", "number": 4})
        answers = []
        expected_by_text = {question["question_text"]: question["correct_answer"] for question in self.questions}
        for question in attempt["questions"]:
            answer = expected_by_text[question["question_text"]]
            if question["question_text"] == "What is occupancy?":
                answer = "Occupancy is forecast workload."
            answers.append({"position": question["position"], "answer": answer, "is_correct": True})
        result = self.quiz.submit(attempt["attempt_id"], {"user_id": "employee-1", "access_token": attempt["access_token"], "answers": answers})
        self.assertEqual(result["status"], "SUBMITTED")
        self.assertEqual(result["correct_count"], 3)
        self.assertEqual(result["score_percent"], 75.0)
        self.assertEqual(len(result["incorrect_questions"]), 1)
        incorrect = result["incorrect_questions"][0]
        self.assertEqual(incorrect["correct_answer"], expected_by_text["What is occupancy?"])
        self.assertIn("Approved explanation", incorrect["explanation"])
        self.assertTrue(result["topic_performance"])

    def test_duplicate_and_invalid_submissions_are_rejected(self) -> None:
        self.add_standard_questions()
        attempt = self.quiz.start({"user_id": "employee-1", "number": 1})
        question = attempt["questions"][0]
        credentials = {"user_id": "employee-1", "access_token": attempt["access_token"]}
        with self.assertRaises(QuizValidationError):
            self.quiz.submit(attempt["attempt_id"], {**credentials, "answers": [{"position": 999, "answer": "anything"}]})
        with self.assertRaises(QuizValidationError):
            self.quiz.submit(attempt["attempt_id"], {**credentials, "answers": [{"position": question["position"], "answer": "one"}, {"position": question["position"], "answer": "two"}]})
        answer = next(item["correct_answer"] for item in self.questions if item["question_text"] == question["question_text"])
        self.quiz.submit(attempt["attempt_id"], {**credentials, "answers": [{"position": question["position"], "answer": answer}]})
        with self.assertRaises(QuizValidationError):
            self.quiz.submit(attempt["attempt_id"], {**credentials, "answers": [{"position": question["position"], "answer": answer}]})

    def test_attempt_credentials_are_required_and_history_is_tracked(self) -> None:
        self.add_standard_questions()
        attempt = self.quiz.start({"user_id": "employee-2", "topic": "forecasting", "number": 1})
        with self.assertRaises(QuizAccessError):
            self.quiz.get_attempt(attempt["attempt_id"], {"user_id": "employee-2", "access_token": "wrong"})
        with self.assertRaises(QuizAccessError):
            self.quiz.get_attempt(attempt["attempt_id"], {"user_id": "other-user", "access_token": attempt["access_token"]})
        expected = self.questions[2]["correct_answer"]
        result = self.quiz.submit(attempt["attempt_id"], {"user_id": "employee-2", "access_token": attempt["access_token"], "answers": [{"position": 1, "answer": expected}]})
        self.assertEqual(result["score_percent"], 100.0)
        history = self.quiz.history("employee-2")
        self.assertEqual(len(history["attempts"]), 1)
        self.assertEqual(history["attempts"][0]["status"], "SUBMITTED")
        performance = self.quiz.performance("employee-2")
        self.assertEqual(performance["topics"][0]["topic"], "forecasting")
        self.assertEqual(performance["topics"][0]["accuracy_percent"], 100.0)

    def test_option_randomization_preserves_valid_option_set(self) -> None:
        self.add_question(1, "MULTIPLE_CHOICE", "Occupancy is the proportion of time spent handling contacts.", topic="capacity-planning", text="What is occupancy?", distractors=["Occupancy is forecast workload.", "Occupancy is planned schedule adherence."])
        attempt = self.quiz.start({"user_id": "employee-3", "topic": "capacity-planning", "number": 1})
        self.assertEqual(set(attempt["questions"][0]["options"]), {
            "Occupancy is the proportion of time spent handling contacts.",
            "Occupancy is forecast workload.",
            "Occupancy is planned schedule adherence.",
        })

    def test_canonical_topic_reaches_questions_stored_under_a_legacy_topic(self) -> None:
        self.add_standard_questions()
        attempt = self.quiz.start({"user_id": "employee-4", "topic": "real-time-management", "number": 1})
        self.assertEqual(attempt["topic"], "real-time-management")
        self.assertEqual(attempt["questions"][0]["topic"], "intraday-management")


class QuizTopicResolutionTests(unittest.TestCase):
    """Regression coverage for topic picker/alias mismatch (UI offered topics with 0 questions)."""

    def setUp(self) -> None:
        self.sources = [
            _record(
                f"topic-source-{index}",
                "DEFINITION",
                f"Topic source {index}",
                f"Reference content for {topic}.",
                topic=topic,
            )
            for index, topic in enumerate(CANONICAL_TOPICS)
        ]
        self.tempdir = tempfile.TemporaryDirectory()
        database = Path(self.tempdir.name) / "quiz-topics.sqlite3"
        bank = QuestionBankService(QuestionBankStore(database), KnowledgeSourceCatalog(self.sources))
        self.quiz = QuizService(QuizStore(database), bank)
        for index, topic in enumerate(CANONICAL_TOPICS):
            source = self.sources[index]
            source_ref = source["source_references"][0]
            draft = bank.create({
                "question_type": "TRUE_FALSE",
                "topic": topic,
                "subtopic": "Practice",
                "difficulty": "BEGINNER",
                "question_text": f"Is {topic} a WFM topic?",
                "correct_answer": True,
                "explanation": f"Approved explanation for {topic}.",
                "created_by": "author",
                "source_references": [{
                    "knowledge_version_id": source["knowledge_version_id"],
                    "source_location_id": source_ref["source_location_id"],
                }],
            })
            bank.submit_for_review(draft["question_version_id"], "author")
            bank.review(draft["question_version_id"], "APPROVE", "reviewer")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_every_topic_offered_by_the_ui_resolves_to_an_approved_question(self) -> None:
        offered = self.quiz.topics()
        self.assertTrue(offered)
        for topic in offered:
            with self.subTest(topic=topic):
                attempt = self.quiz.start({"user_id": "employee-topics", "topic": topic, "number": 1})
                self.assertEqual(len(attempt["questions"]), 1)

    def test_a_quiz_starts_for_each_canonical_topic(self) -> None:
        for topic in CANONICAL_TOPICS:
            with self.subTest(topic=topic):
                attempt = self.quiz.start({"user_id": "employee-topics", "topic": topic, "number": 1})
                self.assertEqual(attempt["topic"], topic)
                self.assertEqual(len(attempt["questions"]), 1)
                self.assertEqual(attempt["questions"][0]["topic"], topic)

    def test_legacy_topic_aliases_start_quizzes(self) -> None:
        for alias, canonical in TOPIC_ALIASES.items():
            with self.subTest(alias=alias):
                attempt = self.quiz.start({"user_id": "employee-topics", "topic": alias, "number": 1})
                self.assertEqual(attempt["topic"], canonical)
                self.assertEqual(attempt["questions"][0]["topic"], canonical)


if __name__ == "__main__":
    unittest.main()
