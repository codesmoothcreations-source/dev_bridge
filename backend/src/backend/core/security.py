"""Security primitives: bcrypt password hashing, JWT access tokens, opaque token helpers."""
from __future__ import annotations

import asyncio
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from backend.core.config import settings


# ---------------------------------------------------------------------------
# Password hashing (bcrypt) — MUST run off the event loop in async contexts
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    """Hash a password with bcrypt. CPU-bound — use hash_password_async in async routes."""
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


async def hash_password_async(password: str) -> str:
    """Off-loop bcrypt hashing via asyncio.to_thread."""
    return await asyncio.to_thread(hash_password, password)


def verify_password(password: str, hashed: str) -> bool:
    """Return True if password matches hashed. Never raises on malformed hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


async def verify_password_async(password: str, hashed: str) -> bool:
    """Off-loop bcrypt verification."""
    return await asyncio.to_thread(verify_password, password, hashed)


# ---------------------------------------------------------------------------
# JWT access tokens
# ---------------------------------------------------------------------------


def create_access_token(
    subject: str, *, role: str, extra: dict[str, Any] | None = None
) -> str:
    """Create a signed JWT access token."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_ttl_minutes),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token. Raises ValueError on any failure."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except JWTError as e:
        raise ValueError(f"invalid token: {e}") from e
    if payload.get("type") != "access":
        raise ValueError("invalid token type")
    return payload


# ---------------------------------------------------------------------------
# Opaque tokens (refresh / reset / OTP) — random, then hashed before storage
# ---------------------------------------------------------------------------


def generate_opaque_token() -> str:
    """Generate a URL-safe opaque token (32 bytes of entropy)."""
    return secrets.token_urlsafe(32)


def hash_opaque_token(token: str) -> str:
    """Return SHA-256 hex digest of an opaque token (this is what gets stored)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()