from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from .models import (
    AuthAuditAction,
    AuthAuditEntry,
    AuthError,
    Session,
    User,
    UserRole,
    UserStatus,
)


class AuthStore:
    """SQLite persistence store for users, active sessions, and security audit logs."""

    def __init__(self, database_path: Path | str = "ask_wfm.sqlite3"):
        self.path = Path(database_path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        return connection

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    display_name TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('LEARNER', 'PRACTITIONER', 'ADMIN')),
                    status TEXT NOT NULL CHECK(status IN ('ACTIVE', 'DISABLED')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_login_at TEXT
                );
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    last_activity_at TEXT NOT NULL,
                    csrf_token TEXT NOT NULL,
                    ip_address TEXT,
                    user_agent TEXT
                );
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS failed_logins (
                    key TEXT PRIMARY KEY,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    last_attempt_at TEXT NOT NULL,
                    locked_until TEXT
                );
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_audit_log (
                    audit_id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    user_id TEXT,
                    username TEXT,
                    actor TEXT NOT NULL,
                    details_json TEXT NOT NULL,
                    ip_address TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_auth_audit_user ON auth_audit_log(user_id);
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_auth_audit_created ON auth_audit_log(created_at DESC);
                """
            )

    # --- User Management ---

    def create_user(self, user: User) -> User:
        with self._connect() as connection:
            try:
                connection.execute(
                    """
                    INSERT INTO users (id, username, password_hash, display_name, role, status, created_at, updated_at, last_login_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        user.id,
                        user.username,
                        user.password_hash,
                        user.display_name,
                        user.role.value if isinstance(user.role, UserRole) else str(user.role),
                        user.status.value if isinstance(user.status, UserStatus) else str(user.status),
                        user.created_at,
                        user.updated_at,
                        user.last_login_at,
                    ),
                )
                connection.commit()
            except sqlite3.IntegrityError as exc:
                raise AuthError(f"Username '{user.username}' is already taken") from exc
        return user

    def get_user_by_id(self, user_id: str) -> User | None:
        with self._connect() as connection:
            cursor = connection.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return self._row_to_user(row)

    def get_user_by_username(self, username: str) -> User | None:
        with self._connect() as connection:
            cursor = connection.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE;", (username.strip(),))
            row = cursor.fetchone()
            if row is None:
                return None
            return self._row_to_user(row)

    def update_user(self, user: User) -> User:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE users
                SET username = ?,
                    password_hash = ?,
                    display_name = ?,
                    role = ?,
                    status = ?,
                    updated_at = ?,
                    last_login_at = ?
                WHERE id = ?;
                """,
                (
                    user.username,
                    user.password_hash,
                    user.display_name,
                    user.role.value if isinstance(user.role, UserRole) else str(user.role),
                    user.status.value if isinstance(user.status, UserStatus) else str(user.status),
                    user.updated_at,
                    user.last_login_at,
                    user.id,
                ),
            )
            connection.commit()
        return user

    def list_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        with self._connect() as connection:
            cursor = connection.execute(
                "SELECT * FROM users ORDER BY created_at ASC LIMIT ? OFFSET ?;",
                (limit, offset),
            )
            return [self._row_to_user(row) for row in cursor.fetchall()]

    def count_active_admins(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                "SELECT COUNT(*) AS total FROM users WHERE role = 'ADMIN' AND status = 'ACTIVE';"
            )
            row = cursor.fetchone()
            return int(row["total"]) if row else 0

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            display_name=row["display_name"],
            role=UserRole(row["role"]),
            status=UserStatus(row["status"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_login_at=row["last_login_at"],
        )

    # --- Session Management ---

    def create_session(self, session: Session) -> Session:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO sessions (session_id, user_id, created_at, expires_at, last_activity_at, csrf_token, ip_address, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    session.session_id,
                    session.user_id,
                    session.created_at,
                    session.expires_at,
                    session.last_activity_at,
                    session.csrf_token,
                    session.ip_address,
                    session.user_agent,
                ),
            )
            connection.commit()
        return session

    def get_session(self, session_id: str) -> Session | None:
        with self._connect() as connection:
            cursor = connection.execute("SELECT * FROM sessions WHERE session_id = ?;", (session_id,))
            row = cursor.fetchone()
            if row is None:
                return None
            return Session(
                session_id=row["session_id"],
                user_id=row["user_id"],
                created_at=row["created_at"],
                expires_at=row["expires_at"],
                last_activity_at=row["last_activity_at"],
                csrf_token=row["csrf_token"],
                ip_address=row["ip_address"],
                user_agent=row["user_agent"],
            )

    def update_session_activity(self, session_id: str, now_iso: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE sessions SET last_activity_at = ? WHERE session_id = ?;",
                (now_iso, session_id),
            )
            connection.commit()

    def delete_session(self, session_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM sessions WHERE session_id = ?;", (session_id,))
            connection.commit()

    def delete_user_sessions(self, user_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM sessions WHERE user_id = ?;", (user_id,))
            connection.commit()

    def delete_expired_sessions(self) -> int:
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM sessions WHERE expires_at <= ?;", (now_iso,))
            count = cursor.rowcount
            connection.commit()
            return count

    # --- Rate Limiting & Failed Logins ---

    def is_locked_out(self, key: str) -> tuple[bool, int]:
        with self._connect() as connection:
            cursor = connection.execute("SELECT * FROM failed_logins WHERE key = ?;", (key,))
            row = cursor.fetchone()
            if not row or not row["locked_until"]:
                return False, 0
            try:
                locked_until = datetime.fromisoformat(row["locked_until"])
                now = datetime.now(timezone.utc)
                if locked_until.tzinfo is None:
                    locked_until = locked_until.replace(tzinfo=timezone.utc)
                if now < locked_until:
                    remaining = int((locked_until - now).total_seconds())
                    return True, max(1, remaining)
                else:
                    return False, 0
            except Exception:
                return False, 0

    def get_failed_attempts(self, key: str) -> int:
        with self._connect() as connection:
            cursor = connection.execute("SELECT attempt_count FROM failed_logins WHERE key = ?;", (key,))
            row = cursor.fetchone()
            return int(row["attempt_count"]) if row else 0

    def get_recent_failed_attempts(self, key: str, window_minutes: int = 15) -> int:
        return self.get_failed_attempts(key)

    def record_failed_attempt(
        self,
        key: str,
        max_attempts: int = 5,
        lockout_seconds: int = 300,
    ) -> tuple[int, bool, int]:
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        with self._connect() as connection:
            cursor = connection.execute("SELECT * FROM failed_logins WHERE key = ?;", (key,))
            row = cursor.fetchone()
            if row is None:
                count = 1
                locked_until = None
                is_locked = False
                rem_sec = 0
            else:
                count = int(row["attempt_count"]) + 1
                locked_until = row["locked_until"]
                if count >= max_attempts:
                    lock_time = datetime.fromtimestamp(now.timestamp() + lockout_seconds, tz=timezone.utc)
                    locked_until = lock_time.isoformat()
                    is_locked = True
                    rem_sec = lockout_seconds
                else:
                    is_locked = False
                    rem_sec = 0

            connection.execute(
                """
                INSERT INTO failed_logins (key, attempt_count, last_attempt_at, locked_until)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    attempt_count = excluded.attempt_count,
                    last_attempt_at = excluded.last_attempt_at,
                    locked_until = excluded.locked_until;
                """,
                (key, count, now_iso, locked_until),
            )
            connection.commit()
            return count, is_locked, rem_sec

    def reset_failed_attempts(self, key: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM failed_logins WHERE key = ?;", (key,))
            connection.commit()

    # --- Audit Logging ---

    def record_audit(self, entry: AuthAuditEntry) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO auth_audit_log (audit_id, action, user_id, username, actor, details_json, ip_address, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    entry.audit_id,
                    entry.action.value if isinstance(entry.action, AuthAuditAction) else str(entry.action),
                    entry.user_id,
                    entry.username,
                    entry.actor,
                    json.dumps(entry.details, ensure_ascii=False),
                    entry.ip_address,
                    entry.created_at,
                ),
            )
            connection.commit()

    def get_audit_trail(self, user_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as connection:
            if user_id:
                cursor = connection.execute(
                    "SELECT * FROM auth_audit_log WHERE user_id = ? ORDER BY created_at DESC LIMIT ?;",
                    (user_id, limit),
                )
            else:
                cursor = connection.execute(
                    "SELECT * FROM auth_audit_log ORDER BY created_at DESC LIMIT ?;",
                    (limit,),
                )
            rows = cursor.fetchall()
            output: list[dict[str, Any]] = []
            for row in rows:
                try:
                    details = json.loads(row["details_json"])
                except Exception:
                    details = {}
                output.append({
                    "audit_id": row["audit_id"],
                    "action": row["action"],
                    "user_id": row["user_id"],
                    "username": row["username"],
                    "actor": row["actor"],
                    "details": details,
                    "ip_address": row["ip_address"],
                    "created_at": row["created_at"],
                })
            return output
