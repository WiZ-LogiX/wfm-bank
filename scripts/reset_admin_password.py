#!/usr/bin/env python3
"""Reset the bootstrap administrator password.

The administrator account is created on first startup with either
WFM_ADMIN_INITIAL_PASSWORD or a random one-time secret. If that secret was
lost (or the database was replaced), this tool sets a new password, revokes
all existing sessions for the account, and records an audit entry.

Usage:
    WFM_ADMIN_INITIAL_PASSWORD='NewStrongPass!' python3 scripts/reset_admin_password.py
    python3 scripts/reset_admin_password.py --password 'NewStrongPass!'
    python3 scripts/reset_admin_password.py --username admin --database ask_wfm.sqlite3
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from wfm_auth.crypto import hash_password
from wfm_auth.models import AuthAuditAction, AuthAuditEntry
from wfm_auth.service import REVOKED_COMPROMISED_PASSWORDS
from wfm_auth.store import AuthStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reset a user's password and revoke their sessions.")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default=None, help="New password (defaults to WFM_ADMIN_INITIAL_PASSWORD).")
    parser.add_argument("--database", default=os.environ.get("WFM_ASK_DB", "ask_wfm.sqlite3"))
    args = parser.parse_args(argv)

    password = (args.password or os.environ.get("WFM_ADMIN_INITIAL_PASSWORD", "")).strip()
    if not password:
        print("Error: provide --password or set WFM_ADMIN_INITIAL_PASSWORD.", file=sys.stderr)
        return 2
    if password in REVOKED_COMPROMISED_PASSWORDS:
        print("Error: this password is on the revoked/compromised list.", file=sys.stderr)
        return 2
    if len(password) < 12:
        print("Error: password must be at least 12 characters.", file=sys.stderr)
        return 2

    store = AuthStore(Path(args.database))
    user = store.get_user_by_username(args.username)
    if user is None:
        print(f"Error: user '{args.username}' not found in {args.database}.", file=sys.stderr)
        return 1

    user.password_hash = hash_password(password)
    from datetime import datetime, timezone
    import uuid

    now = datetime.now(timezone.utc).isoformat()
    user.updated_at = now
    store.update_user(user)
    store.delete_user_sessions(user.id)
    # Clear any login lockout so the new password works immediately.
    with store._connect() as connection:
        connection.execute("DELETE FROM failed_logins WHERE key LIKE ?;", (f"%{user.username}%",))
        connection.commit()
    store.record_audit(
        AuthAuditEntry(
            audit_id=f"auth_audit_{uuid.uuid4().hex}",
            action=AuthAuditAction.PASSWORD_CHANGED,
            user_id=user.id,
            username=user.username,
            actor="admin_password_reset_tool",
            details={"notes": "Password reset via scripts/reset_admin_password.py; all sessions revoked"},
            ip_address=None,
            created_at=now,
        )
    )
    print(f"Password reset for '{user.username}' ({user.role.value}). All sessions revoked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
