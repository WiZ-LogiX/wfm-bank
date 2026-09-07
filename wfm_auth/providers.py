from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping

from .crypto import verify_password
from .models import (
    AuthenticationFailedError,
    User,
    UserDisabledError,
    UserStatus,
)
from .store import AuthStore


class AuthenticationProvider(ABC):
    """Abstract authentication provider interface allowing pluggable auth mechanisms."""

    @abstractmethod
    def authenticate(self, credentials: Mapping[str, Any]) -> User:
        """Authenticate given credentials and return the active User entity."""
        pass

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> User | None:
        """Fetch user by persistent unique ID."""
        pass

    @abstractmethod
    def get_user_by_username(self, username: str) -> User | None:
        """Fetch user by username."""
        pass


class LocalAuthenticationProvider(AuthenticationProvider):
    """Local SQLite-backed authentication provider using scrypt password hashes."""

    def __init__(self, store: AuthStore):
        self.store = store

    def authenticate(self, credentials: Mapping[str, Any]) -> User:
        username = str(credentials.get("username", "")).strip()
        password = str(credentials.get("password", ""))

        if not username or not password:
            raise AuthenticationFailedError("Username and password are required")

        user = self.store.get_user_by_username(username)
        if user is None:
            raise AuthenticationFailedError("Invalid username or password")

        if not verify_password(password, user.password_hash):
            raise AuthenticationFailedError("Invalid username or password")

        if user.status != UserStatus.ACTIVE:
            raise UserDisabledError("Account is disabled. Please contact an administrator.")

        return user

    def get_user_by_id(self, user_id: str) -> User | None:
        return self.store.get_user_by_id(user_id)

    def get_user_by_username(self, username: str) -> User | None:
        return self.store.get_user_by_username(username)


class MicrosoftEntraAuthenticationProvider(AuthenticationProvider):
    """
    Microsoft Entra ID (Azure AD) SSO Authentication Provider (Planned Future Release).
    Designed to integrate OpenID Connect / OAuth2 bearer token verification.
    """

    def __init__(self, tenant_id: str | None = None, client_id: str | None = None):
        self.tenant_id = tenant_id
        self.client_id = client_id

    def authenticate(self, credentials: Mapping[str, Any]) -> User:
        raise NotImplementedError(
            "Microsoft Entra ID authentication is planned for a future enterprise phase. "
            "Use LocalAuthenticationProvider for the current deployment."
        )

    def get_user_by_id(self, user_id: str) -> User | None:
        raise NotImplementedError("Microsoft Entra ID provider is not yet enabled.")

    def get_user_by_username(self, username: str) -> User | None:
        raise NotImplementedError("Microsoft Entra ID provider is not yet enabled.")
