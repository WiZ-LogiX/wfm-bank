from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ConversationStore:
    """Small durable conversation store using only the Python standard library."""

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
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    message_id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL REFERENCES conversations(conversation_id),
                    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    response_json TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                    ON messages(conversation_id, created_at);
                """
            )

    def ensure_conversation(self, conversation_id: str | None = None) -> str:
        conversation_id = conversation_id or f"conv_{uuid.uuid4().hex}"
        now = _now()
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO conversations(conversation_id, created_at, updated_at) VALUES (?, ?, ?)",
                (conversation_id, now, now),
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                (now, conversation_id),
            )
        return conversation_id

    def append_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        response: dict[str, Any] | None = None,
        message_id: str | None = None,
    ) -> str:
        if role not in {"user", "assistant"}:
            raise ValueError("role must be user or assistant")
        message_id = message_id or f"msg_{uuid.uuid4().hex}"
        now = _now()
        with self._lock, self._connect() as connection:
            connection.execute(
                "INSERT INTO messages(message_id, conversation_id, role, content, response_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (message_id, conversation_id, role, content, json.dumps(response, ensure_ascii=False) if response else None, now),
            )
            connection.execute("UPDATE conversations SET updated_at = ? WHERE conversation_id = ?", (now, conversation_id))
        return message_id

    def get_conversation(self, conversation_id: str, limit: int = 50) -> dict[str, Any] | None:
        limit = max(1, min(int(limit), 200))
        with self._lock, self._connect() as connection:
            conversation = connection.execute(
                "SELECT conversation_id, created_at, updated_at FROM conversations WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()
            if conversation is None:
                return None
            rows = connection.execute(
                "SELECT message_id, role, content, response_json, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?",
                (conversation_id, limit),
            ).fetchall()
        messages = []
        for row in rows:
            messages.append(
                {
                    "message_id": row["message_id"],
                    "role": row["role"],
                    "content": row["content"],
                    "response": json.loads(row["response_json"]) if row["response_json"] else None,
                    "created_at": row["created_at"],
                }
            )
        return {
            "conversation_id": conversation["conversation_id"],
            "created_at": conversation["created_at"],
            "updated_at": conversation["updated_at"],
            "messages": messages,
        }

