from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from uuid import uuid4

from .models import AuthError


SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_KEYLEN = 64
SALT_BYTES = 16


def hash_password(password: str) -> str:
    """
    Hash a password using standard library scrypt with a cryptographically secure 16-byte salt.
    Format: scrypt$N$r$p$salt_hex$hash_hex
    """
    if not isinstance(password, str) or not password:
        raise AuthError("Password must be a non-empty string")
    if len(password) < 8:
        raise AuthError("Password must be at least 8 characters long")

    salt = os.urandom(SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        maxmem=0,
        dklen=SCRYPT_KEYLEN,
    )
    salt_hex = salt.hex()
    derived_hex = derived.hex()
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_hex}${derived_hex}"


def verify_password(password: str, stored_hash: str) -> bool:
    """
    Verify a plaintext password against a stored scrypt hash in constant time.
    """
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False

    try:
        n = int(parts[1])
        r = int(parts[2])
        p = int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected_hash = bytes.fromhex(parts[5])

        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            maxmem=0,
            dklen=len(expected_hash),
        )
        return hmac.compare_digest(derived, expected_hash)
    except Exception:
        return False


def generate_session_id() -> str:
    """Generate a 256-bit cryptographically secure URL-safe session token."""
    return secrets.token_urlsafe(32)


def generate_csrf_token() -> str:
    """Generate a 256-bit cryptographically secure CSRF token."""
    return secrets.token_urlsafe(32)


def generate_user_id() -> str:
    """Generate a unique identifier for a user entity."""
    return f"usr_{uuid4().hex[:12]}"


def generate_audit_id() -> str:
    """Generate a unique identifier for an audit log entry."""
    return f"auth_aud_{uuid4().hex[:16]}"
