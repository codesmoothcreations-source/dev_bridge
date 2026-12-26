"""Unit tests for app.main — health, exception handler, CORS, 404."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from backend.core.exceptions import NotFoundError
from backend.main import app, create_app


@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["app"] == "DevBridge"
    assert body["env"] in {"development", "staging", "production", "test"}


@pytest.mark.asyncio
async def test_app_error_handler_returns_standard_shape():
    test_app = create_app()

    @test_app.get("/_test/boom")
    async def _boom():
        raise NotFoundError("drop not found", details={"drop_id": "abc"})

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as client:
        r = await client.get("/_test/boom")
    assert r.status_code == 404
    assert r.json() == {
        "code": "not_found",
        "message": "drop not found",
        "details": {"drop_id": "abc"},
    }


@pytest.mark.asyncio
async def test_cors_headers_present():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    assert r.status_code in {200, 204}
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"


@pytest.mark.asyncio
async def test_unknown_route_returns_404():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get("/does-not-exist")
    assert r.status_code == 404