"""
WFM Authentication & Role-Based Access Control (RBAC) Subsystem
===============================================================
Enterprise security layer supporting local scrypt password authentication,
server-controlled session tokens, CSRF protection, and explicit role permissions.
"""

from __future__ import annotations

from .models import (
    AuthAuditAction,
    AuthAuditEntry,
    AuthError,
    AuthenticationFailedError,
    AuthorizationError,
    CsrfValidationError,
    RateLimitExceededError,
    Session,
    User,
    UserDisabledError,
    UserNotFoundError,
    UserRole,
    UserStatus,
)
from .crypto import (
    generate_audit_id,
    generate_csrf_token,
    generate_session_id,
    generate_user_id,
    hash_password,
    verify_password,
)
from .store import AuthStore
from .providers import (
    AuthenticationProvider,
    LocalAuthenticationProvider,
    MicrosoftEntraAuthenticationProvider,
)
from .service import AuthService
from .rbac import (
    ADMIN_PERMISSIONS,
    LEARNER_PERMISSIONS,
    PRACTITIONER_PERMISSIONS,
    ROLE_PERMISSIONS,
    Permission,
    can_access_user_data,
    has_permission,
    require_permission,
    require_role,
    require_user_access,
)
from .csrf import validate_csrf


__all__ = [
    "User",
    "Session",
    "UserRole",
    "UserStatus",
    "AuthAuditAction",
    "AuthAuditEntry",
    "AuthError",
    "AuthenticationFailedError",
    "AuthorizationError",
    "UserDisabledError",
    "UserNotFoundError",
    "RateLimitExceededError",
    "CsrfValidationError",
    "hash_password",
    "verify_password",
    "generate_session_id",
    "generate_csrf_token",
    "generate_user_id",
    "generate_audit_id",
    "AuthStore",
    "AuthenticationProvider",
    "LocalAuthenticationProvider",
    "MicrosoftEntraAuthenticationProvider",
    "AuthService",
    "Permission",
    "LEARNER_PERMISSIONS",
    "PRACTITIONER_PERMISSIONS",
    "ADMIN_PERMISSIONS",
    "ROLE_PERMISSIONS",
    "has_permission",
    "require_permission",
    "require_role",
    "can_access_user_data",
    "require_user_access",
    "validate_csrf",
]
