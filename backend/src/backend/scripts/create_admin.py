"""CLI: create an admin user. Usage: python -m scripts.create_admin --email a@b.c --password secret123"""
from __future__ import annotations

import argparse
import asyncio
import sys

from sqlalchemy import select

from backend.core.database import AsyncSessionLocal
from backend.core.enums import Role
from backend.core.security import hash_password_async
from backend.modules.auth.models import UserCredential
from backend.modules.scoring.models import LearnerStats
from backend.modules.users.models import UserProfile


async def _create(email: str, password: str) -> None:
    normalized = email.lower()
    async with AsyncSessionLocal() as db:
        existing = (
            await db.execute(
                select(UserCredential).where(UserCredential.email == normalized)
            )
        ).scalar_one_or_none()
        if existing:
            print(f"ERROR: {normalized} already exists", file=sys.stderr)
            sys.exit(1)

        user = UserCredential(
            email=normalized,
            password_hash=await hash_password_async(password),
            email_verified=True,
            role=Role.ADMIN,
        )
        db.add(user)
        await db.flush()
        db.add(UserProfile(user_id=user.id, display_name="Admin"))
        db.add(LearnerStats(learner_id=user.id))
        await db.commit()
        print(f"OK: admin created — id={user.id} email={user.email}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--email", required=True)
    p.add_argument("--password", required=True)
    args = p.parse_args()
    asyncio.run(_create(args.email, args.password))


if __name__ == "__main__":
    main()