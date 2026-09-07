from __future__ import annotations

import hmac
from typing import Mapping

from .models import CsrfValidationError, Session


SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})


def validate_csrf(
    method: str,
    headers: Mapping[str, str],
    session: Session | None,
    path: str = "",
) -> None:
    """
    Validate CSRF protection for state-changing requests.
    - Safe methods (GET, HEAD, OPTIONS) are exempt.
    - /api/auth/login is exempt from prior session CSRF check (pre-authentication).
    - Requests using an authenticated session must supply matching X-CSRF-Token header.
    """
    upper_method = method.upper()
    if upper_method in SAFE_METHODS:
        return

    # Login and health endpoints are pre-authentication
    if path in {"/api/auth/login", "/api/health"}:
        return

    # Non-browser API clients using explicit Bearer authorization header are not vulnerable to CSRF
    auth_header = headers.get("Authorization") or headers.get("authorization") or ""
    if auth_header.strip().startswith("Bearer "):
        return

    # If request has an active session, verify CSRF token
    if session is not None:
        header_token = headers.get("X-CSRF-Token") or headers.get("x-csrf-token")
        if not header_token:
            raise CsrfValidationError(
                "Missing X-CSRF-Token header for state-changing request"
            )
        if not hmac.compare_digest(header_token.strip(), session.csrf_token):
            raise CsrfValidationError(
                "Invalid CSRF token provided"
            )
