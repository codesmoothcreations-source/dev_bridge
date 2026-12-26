"""Shared fixtures for tests. Integration tests require TEST_DATABASE_URL."""
from __future__ import annotations

import os
import subprocess
import sys

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core import registry  # noqa: F401 — ensures all models loaded
from backend.core.database import Base
from backend.core.deps import get_db
from backend.main import create_app

TEST_DB_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def _schema_ready():
    """Run `alembic upgrade head` against TEST_DATABASE_URL once per session."""
    if not TEST_DB_URL:
        pytest.skip("TEST_DATABASE_URL not set — integration tests skipped")
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": TEST_DB_URL},
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        pytest.fail(
            f"alembic upgrade failed:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        )
    return True


@pytest_asyncio.fixture
async def test_engine(_schema_ready):
    engine = create_async_engine(TEST_DB_URL, echo=False)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db(test_engine):
    """Clean session: TRUNCATE all tables before each test."""
    async with test_engine.begin() as conn:
        tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
        await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    Session = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with Session() as session:
        yield session


@pytest_asyncio.fixture
async def app(db):
    """FastAPI app with get_db overridden to the test session."""
    test_app = create_app()

    async def _override_get_db():
        try:
            yield db
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    test_app.dependency_overrides[get_db] = _override_get_db
    return test_app


@pytest_asyncio.fixture
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.fixture
def captured_otp(monkeypatch):
    """Capture OTPs that would be emailed."""
    captured: list[dict] = []

    async def _fake(to: str, code: str, purpose: str) -> None:
        captured.append({"to": to, "code": code, "purpose": purpose})

    monkeypatch.setattr("backend.modules.auth.service.send_otp_email", _fake)
    return captured


@pytest.fixture
def captured_reset(monkeypatch):
    """Capture password reset tokens that would be emailed."""
    captured: list[dict] = []

    async def _fake(to: str, token: str) -> None:
        captured.append({"to": to, "token": token})

    monkeypatch.setattr("backend.modules.auth.service.send_password_reset_email", _fake)
    return captured