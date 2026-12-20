from __future__ import annotations

import re
import secrets
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from wfm_ingestion.utils import canonical_text

from wfm_questions.service import QuestionBankService

from .models import QuizAccessError, QuizRequest, QuizValidationError, canonical_topic, topic_equivalents, validate_credentials
from .store import QuizStore, token_hash


_NUMBER_RE = re.compile(r"[-+]?(?:\d[\d,]*)(?:\.\d+)?")
_RANDOM = secrets.SystemRandom()


class QuizService:
    """Server-authoritative quiz selection, scoring, results, and progress."""

    def __init__(self, store: QuizStore, question_bank: QuestionBankService):
        self.store = store
        self.question_bank = question_bank

    def _question_is_learner_eligible(self, question: Mapping[str, Any]) -> bool:
        if str(question.get("status", "")).upper() != "APPROVED" or not question.get("source_references"):
            return False
        catalog = self.question_bank.source_catalog
        for reference in question.get("source_references", []):
            record = catalog.by_version.get(str(reference.get("knowledge_version_id")))
            if record is None:
                return False
            sensitivity = str(record.get("sensitivity", "NORMAL_USER")).upper()
            if sensitivity in {"DATA_PRIVILEGED", "WFM_ADMIN", "ADMIN_ONLY"}:
                return False
            if not catalog._approved(record):  # The same two-sided approval gate used by source linking.
                return False
        return True

    def _eligible_approved_questions(self, filters: Mapping[str, Any]):
        """Page through approved questions, yielding learner-eligible ones exactly once."""
        page = 1
        seen_question_ids: set[str] = set()
        while True:
            result = self.question_bank.list_questions(
                {**filters, "status": "APPROVED", "page": page, "page_size": 100},
                management=True,
            )
            for question in result["items"]:
                question_id = str(question.get("question_id", ""))
                if question_id and question_id not in seen_question_ids and self._question_is_learner_eligible(question):
                    seen_question_ids.add(question_id)
                    yield question
            if page * result["page_size"] >= result["total"] or not result["items"]:
                break
            page += 1

    def _approved_pool(self, request: QuizRequest) -> list[dict[str, Any]]:
        filters: dict[str, Any] = {"difficulty": request.difficulty}
        if request.cognitive_level:
            filters["cognitive_level"] = request.cognitive_level
        pool: list[dict[str, Any]] = []
        seen_question_ids: set[str] = set()
        # Canonical topics also match questions stored under a legacy alias.
        for topic in topic_equivalents(request.topic) or ("",):
            for question in self._eligible_approved_questions({**filters, "topic": topic}):
                question_id = str(question.get("question_id", ""))
                if question_id not in seen_question_ids:
                    seen_question_ids.add(question_id)
                    pool.append(question)
        return pool

    def topics(self) -> list[str]:
        """Canonical topics that currently have learner-eligible approved questions."""
        topics = {
            canonical_topic(str(question.get("topic", "")))
            for question in self._eligible_approved_questions({})
            if str(question.get("topic", "")).strip()
        }
        return sorted(topic for topic in topics if topic)

    @staticmethod
    def _learner_question(question: Mapping[str, Any], position: int, options: list[str]) -> dict[str, Any]:
        # Deliberately whitelist fields. Correct answer, explanation, and provenance are never
        # part of an in-progress payload.
        return {
            "position": position,
            "question_type": question["question_type"],
            "topic": question["topic"],
            "subtopic": question["subtopic"],
            "difficulty": question["difficulty"],
            "question_text": question["question_text"],
            "options": options,
        }

    @staticmethod
    def _options(question: Mapping[str, Any]) -> list[str]:
        question_type = str(question["question_type"]).upper()
        if question_type in {"MULTIPLE_CHOICE", "SCENARIO"}:
            options = [str(question.get("correct_answer", "")), *[str(value) for value in question.get("distractors", [])]]
        elif question_type == "TRUE_FALSE":
            options = ["True", "False"]
        else:
            options = []
        _RANDOM.shuffle(options)
        return options

    def start(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        request = QuizRequest.from_payload(payload)
        pool = self._approved_pool(request)
        if len(pool) < request.number:
            scope = f" for topic '{request.topic}'" if request.topic else ""
            if request.cognitive_level:
                scope += f" at cognitive level '{request.cognitive_level}'"
            raise QuizValidationError(f"only {len(pool)} approved questions are available{scope}; {request.number} requested")

        # Anti-repetition: prioritize questions not recently answered by this learner
        if request.anti_repetition:
            recently_answered = self.store.get_recently_answered_question_ids(request.user_id)
            unseen = [q for q in pool if q["question_id"] not in recently_answered]
            seen = [q for q in pool if q["question_id"] in recently_answered]
            if len(unseen) >= request.number:
                selected = _RANDOM.sample(unseen, request.number)
            else:
                needed = request.number - len(unseen)
                selected = list(unseen) + _RANDOM.sample(seen, needed)
                _RANDOM.shuffle(selected)
        else:
            selected = _RANDOM.sample(pool, request.number)
        selected_rows = []
        for position, question in enumerate(selected, start=1):
            selected_rows.append({
                "question_id": question["question_id"],
                "question_version_id": question["question_version_id"],
                "question_type": question["question_type"],
                "topic": question["topic"],
                "subtopic": question["subtopic"],
                "difficulty": question["difficulty"],
                "question_text": question["question_text"],
                "options": self._options(question),
            })
        access_token = secrets.token_urlsafe(32)
        attempt_id = self.store.start_attempt(
            user_id=request.user_id,
            access_token_hash=token_hash(access_token),
            topic=request.topic,
            difficulty=request.difficulty,
            questions=selected_rows,
        )
        attempt = self.store.get_attempt(attempt_id, request.user_id, access_token)
        response = self._compose(attempt, submitted=False)
        response["access_token"] = access_token
        return response

    @staticmethod
    def _parse_number(value: Any) -> Decimal | None:
        if isinstance(value, bool) or value is None:
            return None
        match = _NUMBER_RE.search(str(value).replace(",", ""))
        if not match:
            return None
        try:
            return Decimal(match.group(0))
        except InvalidOperation:
            return None

    @staticmethod
    def _answer_text(value: Any) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        if value is None:
            return ""
        if isinstance(value, (dict, list, tuple)):
            raise QuizValidationError("answer must be text, a boolean, or a number")
        text = str(value).strip()
        if len(text) > 10_000:
            raise QuizValidationError("answer is too long")
        return text

    def _score_answer(self, question: Mapping[str, Any], version: Mapping[str, Any], submitted: Any) -> bool:
        answer = self._answer_text(submitted)
        question_type = str(question["question_type"]).upper()
        if question_type in {"MULTIPLE_CHOICE", "TRUE_FALSE"} and answer and not any(
            canonical_text(answer) == canonical_text(option) for option in question.get("options", [])
        ):
            raise QuizValidationError(f"answer is not a valid option for question {question['position']}")
        if not answer:
            return False
        correct = version.get("correct_answer")
        if isinstance(correct, bool):
            return canonical_text(answer) == ("true" if correct else "false")
        if question_type == "CALCULATION":
            submitted_number = self._parse_number(answer)
            correct_number = self._parse_number(correct)
            return submitted_number is not None and correct_number is not None and abs(submitted_number - correct_number) <= Decimal("0.0001")
        return canonical_text(answer) == canonical_text(correct)

    def submit(self, attempt_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        user_id, access_token = validate_credentials(payload)
        attempt = self.store.get_attempt(attempt_id, user_id, access_token)
        if attempt["status"] != "IN_PROGRESS":
            raise QuizValidationError("quiz attempt has already been submitted")
        raw_answers = payload.get("answers")
        if not isinstance(raw_answers, list):
            raise QuizValidationError("answers must be an array")
        by_position = {int(question["position"]): question for question in attempt["questions"]}
        if len(raw_answers) != len(by_position):
            raise QuizValidationError("submission must contain exactly one answer for every quiz question")
        scored: list[dict[str, Any]] = []
        for raw in raw_answers:
            if not isinstance(raw, Mapping):
                raise QuizValidationError("each answer must be an object")
            try:
                position = int(raw.get("position"))
            except (TypeError, ValueError) as exc:
                raise QuizValidationError("each answer requires a numeric position") from exc
            if position not in by_position:
                raise QuizValidationError(f"invalid quiz question position: {position}")
            if any(int(item["position"]) == position for item in scored):
                raise QuizValidationError(f"duplicate answer for quiz question position: {position}")
            question = by_position[position]
            version = self.question_bank.get_version(question["question_version_id"], management=True)
            if version is None:
                raise QuizValidationError("a quiz question version is no longer available")
            submitted = raw.get("answer")
            is_correct = self._score_answer(question, version, submitted)
            scored.append({"position": position, "submitted_answer": submitted, "is_correct": is_correct})
        correct_count = sum(1 for answer in scored if answer["is_correct"])
        total = len(by_position)
        score_percent = round(correct_count * 100.0 / total, 2) if total else 0.0
        self.store.finalize_attempt(attempt_id, user_id, access_token, scored, correct_count, score_percent)
        completed = self.store.get_attempt(attempt_id, user_id, access_token)
        return self._compose(completed, submitted=True)

    def get_attempt(self, attempt_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        user_id, access_token = validate_credentials(payload)
        attempt = self.store.get_attempt(attempt_id, user_id, access_token)
        return self._compose(attempt, submitted=attempt["status"] == "SUBMITTED")

    def history(self, user_id: str, limit: int = 50) -> dict[str, Any]:
        user_id = str(user_id).strip()
        if not user_id:
            raise QuizValidationError("user_id is required")
        return {"user_id": user_id, "attempts": self.store.history(user_id, limit)}

    def performance(self, user_id: str) -> dict[str, Any]:
        user_id = str(user_id).strip()
        if not user_id:
            raise QuizValidationError("user_id is required")
        return self.store.performance(user_id)

    def _compose(self, attempt: Mapping[str, Any], *, submitted: bool) -> dict[str, Any]:
        response: dict[str, Any] = {
            "attempt_id": attempt["attempt_id"],
            "status": attempt["status"],
            "topic": attempt["topic"],
            "difficulty": attempt["difficulty"],
            "total_questions": attempt["total_questions"],
            "started_at": attempt["started_at"],
            "submitted_at": attempt["submitted_at"],
        }
        if not submitted:
            response["questions"] = [
                self._learner_question(question, question["position"], question["options"])
                for question in attempt["questions"]
            ]
            return response
        topic_totals: dict[str, dict[str, int]] = {}
        results: list[dict[str, Any]] = []
        for question in attempt["questions"]:
            version = self.question_bank.get_version(question["question_version_id"], management=True)
            if version is None:
                raise QuizValidationError("a submitted question version is no longer available")
            topic = str(question["topic"])
            topic_totals.setdefault(topic, {"correct": 0, "total": 0})
            topic_totals[topic]["total"] += 1
            if question["is_correct"]:
                topic_totals[topic]["correct"] += 1
            results.append({
                "position": question["position"],
                "question_type": question["question_type"],
                "topic": question["topic"],
                "subtopic": question["subtopic"],
                "question_text": question["question_text"],
                "options": question["options"],
                "submitted_answer": question["submitted_answer"],
                "is_correct": question["is_correct"],
                "correct_answer": version["correct_answer"],
                "explanation": version["explanation"],
                "source_references": version.get("source_references", []),
            })
        topic_performance = [
            {
                "topic": topic,
                "correct": values["correct"],
                "total": values["total"],
                "score_percent": round(values["correct"] * 100.0 / values["total"], 2) if values["total"] else 0.0,
            }
            for topic, values in sorted(topic_totals.items())
        ]
        response.update({
            "score_percent": attempt["score_percent"],
            "correct_count": attempt["correct_count"],
            "questions": results,
            "incorrect_questions": [result for result in results if not result["is_correct"]],
            "topic_performance": topic_performance,
        })
        return response
