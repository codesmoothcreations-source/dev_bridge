"""Unit tests for auth.service helpers. No DB required."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from backend.core.enums import Role
from backend.modules.auth.models import UserCredential
from backend.modules.auth.service import _generate_otp_code, _hash_otp, _is_locked


def _make_user(locked_until=None, failed=0):
    return UserCredential(
        email="x@y.z",
        password_hash="not-a-real-hash",
        role=Role.LEARNER,
        failed_login_attempts=failed,
        locked_until=locked_until,
    )


def test_generate_otp_code_is_six_digits():
    for _ in range(50):
        code = _generate_otp_code()
        assert len(code) == 6
        assert code.isdigit()


def test_hash_otp_is_deterministic_for_same_inputs():
    uid = uuid4()
    assert _hash_otp(uid, "123456") == _hash_otp(uid, "123456")


def test_hash_otp_differs_by_user_id():
    a = _hash_otp(uuid4(), "123456")
    b = _hash_otp(uuid4(), "123456")
    assert a != b


def test_hash_otp_differs_by_code():
    uid = uuid4()
    assert _hash_otp(uid, "111111") != _hash_otp(uid, "222222")


def test_is_locked_true_when_future():
    now = datetime.now(timezone.utc)
    user = _make_user(locked_until=now + timedelta(minutes=5))
    assert _is_locked(user, now) is True


def test_is_locked_false_when_past_or_none():
    now = datetime.now(timezone.utc)
    assert _is_locked(_make_user(locked_until=now - timedelta(minutes=1)), now) is False
    assert _is_locked(_make_user(locked_until=None), now) is False