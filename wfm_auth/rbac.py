from __future__ import annotations

from enum import Enum
from typing import Collection

from .models import AuthorizationError, User, UserRole


class Permission(str, Enum):
    ASK_WFM = "ASK_WFM"
    BROWSE_KNOWLEDGE = "BROWSE_KNOWLEDGE"
    TAKE_QUIZ = "TAKE_QUIZ"
    VIEW_OWN_HISTORY = "VIEW_OWN_HISTORY"
    USE_CALCULATORS = "USE_CALCULATORS"
    CREATE_QUESTIONS = "CREATE_QUESTIONS"
    EDIT_OWN_QUESTIONS = "EDIT_OWN_QUESTIONS"
    SUBMIT_QUESTIONS = "SUBMIT_QUESTIONS"
    VIEW_MANAGEMENT_QUESTIONS = "VIEW_MANAGEMENT_QUESTIONS"
    APPROVE_QUESTIONS = "APPROVE_QUESTIONS"
    ARCHIVE_QUESTIONS = "ARCHIVE_QUESTIONS"
    GENERATE_QUESTIONS = "GENERATE_QUESTIONS"
    CURATE_KNOWLEDGE = "CURATE_KNOWLEDGE"
    APPROVE_KNOWLEDGE = "APPROVE_KNOWLEDGE"
    BULK_APPROVE_KNOWLEDGE = "BULK_APPROVE_KNOWLEDGE"
    BOOTSTRAP_KNOWLEDGE = "BOOTSTRAP_KNOWLEDGE"
    VIEW_CURATION_AUDIT = "VIEW_CURATION_AUDIT"
    MANAGE_USERS = "MANAGE_USERS"
    MANAGE_ROLES = "MANAGE_ROLES"
    VIEW_ALL_USER_DATA = "VIEW_ALL_USER_DATA"


LEARNER_PERMISSIONS: frozenset[Permission] = frozenset({
    Permission.ASK_WFM,
    Permission.BROWSE_KNOWLEDGE,
    Permission.TAKE_QUIZ,
    Permission.VIEW_OWN_HISTORY,
    Permission.USE_CALCULATORS,
})

PRACTITIONER_PERMISSIONS: frozenset[Permission] = frozenset(
    set(LEARNER_PERMISSIONS) | {
        Permission.CREATE_QUESTIONS,
        Permission.EDIT_OWN_QUESTIONS,
        Permission.SUBMIT_QUESTIONS,
        Permission.VIEW_MANAGEMENT_QUESTIONS,
    }
)

ADMIN_PERMISSIONS: frozenset[Permission] = frozenset(Permission)

ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.LEARNER: LEARNER_PERMISSIONS,
    UserRole.PRACTITIONER: PRACTITIONER_PERMISSIONS,
    UserRole.ADMIN: ADMIN_PERMISSIONS,
}


def has_permission(user_or_role: User | UserRole | str, permission: Permission | str) -> bool:
    """Check if a given user or role possesses a specific permission."""
    if isinstance(user_or_role, User):
        if not user_or_role.is_active:
            return False
        role = user_or_role.role
    else:
        role = user_or_role
    try:
        user_role = UserRole(role)
        perm = Permission(permission)
    except ValueError:
        return False
    return perm in ROLE_PERMISSIONS.get(user_role, frozenset())


def require_permission(user: User, permission: Permission | str) -> None:
    """Raise AuthorizationError if user does not possess the required permission."""
    if not user.is_active:
        raise AuthorizationError("Account is disabled")
    if not has_permission(user.role, permission):
        perm_str = permission.value if isinstance(permission, Enum) else str(permission)
        raise AuthorizationError(f"Permission denied: operation requires '{perm_str}' permission")


def require_role(user: User, allowed_roles: Collection[UserRole | str]) -> None:
    """Raise AuthorizationError if user's role is not within allowed_roles."""
    if not user.is_active:
        raise AuthorizationError("Account is disabled")
    normalized_allowed = {
        r if isinstance(r, UserRole) else UserRole(r) for r in allowed_roles
    }
    if user.role not in normalized_allowed:
        raise AuthorizationError(
            f"Access denied: role '{user.role.value}' does not have permission for this resource"
        )


def can_access_user_data(actor: User, target_user_id: str) -> bool:
    """
    Check if actor is authorized to access personal data of target_user_id.
    Learners and Practitioners can only access their own data.
    Administrators can access any user's data.
    """
    if not actor.is_active:
        return False
    if actor.role == UserRole.ADMIN:
        return True
    return actor.id == target_user_id or actor.username.casefold() == target_user_id.casefold()


def require_user_access(actor: User, target_user_id: str) -> None:
    """Enforce data isolation between users."""
    if not can_access_user_data(actor, target_user_id):
        raise AuthorizationError("Access denied: you cannot access other users' personal data")
