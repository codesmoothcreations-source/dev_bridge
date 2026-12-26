"""Unit tests for app.core.deps — auth deps + role guards."""
from __future__ import annotations

import pytest
from fastapi import Depends
from httpx import ASGITransport, AsyncClient

from backend.core.deps import CurrentUser, require_roles
from backend.core.enums import Role
from backend.core.security import create_access_token
from backend.main import create_app


def _build_test_app():
    app = create_app()

    @app.get("/_test/me")
    async def _me(user: CurrentUser) -> dict:
        return {"sub": user["sub"], "role": user["role"]}

    @app.get("/_test/mentor_only")
    async def _mentor_only(user: dict = Depends(require_roles(Role.MENTOR))) -> dict:
        return {"ok": True, "sub": user["sub"]}

    return app


@pytest.mark.asyncio
async def test_current_user_valid_token():
    app = _build_test_app()
    tok = create_access_token("u1", role="learner")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/_test/me", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    assert r.json() == {"sub": "u1", "role": "learner"}


@pytest.mark.asyncio
async def test_current_user_missing_header():
    app = _build_test_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/_test/me")
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


@pytest.mark.asyncio
async def test_current_user_bad_token():
    app = _build_test_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get(
            "/_test/me", headers={"Authorization": "Bearer not.a.jwt"}
        )
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


@pytest.mark.asyncio
async def test_require_roles_allows_correct_role():
    app = _build_test_app()
    tok = create_access_token("m1", role="mentor")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get(
            "/_test/mentor_only", headers={"Authorization": f"Bearer {tok}"}
        )
    assert r.status_code == 200
    assert r.json() == {"ok": True, "sub": "m1"}


@pytest.mark.asyncio
async def test_require_roles_denies_wrong_role():
    app = _build_test_app()
    tok = create_access_token("l1", role="learner")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get(
            "/_test/mentor_only", headers={"Authorization": f"Bearer {tok}"}
        )
    assert r.status_code == 403
    assert r.json()["code"] == "forbidden"