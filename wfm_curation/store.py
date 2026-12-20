from __future__ import annotations

import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .models import CurationAuditEntry, utc_now_iso


class KnowledgeCurationStore:
    """Durable SQLite storage for knowledge curation decisions and audit logs."""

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
                CREATE TABLE IF NOT EXISTS knowledge_curation (
                    knowledge_version_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    reviewed_by TEXT NOT NULL,
                    review_timestamp TEXT NOT NULL,
                    review_comment TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_knowledge_curation_status
                    ON knowledge_curation(status);

                CREATE TABLE IF NOT EXISTS knowledge_curation_audit_log (
                    audit_id TEXT PRIMARY KEY,
                    knowledge_version_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    reason TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_knowledge_curation_audit_version
                    ON knowledge_curation_audit_log(knowledge_version_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_knowledge_curation_audit_time
                    ON knowledge_curation_audit_log(created_at DESC);
                """
            )

    @staticmethod
    def _audit_id() -> str:
        return f"k_audit_{uuid.uuid4().hex}"

    def record_decision(
        self,
        knowledge_version_id: str,
        from_status: str | None,
        to_status: str,
        action: str,
        actor: str,
        reason: str | None = None,
    ) -> CurationAuditEntry:
        """Record an individual curation decision and its immutable audit log entry."""
        now = utc_now_iso()
        audit_id = self._audit_id()
        entry = CurationAuditEntry(
            audit_id=audit_id,
            knowledge_version_id=knowledge_version_id,
            action=action,
            from_status=from_status,
            to_status=to_status,
            actor=actor,
            reason=reason,
            created_at=now,
        )

        with self._lock, self._connect() as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO knowledge_curation (
                        knowledge_version_id, status, reviewed_by, review_timestamp, review_comment, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(knowledge_version_id) DO UPDATE SET
                        status = excluded.status,
                        reviewed_by = excluded.reviewed_by,
                        review_timestamp = excluded.review_timestamp,
                        review_comment = excluded.review_comment,
                        updated_at = excluded.updated_at
                    """,
                    (knowledge_version_id, to_status, actor, now, reason, now),
                )
                connection.execute(
                    """
                    INSERT INTO knowledge_curation_audit_log (
                        audit_id, knowledge_version_id, action, from_status, to_status, actor, reason, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (audit_id, knowledge_version_id, action, from_status, to_status, actor, reason, now),
                )
        return entry

    def record_bulk_decisions(
        self,
        transitions: Sequence[tuple[str, str | None, str]],  # (version_id, from_status, to_status)
        action: str,
        actor: str,
        reason: str | None = None,
    ) -> list[CurationAuditEntry]:
        """Record a batch of curation decisions atomically in SQLite."""
        now = utc_now_iso()
        entries: list[CurationAuditEntry] = []
        curation_params = []
        audit_params = []

        for version_id, from_status, to_status in transitions:
            audit_id = self._audit_id()
            entries.append(
                CurationAuditEntry(
                    audit_id=audit_id,
                    knowledge_version_id=version_id,
                    action=action,
                    from_status=from_status,
                    to_status=to_status,
                    actor=actor,
                    reason=reason,
                    created_at=now,
                )
            )
            curation_params.append((version_id, to_status, actor, now, reason, now))
            audit_params.append((audit_id, version_id, action, from_status, to_status, actor, reason, now))

        if not curation_params:
            return []

        with self._lock, self._connect() as connection:
            with connection:
                connection.executemany(
                    """
                    INSERT INTO knowledge_curation (
                        knowledge_version_id, status, reviewed_by, review_timestamp, review_comment, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(knowledge_version_id) DO UPDATE SET
                        status = excluded.status,
                        reviewed_by = excluded.reviewed_by,
                        review_timestamp = excluded.review_timestamp,
                        review_comment = excluded.review_comment,
                        updated_at = excluded.updated_at
                    """,
                    curation_params,
                )
                connection.executemany(
                    """
                    INSERT INTO knowledge_curation_audit_log (
                        audit_id, knowledge_version_id, action, from_status, to_status, actor, reason, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    audit_params,
                )
        return entries

    def get_curation(self, knowledge_version_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM knowledge_curation WHERE knowledge_version_id = ?",
                (knowledge_version_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_all_curations(self) -> dict[str, dict[str, Any]]:
        with self._lock, self._connect() as connection:
            rows = connection.execute("SELECT * FROM knowledge_curation").fetchall()
            return {row["knowledge_version_id"]: dict(row) for row in rows}

    def get_audit_log(self, knowledge_version_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 1000))
        with self._lock, self._connect() as connection:
            if knowledge_version_id:
                rows = connection.execute(
                    """
                    SELECT * FROM knowledge_curation_audit_log
                    WHERE knowledge_version_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (knowledge_version_id, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT * FROM knowledge_curation_audit_log
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            res = []
            for row in rows:
                d = dict(row)
                d["notes"] = d.get("reason")
                res.append(d)
            return res

    def record_transition(
        self,
        knowledge_version_id: str,
        from_status: str | None,
        to_status: str,
        actor: str,
        notes: str | None = None,
        metadata: dict | None = None,
        action: str = "TRANSITION",
    ) -> CurationAuditEntry:
        return self.record_decision(
            knowledge_version_id=knowledge_version_id,
            from_status=from_status,
            to_status=to_status,
            action=action,
            actor=actor,
            reason=notes,
        )

    def get_audit_history(self, knowledge_version_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        return self.get_audit_log(knowledge_version_id, limit)

    def save_curation_records(self, records: Sequence[Mapping[str, Any]], actor: str = "system") -> None:
        transitions = [
            (
                str(r.get("knowledge_version_id")),
                None,
                str(r.get("lifecycle_status") or r.get("approval_status") or "DRAFT"),
            )
            for r in records
            if r.get("knowledge_version_id")
        ]
        if transitions:
            self.record_bulk_decisions(transitions, action="INITIAL_IMPORT", actor=actor, reason="Initial import")

    def apply_to_records(self, records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        """Apply persisted curation decisions to knowledge records.

        Returns a new list of record dictionaries with curation decisions applied.
        Does NOT mutate the input records in-place, preventing silent approval-state
        changes that could bypass the retrieval approval gate.
        """
        curations = self.get_all_curations()
        if not curations:
            return [dict(r) for r in records]

        result: list[dict[str, Any]] = []
        for record in records:
            new_record = dict(record)
            version_id = str(record.get("knowledge_version_id", ""))
            if version_id in curations:
                decision = curations[version_id]
                status = decision["status"]
                new_record["lifecycle_status"] = status
                new_record["approval_status"] = status
                new_record["reviewed_by"] = decision["reviewed_by"]
                new_record["review_timestamp"] = decision["review_timestamp"]
                new_record["review_comment"] = decision["review_comment"]
            result.append(new_record)
        return result
