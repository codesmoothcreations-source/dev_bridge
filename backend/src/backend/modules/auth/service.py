"""Auth business logic. Routes call these functions — no DB logic in router."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import settings
from backend.core.enums import OTPPurpose
from backend.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    TooManyRequestsError,
    UnauthorizedError,
)
from backend.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password_async,
    verify_password_async,
)
from backend.modules.auth.models import (
    OTPCode,
    PasswordResetToken,
    RefreshToken,
    UserCredential,
)
from backend.modules.scoring.models import LearnerStats
from backend.modules.users.models import UserProfile
from backend.services.email import (
    send_otp_email,
    send_password_reset_email,
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _hash_otp(user_id: UUID, code: str) -> str:
    """OTP hash includes user_id + jwt_secret as salt so identical codes hash differently."""
    payload = f"{user_id}:{code}:{settings.jwt_secret}".encode("utf-8")
    return sha256(payload).hexdigest()


def _is_locked(user: UserCredential, now: datetime) -> bool:
    return user.locked_until is not None and user.locked_until > now


async def _issue_token_pair(
    db: AsyncSession,
    user: UserCredential,
    family_id: UUID | None = None,
) -> tuple[str, str]:
    """Create an access + refresh token pair. Returns (access_raw, refresh_raw)."""
    access = create_access_token(str(user.id), role=user.role.value)

    refresh_raw = generate_opaque_token()
    refresh_hash = hash_opaque_token(refresh_raw)
    token_row = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        family_id=family_id or uuid4(),
        expires_at=_now() + timedelta(days=settings.refresh_token_ttl_days),
    )
    db.add(token_row)
    await db.flush()
    return access, refresh_raw


async def _create_otp(db: AsyncSession, user: UserCredential, purpose: OTPPurpose) -> str:
    """Create an OTP row. Returns the raw code (to send in email)."""
    code = _generate_otp_code()
    db.add(
        OTPCode(
            user_id=user.id,
            purpose=purpose,
            code_hash=_hash_otp(user.id, code),
            expires_at=_now() + timedelta(minutes=settings.otp_ttl_minutes),
        )
    )
    await db.flush()
    return code


async def _revoke_family(db: AsyncSession, family_id: UUID) -> int:
    """Revoke every active token in a family. Returns count revoked."""
    now = _now()
    result = await db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    return result.rowcount or 0


# ---------------------------------------------------------------------------
# Public operations (called by router)
# ---------------------------------------------------------------------------


async def register(db: AsyncSession, email: str, password: str) -> UserCredential:
    """Create a new user + profile + stats + send OTP. Returns the created user."""
    normalized = email.lower()

    existing = (
        await db.execute(
            select(UserCredential).where(UserCredential.email == normalized)
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("Email already registered")

    user = UserCredential(
        email=normalized,
        password_hash=await hash_password_async(password),
        email_verified=False,
    )
    db.add(user)
    await db.flush()

    db.add(UserProfile(user_id=user.id))
    db.add(LearnerStats(learner_id=user.id))

    code = await _create_otp(db, user, OTPPurpose.EMAIL_VERIFY)
    await send_otp_email(user.email, code, OTPPurpose.EMAIL_VERIFY.value)

    await db.flush()
    return user


async def login(
    db: AsyncSession, email: str, password: str
) -> tuple[UserCredential, str, str]:
    """Authenticate a user. Returns (user, access_raw, refresh_raw)."""
    normalized = email.lower()
    now = _now()

    user = (
        await db.execute(
            select(UserCredential).where(UserCredential.email == normalized)
        )
    ).scalar_one_or_none()

    if user is None:
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        raise ForbiddenError("Account is disabled")

    if _is_locked(user, now):
        mins = int((user.locked_until - now).total_seconds() / 60) + 1
        raise TooManyRequestsError(
            "Account is locked — try again later",
            details={"retry_after_minutes": mins},
        )

    if not await verify_password_async(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.max_login_attempts:
            user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            user.failed_login_attempts = 0
        await db.flush()
        raise UnauthorizedError("Invalid email or password")

    if not user.email_verified:
        raise ForbiddenError(
            "Verify your email first", details={"code": "email_not_verified"}
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    access, refresh = await _issue_token_pair(db, user)
    await db.flush()
    return user, access, refresh


async def refresh(db: AsyncSession, raw_refresh: str) -> tuple[str, str]:
    """Rotate refresh token. Kills the family if a revoked token is reused."""
    now = _now()
    token_hash = hash_opaque_token(raw_refresh)

    row = (
        await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
    ).scalar_one_or_none()

    if row is None:
        raise UnauthorizedError("Invalid refresh token")

    if row.revoked_at is not None or row.replaced_by is not None:
        await _revoke_family(db, row.family_id)
        await db.flush()
        raise UnauthorizedError(
            "Token reuse detected — session family revoked",
            details={"code": "token_reuse_detected"},
        )

    if row.expires_at <= now:
        row.revoked_at = now
        await db.flush()
        raise UnauthorizedError("Refresh token expired")

    user = (
        await db.execute(
            select(UserCredential).where(UserCredential.id == row.user_id)
        )
    ).scalar_one()

    if not user.is_active:
        raise ForbiddenError("Account is disabled")

    access, new_refresh_raw = await _issue_token_pair(db, user, family_id=row.family_id)

    new_row = (
        await db.execute(
            select(RefreshToken)
            .where(RefreshToken.family_id == row.family_id)
            .order_by(RefreshToken.created_at.desc())
            .limit(1)
        )
    ).scalar_one()

    row.revoked_at = now
    row.replaced_by = new_row.id
    await db.flush()
    return access, new_refresh_raw


async def logout(db: AsyncSession, raw_refresh: str) -> None:
    """Revoke a refresh token. Idempotent."""
    token_hash = hash_opaque_token(raw_refresh)
    row = (
        await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
    ).scalar_one_or_none()
    if row is None:
        return
    if row.revoked_at is None:
        row.revoked_at = _now()
        await db.flush()


async def verify_otp(
    db: AsyncSession, email: str, code: str, purpose: OTPPurpose
) -> tuple[UserCredential, str, str]:
    """Verify an OTP. On email_verify success, marks verified + issues tokens."""
    if purpose != OTPPurpose.EMAIL_VERIFY:
        raise BadRequestError("Only email_verify OTPs supported in V1")

    now = _now()
    normalized = email.lower()

    user = (
        await db.execute(
            select(UserCredential).where(UserCredential.email == normalized)
        )
    ).scalar_one_or_none()
    if user is None:
        raise BadRequestError("Invalid code")

    otp = (
        await db.execute(
            select(OTPCode)
            .where(
                OTPCode.user_id == user.id,
                OTPCode.purpose == purpose,
                OTPCode.consumed_at.is_(None),
                OTPCode.expires_at > now,
            )
            .order_by(OTPCode.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if otp is None:
        raise BadRequestError("Invalid or expired code")

    if otp.code_hash != _hash_otp(user.id, code):
        raise BadRequestError("Invalid code")

    otp.consumed_at = now
    user.email_verified = True

    access, refresh = await _issue_token_pair(db, user)
    await db.flush()
    return user, access, refresh


async def request_password_reset(db: AsyncSession, email: str) -> None:
    """Create a password reset token and email it. Never reveals if email exists."""
    normalized = email.lower()
    user = (
        await db.execute(
            select(UserCredential).where(UserCredential.email == normalized)
        )
    ).scalar_one_or_none()
    if user is None:
        return

    raw_token = generate_opaque_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=_now() + timedelta(minutes=settings.password_reset_ttl_minutes),
        )
    )
    await db.flush()
    await send_password_reset_email(user.email, raw_token)


async def reset_password(db: AsyncSession, raw_token: str, new_password: str) -> None:
    """Consume a reset token, update password, revoke all sessions."""
    now = _now()
    token_hash = hash_opaque_token(raw_token)

    row = (
        await db.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == token_hash
            )
        )
    ).scalar_one_or_none()

    if row is None or row.consumed_at is not None or row.expires_at <= now:
        raise BadRequestError("Invalid or expired token")

    user = (
        await db.execute(
            select(UserCredential).where(UserCredential.id == row.user_id)
        )
    ).scalar_one()

    user.password_hash = await hash_password_async(new_password)
    row.consumed_at = now

    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await db.flush()