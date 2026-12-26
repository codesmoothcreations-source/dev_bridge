"""Email service — stub for V1. Logs to console when SMTP is not configured."""
from __future__ import annotations

import logging

from backend.core.config import settings

logger = logging.getLogger("devbridge")


async def send_email(to: str, subject: str, body: str) -> None:
    """Send an email. Logs to console if SMTP is not configured."""
    if not settings.smtp_host:
        logger.info(
            "\n=== EMAIL (dev) ===\nTo: %s\nSubject: %s\nBody:\n%s\n=== END ===\n",
            to, subject, body,
        )
        return
    logger.warning("SMTP not wired yet — email to %s dropped", to)


async def send_otp_email(to: str, code: str, purpose: str) -> None:
    await send_email(
        to,
        "Your DevBridge verification code",
        f"Your code is: {code}\nIt expires in {settings.otp_ttl_minutes} minutes.",
    )


async def send_password_reset_email(to: str, token: str) -> None:
    await send_email(
        to,
        "Reset your DevBridge password",
        f"Use this token to reset your password: {token}\n"
        f"It expires in {settings.password_reset_ttl_minutes} minutes.",
    )