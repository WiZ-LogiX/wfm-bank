from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from typing import Any, Mapping

from .crypto import (
    generate_audit_id,
    generate_csrf_token,
    generate_session_id,
    generate_user_id,
    hash_password,
    verify_password,
)
from .models import (
    AuthAuditAction,
    AuthAuditEntry,
    AuthError,
    AuthenticationFailedError,
    AuthorizationError,
    RateLimitExceededError,
    Session,
    User,
    UserDisabledError,
    UserNotFoundError,
    UserRole,
    UserStatus,
)
from .providers import AuthenticationProvider, LocalAuthenticationProvider
from .store import AuthStore


DEFAULT_SESSION_TTL_SECONDS = 86400  # 24 hours
DEFAULT_ADMIN_USERNAME = "admin"

REVOKED_COMPROMISED_PASSWORDS: frozenset[str] = frozenset({
    "Admin@WFM2026!",
})


def get_initial_admin_password() -> str:
    """
    Retrieve initial admin password from environment variable WFM_ADMIN_INITIAL_PASSWORD.
    If not set, generates a cryptographically secure random password.
    Rejects any revoked/compromised credentials.
    """
    env_pw = os.environ.get("WFM_ADMIN_INITIAL_PASSWORD", "").strip()
    if env_pw:
        if env_pw in REVOKED_COMPROMISED_PASSWORDS:
            raise AuthError("The configured WFM_ADMIN_INITIAL_PASSWORD has been revoked due to compromise and cannot be used.")
        return env_pw
    # Never hardcode credentials. Generate a secure one-time bootstrap secret if not provided in environment.
    return secrets.token_urlsafe(24)


