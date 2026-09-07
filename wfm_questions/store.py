from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


class QuestionBankStore:
    """Durable SQLite store for question versions, source links, and review history."""

    def __init__(self, path: str | Path = "ask_wfm.sqlite3"):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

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
                CREATE TABLE IF NOT EXISTS question_items (
                    question_id TEXT PRIMARY KEY,
                    current_version_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS question_versions (
                    question_version_id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL REFERENCES question_items(question_id),
                    version_number INTEGER NOT NULL,
                    question_type TEXT NOT NULL,
                    question_text TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    subtopic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    correct_answer_json TEXT NOT NULL,
                    distractors_json TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    generation_metadata_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    reviewed_by TEXT,
                    review_timestamp TEXT,
                    review_comment TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(question_id, version_number)
                );
                CREATE INDEX IF NOT EXISTS idx_question_versions_status
                    ON question_versions(status, created_at, question_id);
                CREATE INDEX IF NOT EXISTS idx_question_versions_topic
                    ON question_versions(topic, subtopic);
                CREATE TABLE IF NOT EXISTS question_source_references (
                    question_version_id TEXT NOT NULL REFERENCES question_versions(question_version_id),
                    knowledge_version_id TEXT NOT NULL,
                    source_document_id TEXT NOT NULL,
                    source_revision_id TEXT NOT NULL,
                    source_location_id TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    PRIMARY KEY(question_version_id, source_location_id)
                );
                CREATE INDEX IF NOT EXISTS idx_question_sources_knowledge
                    ON question_source_references(knowledge_version_id, source_location_id);
                CREATE TABLE IF NOT EXISTS question_audit_log (
                    audit_id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    question_version_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT,
                    actor TEXT NOT NULL,
                    reason TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_question_audit_question
                    ON question_audit_log(question_id, created_at);
                """
            )
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(question_versions)").fetchall()}
            if "generation_metadata_json" not in columns:
                connection.execute("ALTER TABLE question_versions ADD COLUMN generation_metadata_json TEXT NOT NULL DEFAULT '{}' ")

    @staticmethod
    def _question_id() -> str:
        return f"question_{uuid.uuid4().hex}"

    @staticmethod
    def _version_id() -> str:
        return f"question_version_{uuid.uuid4().hex}"

    @staticmethod
    def _audit_id() -> str:
        return f"question_audit_{uuid.uuid4().hex}"

    def _insert_version(
        self,
        connection: sqlite3.Connection,
        question_id: str,
        version_number: int,
        data: Mapping[str, Any],
        source_references: Iterable[Mapping[str, Any]],
    ) -> str:
        version_id = self._version_id()
        now = _now()
        connection.execute(
            """
            INSERT INTO question_versions(
                question_version_id, question_id, version_number, question_type, question_text,
                topic, subtopic, difficulty, correct_answer_json, distractors_json, explanation,
                tags_json, generation_metadata_json, status, created_by, reviewed_by, review_timestamp, review_comment, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                version_id,
                question_id,
                version_number,
                data["question_type"],
                data["question_text"],
                data["topic"],
                data["subtopic"],
                data["difficulty"],
                _json(data["correct_answer"]),
                _json(data.get("distractors", [])),
                data["explanation"],
                _json(data.get("tags", [])),
                _json(data.get("generation_metadata", {})),
                data.get("status", "DRAFT"),
                data["created_by"],
                data.get("reviewed_by"),
                data.get("review_timestamp"),
                data.get("review_comment"),
                now,
            ),
        )
        for source in source_references:
            connection.execute(
                """
                INSERT INTO question_source_references(
                    question_version_id, knowledge_version_id, source_document_id,
                    source_revision_id, source_location_id, relationship_type
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    version_id,
                    source["knowledge_version_id"],
                    source["source_document_id"],
                    source["source_revision_id"],
                    source["source_location_id"],
                    source.get("relationship_type", "DIRECT"),
                ),
            )
        return version_id

    def create_question(self, data: Mapping[str, Any], source_references: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        question_id = self._question_id()
        now = _now()
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO question_items(question_id, current_version_id, created_at, updated_at) VALUES (?, NULL, ?, ?)",
                (question_id, now, now),
            )
            version_id = self._insert_version(connection, question_id, 1, data, source_references)
            connection.execute(
                "UPDATE question_items SET current_version_id = ?, updated_at = ? WHERE question_id = ?",
                (version_id, _now(), question_id),
            )
        return self.get_version(version_id)

    def create_version(self, question_id: str, data: Mapping[str, Any], source_references: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            item = connection.execute(
                "SELECT question_id FROM question_items WHERE question_id = ?", (question_id,)
            ).fetchone()
            if item is None:
                raise KeyError(f"question not found: {question_id}")
            latest = connection.execute(
                "SELECT COALESCE(MAX(version_number), 0) AS version_number FROM question_versions WHERE question_id = ?",
                (question_id,),
            ).fetchone()["version_number"]
            version_id = self._insert_version(connection, question_id, int(latest) + 1, data, source_references)
            connection.execute(
                "UPDATE question_items SET current_version_id = ?, updated_at = ? WHERE question_id = ?",
                (version_id, _now(), question_id),
            )
        return self.get_version(version_id)

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        meta = json.loads(row["generation_metadata_json"] or "{}")
        return {
            "question_id": row["question_id"],
            "question_version_id": row["question_version_id"],
            "version": row["version_number"],
            "version_number": row["version_number"],
            "question_type": row["question_type"],
            "question_text": row["question_text"],
            "topic": row["topic"],
            "subtopic": row["subtopic"],
            "difficulty": row["difficulty"],
            "correct_answer": json.loads(row["correct_answer_json"]),
            "distractors": json.loads(row["distractors_json"]),
            "explanation": row["explanation"],
            "tags": json.loads(row["tags_json"]),
            "generation_metadata": meta,
            "cognitive_level": meta.get("cognitive_level", "RECALL"),
            "scenario_type": meta.get("scenario_type"),
            "skills_tested": meta.get("skills_tested", []),
            "calculation_dependencies": meta.get("calculation_dependencies", []),
            "distractor_explanations": meta.get("distractor_explanations", {}),
            "operational_data": meta.get("operational_data", {}),
            "status": row["status"],
            "created_by": row["created_by"],
            "reviewed_by": row["reviewed_by"],
            "review_timestamp": row["review_timestamp"],
            "review_comment": row["review_comment"],
            "created_at": row["created_at"],
        }

    def _attach_sources(self, connection: sqlite3.Connection, question: dict[str, Any]) -> dict[str, Any]:
        rows = connection.execute(
            """
            SELECT knowledge_version_id, source_document_id, source_revision_id,
                   source_location_id, relationship_type
            FROM question_source_references
            WHERE question_version_id = ? ORDER BY source_location_id
            """,
            (question["question_version_id"],),
        ).fetchall()
        question["source_references"] = [dict(row) for row in rows]
        return question

    def get_version(self, question_version_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM question_versions WHERE question_version_id = ?", (question_version_id,)
            ).fetchone()
            return self._attach_sources(connection, self._decode(row)) if row else None

    def get_question(self, question_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            item = connection.execute("SELECT * FROM question_items WHERE question_id = ?", (question_id,)).fetchone()
            if item is None:
                return None
            rows = connection.execute(
                "SELECT * FROM question_versions WHERE question_id = ? ORDER BY version_number DESC", (question_id,)
            ).fetchall()
            versions = [self._attach_sources(connection, self._decode(row)) for row in rows]
            return {
                "question_id": question_id,
                "current_version_id": item["current_version_id"],
                "created_at": item["created_at"],
                "updated_at": item["updated_at"],
                "versions": versions,
            }

    def list_questions(
        self,
        *,
        query: str = "",
        topic: str = "",
        subtopic: str = "",
        difficulty: str = "",
        question_type: str = "",
        cognitive_level: str = "",
        scenario_type: str = "",
        status: str = "",
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        page = max(1, int(page))
        page_size = max(1, min(int(page_size), 100))
        clauses: list[str] = []
        params: list[Any] = []
        if query.strip():
            needle = f"%{query.strip().casefold()}%"
            clauses.append("LOWER(question_text || ' ' || topic || ' ' || subtopic || ' ' || explanation || ' ' || tags_json) LIKE ?")
            params.append(needle)
        for column, value in (("topic", topic), ("subtopic", subtopic), ("difficulty", difficulty), ("question_type", question_type), ("status", status)):
            if str(value).strip():
                clauses.append(f"UPPER({column}) = ?")
                params.append(str(value).strip().upper())
        if cognitive_level.strip():
            clauses.append("UPPER(json_extract(generation_metadata_json, '$.cognitive_level')) = ?")
            params.append(cognitive_level.strip().upper())
        if scenario_type.strip():
            clauses.append("UPPER(json_extract(generation_metadata_json, '$.scenario_type')) = ?")
            params.append(scenario_type.strip().upper())
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock, self._connect() as connection:
            total = connection.execute(f"SELECT COUNT(*) AS count FROM question_versions {where}", params).fetchone()["count"]
            rows = connection.execute(
                f"SELECT * FROM question_versions {where} ORDER BY created_at DESC, version_number DESC LIMIT ? OFFSET ?",
                [*params, page_size, (page - 1) * page_size],
            ).fetchall()
            items = [self._attach_sources(connection, self._decode(row)) for row in rows]
        return {"items": items, "page": page, "page_size": page_size, "total": total}

    def change_status(
        self,
        question_version_id: str,
        to_status: str,
        actor: str,
        reason: str | None = None,
        reviewed_by: str | None = None,
        review_timestamp: str | None = None,
    ) -> dict[str, Any]:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM question_versions WHERE question_version_id = ?", (question_version_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"question version not found: {question_version_id}")
            from_status = row["status"]
            now = _now()
            connection.execute(
                """
                UPDATE question_versions
                SET status = ?, reviewed_by = COALESCE(?, reviewed_by),
                    review_timestamp = COALESCE(?, review_timestamp), review_comment = COALESCE(?, review_comment)
                WHERE question_version_id = ?
                """,
                (to_status, reviewed_by, review_timestamp, reason, question_version_id),
            )
            connection.execute(
                "UPDATE question_items SET updated_at = ? WHERE question_id = ?", (now, row["question_id"])
            )
            connection.execute(
                """
                INSERT INTO question_audit_log(
                    audit_id, question_id, question_version_id, action, from_status,
                    to_status, actor, reason, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (self._audit_id(), row["question_id"], question_version_id, "STATUS_CHANGED", from_status, to_status, actor, reason, now),
            )
            updated = connection.execute(
                "SELECT * FROM question_versions WHERE question_version_id = ?", (question_version_id,)
            ).fetchone()
            return self._attach_sources(connection, self._decode(updated))

    def audit(self, question_id: str) -> list[dict[str, Any]]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM question_audit_log WHERE question_id = ? ORDER BY created_at ASC", (question_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_questions_by_knowledge(self, knowledge_version_id: str) -> list[dict[str, Any]]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT DISTINCT qv.*
                FROM question_versions qv
                JOIN question_source_references qsr ON qv.question_version_id = qsr.question_version_id
                WHERE qsr.knowledge_version_id = ?
                ORDER BY qv.created_at DESC
                """,
                (knowledge_version_id,),
            ).fetchall()
            return [self._attach_sources(connection, self._decode(row)) for row in rows]

    def get_all_questions_for_analytics(self) -> list[dict[str, Any]]:
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                """
                SELECT qv.*
                FROM question_versions qv
                JOIN question_items qi ON qv.question_id = qi.question_id
                ORDER BY qv.created_at DESC
                """
            ).fetchall()
            return [self._attach_sources(connection, self._decode(row)) for row in rows]

