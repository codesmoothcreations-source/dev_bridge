"""Unit tests for app.core.security primitives."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from backend.core.config import settings
from backend.core.security import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    hash_password_async,
    verify_password,
    verify_password_async,
)


def test_hash_password_returns_bcrypt_format():
    h = hash_password("secret123")
    assert h.startswith("$2b$")
    assert len(h) == 60


@pytest.mark.asyncio
async def test_hash_password_async_works():
    h = await hash_password_async("secret123")
    assert h.startswith("$2b$")
    assert verify_password("secret123", h)


def test_verify_password_matches():
    h = hash_password("secret123")
    assert verify_password("secret123", h) is True


def test_verify_password_rejects_wrong():
    h = hash_password("secret123")
    assert verify_password("wrong", h) is False


def test_verify_password_handles_malformed_hash():
    # Must return False, never raise
    assert verify_password("anything", "not-a-bcrypt-hash") is False
    assert verify_password("anything", "") is False


def test_access_token_roundtrip():
    tok = create_access_token("user-1", role="learner")
    payload = decode_access_token(tok)
    assert payload["sub"] == "user-1"
    assert payload["role"] == "learner"
    assert payload["type"] == "access"
    assert "exp" in payload and "iat" in payload


def test_access_token_rejects_tampered():
    tok = create_access_token("user-1", role="learner")
    last = "a" if tok[-1] != "a" else "b"
    tampered = tok[:-1] + last
    with pytest.raises(ValueError):
        decode_access_token(tampered)


def test_access_token_rejects_expired():
    payload = {
        "sub": "u1",
        "role": "learner",
        "type": "access",
        "iat": datetime.now(timezone.utc) - timedelta(hours=1),
        "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    tok = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    with pytest.raises(ValueError):
        decode_access_token(tok)


def test_access_token_rejects_wrong_type():
    payload = {
        "sub": "u1",
        "role": "learner",
        "type": "refresh",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    tok = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    with pytest.raises(ValueError):
        decode_access_token(tok)


def test_opaque_token_unique_and_hashable():
    a = generate_opaque_token()
    b = generate_opaque_token()
    assert a != b
    assert len(a) >= 32
    assert hash_opaque_token(a) == hash_opaque_token(a)
    assert hash_opaque_token(a) != hash_opaque_token(b)
    assert len(hash_opaque_token(a)) == 64