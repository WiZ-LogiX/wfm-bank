from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping


class UserRole(str, Enum):
    LEARNER = "LEARNER"
    PRACTITIONER = "PRACTITIONER"
    ADMIN = "ADMIN"


class UserStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class AuthAuditAction(str, Enum):
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    LOGOUT = "LOGOUT"
    USER_CREATED = "USER_CREATED"
    USER_UPDATED = "USER_UPDATED"
    USER_DISABLED = "USER_DISABLED"
    USER_ENABLED = "USER_ENABLED"
    ROLE_CHANGED = "ROLE_CHANGED"
    PASSWORD_CHANGED = "PASSWORD_CHANGED"
    UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"


class AuthError(ValueError):
    """Base exception for authentication and authorization errors."""
    pass


class AuthenticationFailedError(AuthError):
    """Raised when user credentials cannot be authenticated."""
    pass


class UserDisabledError(AuthError):
    """Raised when an account is marked DISABLED."""
    pass


class UserNotFoundError(AuthError):
    """Raised when a specified user does not exist."""
    pass


class AuthorizationError(AuthError):
    """Raised when an authenticated user lacks permission for an operation."""
    pass


class RateLimitExceededError(AuthError):
    """Raised when too many failed login attempts occur."""
    pass


class CsrfValidationError(AuthError):
    """Raised when CSRF token verification fails on state-changing requests."""
    pass


def _default_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class User:
    """Authenticated user entity."""
    id: str
    username: str
    password_hash: str = ""
    display_name: str = ""
    role: UserRole = UserRole.LEARNER
    status: UserStatus = UserStatus.ACTIVE
    created_at: str = field(default_factory=_default_now_iso)
    updated_at: str = field(default_factory=_default_now_iso)
    last_login_at: str | None = None

    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_practitioner(self) -> bool:
        return self.role in {UserRole.PRACTITIONER, UserRole.ADMIN}

    def to_dict(self, include_hash: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "role": self.role.value if isinstance(self.role, Enum) else str(self.role),
            "status": self.status.value if isinstance(self.status, Enum) else str(self.status),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_login_at": self.last_login_at,
        }
        if include_hash:
            data["password_hash"] = self.password_hash
        return data


@dataclass
class Session:
    """Active server-controlled user session."""
    session_id: str
    user_id: str
    created_at: str
    expires_at: str
    last_activity_at: str
    csrf_token: str
    ip_address: str | None = None
    user_agent: str | None = None

    def is_expired(self) -> bool:
        try:
            exp = datetime.fromisoformat(self.expires_at)
            now = datetime.now(timezone.utc)
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            return now >= exp
        except Exception:
            return True

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "last_activity_at": self.last_activity_at,
            "csrf_token": self.csrf_token,
            "is_expired": self.is_expired(),
        }


@dataclass
class AuthAuditEntry:
    """Audit log entry for authentication and security events."""
    audit_id: str
    action: AuthAuditAction
    user_id: str | None
    username: str | None
    actor: str
    details: dict[str, Any]
    ip_address: str | None
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "action": self.action.value if isinstance(self.action, Enum) else str(self.action),
            "user_id": self.user_id,
            "username": self.username,
            "actor": self.actor,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": self.created_at,
        }