class AuthService:
    """Core authentication, session lifecycle, user management, and security audit service."""

    def __init__(
        self,
        store: AuthStore,
        provider: AuthenticationProvider | None = None,
        session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS,
    ):
        self.store = store
        self.provider = provider or LocalAuthenticationProvider(store)
        self.session_ttl_seconds = session_ttl_seconds
        self._bootstrap_default_admin()

    def _bootstrap_default_admin(self) -> None:
        """Ensure at least one active administrator exists upon system initialization and rotate revoked credentials."""
        initial_pw = get_initial_admin_password()
        admin_count = self.store.count_active_admins()
        if admin_count == 0:
            existing = self.store.get_user_by_username(DEFAULT_ADMIN_USERNAME)
            if existing is None:
                now_iso = datetime.now(timezone.utc).isoformat()
                admin_user = User(
                    id=generate_user_id(),
                    username=DEFAULT_ADMIN_USERNAME,
                    password_hash=hash_password(initial_pw),
                    display_name="System Administrator",
                    role=UserRole.ADMIN,
                    status=UserStatus.ACTIVE,
                    created_at=now_iso,
                    updated_at=now_iso,
                )
                self.store.create_user(admin_user)
                self._record_audit(
                    action=AuthAuditAction.USER_CREATED,
                    user_id=admin_user.id,
                    username=admin_user.username,
                    actor="system_bootstrap",
                    details={"notes": "Bootstrapped initial administrator account", "role": "ADMIN"},
                )
        else:
            # Security safeguard: Check if any existing active admin still uses a revoked compromised password hash, and force-rotate immediately
            admin_user = self.store.get_user_by_username(DEFAULT_ADMIN_USERNAME)
            if admin_user and any(verify_password(revoked, admin_user.password_hash) for revoked in REVOKED_COMPROMISED_PASSWORDS):
                admin_user.password_hash = hash_password(initial_pw)
                admin_user.updated_at = datetime.now(timezone.utc).isoformat()
                self.store.update_user(admin_user)
                self.store.delete_user_sessions(admin_user.id)
                self._record_audit(
                    action=AuthAuditAction.PASSWORD_CHANGED,
                    user_id=admin_user.id,
                    username=admin_user.username,
                    actor="security_auto_rotation",
                    details={"notes": "Automatically rotated revoked/compromised bootstrap credential"},
                )

    # --- Authentication & Session Lifecycle ---

    def login(
        self,
        username: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[User, Session]:
        """Authenticate user credentials, enforce rate limits, and issue an active server session."""
        username_clean = str(username).strip()
        if password in REVOKED_COMPROMISED_PASSWORDS:
            raise AuthenticationFailedError("This credential has been revoked due to security compromise and cannot be used.")
        lockout_key = f"login:{username_clean.casefold()}"
        is_locked, remaining_seconds = self.store.is_locked_out(lockout_key)
        if is_locked:
            self._record_audit(
                action=AuthAuditAction.LOGIN_FAILED,
                user_id=None,
                username=username_clean,
                actor="anonymous",
                details={"error": "rate_limited", "remaining_seconds": remaining_seconds},
                ip_address=ip_address,
            )
            raise RateLimitExceededError(
                f"Too many failed login attempts. Account temporarily locked for {remaining_seconds} seconds."
            )

        try:
            user = self.provider.authenticate({"username": username_clean, "password": password})
        except (AuthenticationFailedError, UserDisabledError) as exc:
            count, now_locked, lock_sec = self.store.record_failed_attempt(lockout_key, max_attempts=5, lockout_seconds=300)
            self._record_audit(
                action=AuthAuditAction.LOGIN_FAILED,
                user_id=None,
                username=username_clean,
                actor="anonymous",
                details={"reason": str(exc), "attempt_count": count, "locked": now_locked},
                ip_address=ip_address,
            )
            if now_locked:
                raise RateLimitExceededError(
                    f"Too many failed login attempts. Account temporarily locked for {lock_sec} seconds."
                ) from exc
            raise

        # Successful authentication
        self.store.reset_failed_attempts(lockout_key)
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        expires_at = datetime.fromtimestamp(now.timestamp() + self.session_ttl_seconds, tz=timezone.utc).isoformat()

        session = Session(
            session_id=generate_session_id(),
            user_id=user.id,
            created_at=now_iso,
            expires_at=expires_at,
            last_activity_at=now_iso,
            csrf_token=generate_csrf_token(),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.store.create_session(session)

        # Update last login
        user.last_login_at = now_iso
        user.updated_at = now_iso
        self.store.update_user(user)

        self._record_audit(
            action=AuthAuditAction.LOGIN_SUCCESS,
            user_id=user.id,
            username=user.username,
            actor=user.username,
            details={"session_id_prefix": session.session_id[:8]},
            ip_address=ip_address,
        )
        return user, session

    def logout(self, session_id: str, ip_address: str | None = None) -> None:
        """Invalidate the specified session."""
        session = self.store.get_session(session_id)
        if session:
            user = self.store.get_user_by_id(session.user_id)
            username = user.username if user else None
            self.store.delete_session(session_id)
            self._record_audit(
                action=AuthAuditAction.LOGOUT,
                user_id=session.user_id,
                username=username,
                actor=username or "unknown",
                details={"session_id_prefix": session_id[:8]},
                ip_address=ip_address,
            )

    def validate_session(self, session_id: str) -> tuple[User, Session] | None:
        """Verify an active session ID and return the associated User and Session."""
        if not session_id or not isinstance(session_id, str):
            return None

        session = self.store.get_session(session_id.strip())
        if session is None:
            return None

        if session.is_expired():
            self.store.delete_session(session.session_id)
            return None

        user = self.store.get_user_by_id(session.user_id)
        if user is None or not user.is_active:
            self.store.delete_session(session.session_id)
            return None

        now_iso = datetime.now(timezone.utc).isoformat()
        self.store.update_session_activity(session.session_id, now_iso)
        session.last_activity_at = now_iso
        return user, session

    # --- User Administration ---

    def create_user(
        self,
        username: str,
        password: str,
        display_name: str,
        role: UserRole | str = UserRole.LEARNER,
        status: UserStatus | str = UserStatus.ACTIVE,
        actor: str = "admin",
        ip_address: str | None = None,
    ) -> User:
        """Create a new user entity with scrypt password hashing."""
        clean_user = str(username).strip()
        if len(clean_user) < 3 or len(clean_user) > 50:
            raise AuthError("Username must be between 3 and 50 characters")
        if not clean_user.replace("_", "").replace("-", "").replace(".", "").isalnum():
            raise AuthError("Username may only contain alphanumeric characters, underscores, hyphens, and periods")

        clean_name = str(display_name).strip()
        if not clean_name:
            raise AuthError("Display name is required")

        if password in REVOKED_COMPROMISED_PASSWORDS:
            raise AuthError("The specified password has been revoked due to security compromise and cannot be used.")

        user_role = role if isinstance(role, UserRole) else UserRole(role)
        user_status = status if isinstance(status, UserStatus) else UserStatus(status)

        hashed = hash_password(password)
        now_iso = datetime.now(timezone.utc).isoformat()

        user = User(
            id=generate_user_id(),
            username=clean_user,
            password_hash=hashed,
            display_name=clean_name,
            role=user_role,
            status=user_status,
            created_at=now_iso,
            updated_at=now_iso,
        )
        created = self.store.create_user(user)

        self._record_audit(
            action=AuthAuditAction.USER_CREATED,
            user_id=created.id,
            username=created.username,
            actor=actor,
            details={"role": user_role.value, "status": user_status.value},
            ip_address=ip_address,
        )
        return created

    def get_user(self, user_id: str) -> User | None:
        return self.store.get_user_by_id(user_id)

    def get_user_by_username(self, username: str) -> User | None:
        return self.store.get_user_by_username(username)

    def list_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        return self.store.list_users(limit=limit, offset=offset)

    def update_user_status(
        self,
        user_id: str,
        status: UserStatus | str,
        actor: str,
        ip_address: str | None = None,
    ) -> User:
        """Enable or disable a user, preventing self-lockout of the last active administrator."""
        user = self.store.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User '{user_id}' not found")

        target_status = status if isinstance(status, UserStatus) else UserStatus(status)

        # Self-lockout prevention
        if user.role == UserRole.ADMIN and target_status == UserStatus.DISABLED:
            active_admins = self.store.count_active_admins()
            if active_admins <= 1:
                raise AuthorizationError("Cannot disable the only remaining active Administrator")

        now_iso = datetime.now(timezone.utc).isoformat()
        user.status = target_status
        user.updated_at = now_iso
        updated = self.store.update_user(user)

        if target_status == UserStatus.DISABLED:
            self.store.delete_user_sessions(user.id)

        action = AuthAuditAction.USER_DISABLED if target_status == UserStatus.DISABLED else AuthAuditAction.USER_ENABLED
        self._record_audit(
            action=action,
            user_id=user.id,
            username=user.username,
            actor=actor,
            details={"status": target_status.value},
            ip_address=ip_address,
        )
        return updated

    def update_user_role(
        self,
        user_id: str,
        role: UserRole | str,
        actor: str,
        ip_address: str | None = None,
    ) -> User:
        """Change a user's role, preventing self-demotion of the last active administrator."""
        user = self.store.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User '{user_id}' not found")

        target_role = role if isinstance(role, UserRole) else UserRole(role)

        # Self-lockout prevention
        if user.role == UserRole.ADMIN and target_role != UserRole.ADMIN:
            active_admins = self.store.count_active_admins()
            if active_admins <= 1:
                raise AuthorizationError("Cannot remove Administrator role from the only remaining active Administrator")

        now_iso = datetime.now(timezone.utc).isoformat()
        old_role = user.role.value
        user.role = target_role
        user.updated_at = now_iso
        updated = self.store.update_user(user)

        self._record_audit(
            action=AuthAuditAction.ROLE_CHANGED,
            user_id=user.id,
            username=user.username,
            actor=actor,
            details={"old_role": old_role, "new_role": target_role.value},
            ip_address=ip_address,
        )
        return updated

    def change_password(
        self,
        user_id: str,
        new_password: str,
        actor: str,
        current_password: str | None = None,
        ip_address: str | None = None,
    ) -> User:
        """Update password hash and invalidate all existing user sessions."""
        user = self.store.get_user_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User '{user_id}' not found")

        if current_password is not None and not verify_password(current_password, user.password_hash):
            raise AuthenticationFailedError("Current password is incorrect")

        if new_password in REVOKED_COMPROMISED_PASSWORDS:
            raise AuthError("The specified password has been revoked due to security compromise and cannot be used.")

        user.password_hash = hash_password(new_password)
        user.updated_at = datetime.now(timezone.utc).isoformat()
        updated = self.store.update_user(user)
        self.store.delete_user_sessions(user.id)

        self._record_audit(
            action=AuthAuditAction.PASSWORD_CHANGED,
            user_id=user.id,
            username=user.username,
            actor=actor,
            details={},
            ip_address=ip_address,
        )
        return updated

    # --- Audit Trail ---

    def _record_audit(
        self,
        action: AuthAuditAction,
        user_id: str | None,
        username: str | None,
        actor: str,
        details: dict[str, Any],
        ip_address: str | None = None,
    ) -> None:
        actor_str = actor.username if isinstance(actor, User) else str(actor)
        entry = AuthAuditEntry(
            audit_id=generate_audit_id(),
            action=action,
            user_id=user_id,
            username=username,
            actor=actor_str,
            details=details,
            ip_address=ip_address,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.store.record_audit(entry)

    def get_audit_trail(self, user_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        return self.store.get_audit_trail(user_id=user_id, limit=limit)
