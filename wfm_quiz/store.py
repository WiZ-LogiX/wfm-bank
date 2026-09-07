from __future__ import annotations

import hashlib
import hmac
import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from .models import QuizAccessError, QuizValidationError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class QuizStore:
    """SQLite persistence for protected quiz attempts and aggregate learner progress."""

    def __init__(self, path: str | Path = "ask_wfm.sqlite3"):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS quiz_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    access_token_hash TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    requested_count INTEGER NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('IN_PROGRESS', 'SUBMITTED', 'ABANDONED')),
                    started_at TEXT NOT NULL,
                    submitted_at TEXT,
                    score_percent REAL,
                    correct_count INTEGER,
                    total_questions INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_quiz_attempts_user
                    ON quiz_attempts(user_id, started_at DESC);
                CREATE TABLE IF NOT EXISTS quiz_attempt_questions (
                    attempt_id TEXT NOT NULL REFERENCES quiz_attempts(attempt_id),
                    position INTEGER NOT NULL,
                    question_id TEXT NOT NULL,
                    question_version_id TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    subtopic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question_text TEXT NOT NULL,
                    options_json TEXT NOT NULL,
                    submitted_answer_json TEXT,
                    is_correct INTEGER,
                    answered_at TEXT,
                    PRIMARY KEY(attempt_id, position),
                    UNIQUE(attempt_id, question_version_id)
                );
                CREATE INDEX IF NOT EXISTS idx_quiz_attempt_questions_version
                    ON quiz_attempt_questions(question_version_id);
                CREATE TABLE IF NOT EXISTS quiz_progress (
                    user_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    questions_answered INTEGER NOT NULL DEFAULT 0,
                    correct_answers INTEGER NOT NULL DEFAULT 0,
                    score_percent_sum REAL NOT NULL DEFAULT 0,
                    last_score_percent REAL,
                    last_attempt_at TEXT,
                    PRIMARY KEY(user_id, topic)
                );
                """
            )
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(quiz_attempt_questions)").fetchall()}
            if "difficulty" not in columns:
                connection.execute("ALTER TABLE quiz_attempt_questions ADD COLUMN difficulty TEXT NOT NULL DEFAULT ''")

    @staticmethod
    def _attempt_id() -> str:
        return f"quiz_{uuid.uuid4().hex}"

    def start_attempt(
        self,
        *,
        user_id: str,
        access_token_hash: str,
        topic: str,
        difficulty: str,
        questions: Iterable[Mapping[str, Any]],
    ) -> str:
        selected = list(questions)
        if not selected:
            raise QuizValidationError("at least one approved question is required")
        attempt_id = self._attempt_id()
        started_at = _now()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO quiz_attempts(
                    attempt_id, user_id, access_token_hash, topic, difficulty,
                    requested_count, status, started_at, total_questions
                ) VALUES (?, ?, ?, ?, ?, ?, 'IN_PROGRESS', ?, ?)
                """,
                (attempt_id, user_id, access_token_hash, topic, difficulty, len(selected), started_at, len(selected)),
            )
            for position, question in enumerate(selected, start=1):
                connection.execute(
                    """
                    INSERT INTO quiz_attempt_questions(
                        attempt_id, position, question_id, question_version_id, question_type,
                        topic, subtopic, difficulty, question_text, options_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        attempt_id,
                        position,
                        question["question_id"],
                        question["question_version_id"],
                        question["question_type"],
                        question["topic"],
                        question["subtopic"],
                        question["difficulty"],
                        question["question_text"],
                        _json(question.get("options", [])),
                    ),
                )
        return attempt_id

    def _authorized_row(self, connection: sqlite3.Connection, attempt_id: str, user_id: str, access_token: str) -> sqlite3.Row:
        row = connection.execute("SELECT * FROM quiz_attempts WHERE attempt_id = ?", (attempt_id,)).fetchone()
        if row is None or row["user_id"] != user_id or not hmac.compare_digest(row["access_token_hash"], token_hash(access_token)):
            raise QuizAccessError("quiz attempt access denied")
        return row

    @staticmethod
    def _decode_attempt(row: sqlite3.Row, questions: list[sqlite3.Row]) -> dict[str, Any]:
        return {
            "attempt_id": row["attempt_id"],
            "user_id": row["user_id"],
            "access_token_hash": row["access_token_hash"],
            "topic": row["topic"],
            "difficulty": row["difficulty"],
            "requested_count": row["requested_count"],
            "status": row["status"],
            "started_at": row["started_at"],
            "submitted_at": row["submitted_at"],
            "score_percent": row["score_percent"],
            "correct_count": row["correct_count"],
            "total_questions": row["total_questions"],
            "questions": [
                {
                    "attempt_id": question["attempt_id"],
                    "position": question["position"],
                    "question_id": question["question_id"],
                    "question_version_id": question["question_version_id"],
                    "question_type": question["question_type"],
                    "topic": question["topic"],
                    "subtopic": question["subtopic"],
                    "difficulty": question["difficulty"],
                    "question_text": question["question_text"],
                    "options": json.loads(question["options_json"]),
                    "submitted_answer": json.loads(question["submitted_answer_json"]) if question["submitted_answer_json"] is not None else None,
                    "is_correct": bool(question["is_correct"]) if question["is_correct"] is not None else None,
                    "answered_at": question["answered_at"],
                }
                for question in questions
            ],
        }

    def get_attempt(self, attempt_id: str, user_id: str, access_token: str) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            row = self._authorized_row(connection, attempt_id, user_id, access_token)
            questions = connection.execute(
                "SELECT * FROM quiz_attempt_questions WHERE attempt_id = ? ORDER BY position ASC", (attempt_id,)
            ).fetchall()
            return self._decode_attempt(row, questions)

    def finalize_attempt(
        self,
        attempt_id: str,
        user_id: str,
        access_token: str,
        scored_answers: Iterable[Mapping[str, Any]],
        correct_count: int,
        score_percent: float,
    ) -> None:
        scored = list(scored_answers)
        submitted_at = _now()
        with self._lock, self._connect() as connection:
            row = self._authorized_row(connection, attempt_id, user_id, access_token)
            if row["status"] != "IN_PROGRESS":
                raise QuizValidationError("quiz attempt has already been submitted")
            expected = {int(question["position"]) for question in connection.execute(
                "SELECT position FROM quiz_attempt_questions WHERE attempt_id = ?", (attempt_id,)
            ).fetchall()}
            received = {int(answer["position"]) for answer in scored}
            if received != expected or len(received) != len(scored):
                raise QuizValidationError("submission must contain exactly one answer for every quiz question")
            for answer in scored:
                connection.execute(
                    """
                    UPDATE quiz_attempt_questions
                    SET submitted_answer_json = ?, is_correct = ?, answered_at = ?
                    WHERE attempt_id = ? AND position = ?
                    """,
                    (_json(answer.get("submitted_answer")), 1 if answer.get("is_correct") else 0, submitted_at, attempt_id, answer["position"]),
                )
            updated = connection.execute(
                """
                UPDATE quiz_attempts
                SET status = 'SUBMITTED', submitted_at = ?, score_percent = ?, correct_count = ?
                WHERE attempt_id = ? AND status = 'IN_PROGRESS'
                """,
                (submitted_at, score_percent, correct_count, attempt_id),
            )
            if updated.rowcount != 1:
                raise QuizValidationError("quiz attempt has already been submitted")
            topic_rows = connection.execute(
                "SELECT topic, COUNT(*) AS total, SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct FROM quiz_attempt_questions WHERE attempt_id = ? GROUP BY topic",
                (attempt_id,),
            ).fetchall()
            for topic_row in topic_rows:
                topic = topic_row["topic"]
                total = int(topic_row["total"])
                correct = int(topic_row["correct"] or 0)
                topic_score = round(correct * 100.0 / total, 2) if total else 0.0
                connection.execute(
                    """
                    INSERT INTO quiz_progress(user_id, topic, attempts, questions_answered, correct_answers, score_percent_sum, last_score_percent, last_attempt_at)
                    VALUES (?, ?, 1, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id, topic) DO UPDATE SET
                        attempts = attempts + 1,
                        questions_answered = questions_answered + excluded.questions_answered,
                        correct_answers = correct_answers + excluded.correct_answers,
                        score_percent_sum = score_percent_sum + excluded.score_percent_sum,
                        last_score_percent = excluded.last_score_percent,
                        last_attempt_at = excluded.last_attempt_at
                    """,
                    (user_id, topic, total, correct, topic_score, topic_score, submitted_at),
                )

    def history(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 100))
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT attempt_id, topic, difficulty, requested_count, status, started_at,
                       submitted_at, score_percent, correct_count, total_questions
                FROM quiz_attempts WHERE user_id = ? ORDER BY started_at DESC LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_recently_answered_question_ids(self, user_id: str, limit: int = 100) -> set[str]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT DISTINCT qaq.question_id
                FROM quiz_attempt_questions qaq
                JOIN quiz_attempts qa ON qaq.attempt_id = qa.attempt_id
                WHERE qa.user_id = ?
                ORDER BY qa.started_at DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return {row["question_id"] for row in rows}

    def cognitive_performance(self, user_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT qaq.question_version_id, qaq.is_correct, qv.generation_metadata_json, qaq.question_type
                FROM quiz_attempt_questions qaq
                JOIN quiz_attempts qa ON qaq.attempt_id = qa.attempt_id
                LEFT JOIN question_versions qv ON qaq.question_version_id = qv.question_version_id
                WHERE qa.user_id = ? AND qa.status = 'SUBMITTED'
                """,
                (user_id,),
            ).fetchall()

        levels = {
            "RECALL": {"total": 0, "correct": 0},
            "UNDERSTAND": {"total": 0, "correct": 0},
            "APPLY": {"total": 0, "correct": 0},
            "ANALYZE": {"total": 0, "correct": 0},
            "DECIDE": {"total": 0, "correct": 0},
        }

        for row in rows:
            meta = {}
            if row["generation_metadata_json"]:
                try:
                    meta = json.loads(row["generation_metadata_json"])
                except Exception:
                    meta = {}
            level = str(meta.get("cognitive_level") or "RECALL").upper()
            if level not in levels:
                level = "RECALL"
            levels[level]["total"] += 1
            if row["is_correct"]:
                levels[level]["correct"] += 1

        proficiency = {}
        for lvl, data in levels.items():
            tot = data["total"]
            cor = data["correct"]
            proficiency[lvl] = {
                "questions_answered": tot,
                "correct_answers": cor,
                "accuracy_percent": round(cor * 100.0 / tot, 1) if tot > 0 else 0.0,
            }

        knowledge_tot = proficiency["RECALL"]["questions_answered"] + proficiency["UNDERSTAND"]["questions_answered"]
        knowledge_cor = proficiency["RECALL"]["correct_answers"] + proficiency["UNDERSTAND"]["correct_answers"]

        calc_tot = proficiency["APPLY"]["questions_answered"]
        calc_cor = proficiency["APPLY"]["correct_answers"]

        scenario_tot = proficiency["ANALYZE"]["questions_answered"] + proficiency["DECIDE"]["questions_answered"]
        scenario_cor = proficiency["ANALYZE"]["correct_answers"] + proficiency["DECIDE"]["correct_answers"]

        return {
            "by_level": proficiency,
            "domains": {
                "knowledge_and_concepts": {
                    "questions_answered": knowledge_tot,
                    "correct_answers": knowledge_cor,
                    "accuracy_percent": round(knowledge_cor * 100.0 / knowledge_tot, 1) if knowledge_tot > 0 else 0.0,
                },
                "calculations_and_formulas": {
                    "questions_answered": calc_tot,
                    "correct_answers": calc_cor,
                    "accuracy_percent": round(calc_cor * 100.0 / calc_tot, 1) if calc_tot > 0 else 0.0,
                },
                "scenarios_and_decisions": {
                    "questions_answered": scenario_tot,
                    "correct_answers": scenario_cor,
                    "accuracy_percent": round(scenario_cor * 100.0 / scenario_tot, 1) if scenario_tot > 0 else 0.0,
                },
            },
        }

    def performance(self, user_id: str) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT topic, attempts, questions_answered, correct_answers,
                       score_percent_sum, last_score_percent, last_attempt_at
                FROM quiz_progress WHERE user_id = ? ORDER BY topic ASC
                """,
                (user_id,),
            ).fetchall()
        topics = []
        for row in rows:
            attempts = int(row["attempts"])
            answered = int(row["questions_answered"])
            correct = int(row["correct_answers"])
            topics.append({
                "topic": row["topic"],
                "attempts": attempts,
                "questions_answered": answered,
                "correct_answers": correct,
                "accuracy_percent": round(correct * 100.0 / answered, 2) if answered else 0.0,
                "average_score_percent": round(float(row["score_percent_sum"]) / attempts, 2) if attempts else 0.0,
                "last_score_percent": row["last_score_percent"],
                "last_attempt_at": row["last_attempt_at"],
            })
        return {
            "user_id": user_id,
            "topics": topics,
            "cognitive_proficiency": self.cognitive_performance(user_id),
        }
