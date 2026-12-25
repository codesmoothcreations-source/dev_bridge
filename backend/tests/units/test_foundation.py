from __future__ import annotations

import pytest

from backend.core.config import settings
from backend.core.enums import Role, Tier, Track
from backend.core.exceptions import (
    AppError,
    NotFoundError,
    SubscriptionRequiredError,
)
from backend.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_password_async,
    verify_password,
)


def test_settings_app_name():
    assert settings.app_name == "DevBridge"


def test_role_enum_values():
    assert {r.value for r in Role} == {"learner", "mentor", "admin"}


def test_track_enum_values():
    assert {t.value for t in Track} == {"cpp", "python", "php", "web"}


def test_tier_enum_values():
    assert Tier.ONE == 1
    assert Tier.FIVE == 5


@pytest.mark.asyncio
async def test_hash_password():
    h = hash_password("x")
    assert h.startswith("$2b$")
    h2 = await hash_password_async("x")
    assert h2.startswith("$2b$")


def test_verify_password():
    h = hash_password("x")
    assert verify_password("x", h) is True
    assert verify_password("y", h) is False


def test_access_token_roundtrip():
    tok = create_access_token("u1", role="learner")
    payload = decode_access_token(tok)
    assert payload["sub"] == "u1"
    assert payload["role"] == "learner"
    assert payload["type"] == "access"


def test_exception_hierarchy():
    assert AppError("boom").code == "internal_error"
    assert NotFoundError("x").status_code == 404
    assert SubscriptionRequiredError("x").code == "subscription_required"
    # subclass inherits status_code from ForbiddenError
    assert SubscriptionRequiredError("x").status_code == 403