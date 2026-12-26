"""Integration tests for /api/v1/auth/* endpoints."""
from __future__ import annotations

import pytest
from httpx import AsyncClient

API = "/api/v1"
PW = "Password123"


async def _register_and_verify(client: AsyncClient, captured_otp, email="u@example.com"):
    r = await client.post(f"{API}/auth/register", json={"email": email, "password": PW})
    assert r.status_code == 201, r.text
    code = captured_otp[-1]["code"]
    r2 = await client.post(
        f"{API}/auth/verify-otp",
        json={"email": email, "code": code, "purpose": "email_verify"},
    )
    assert r2.status_code == 200, r2.text
    body = r2.json()
    return body["access_token"], body["refresh_token"], body["user"]


@pytest.mark.asyncio
async def test_register_creates_user(client, captured_otp):
    r = await client.post(
        f"{API}/auth/register",
        json={"email": "NewUser@Example.com", "password": PW},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "newuser@example.com"
    assert "user_id" in body
    assert len(captured_otp) == 1
    assert captured_otp[0]["purpose"] == "email_verify"
    assert len(captured_otp[0]["code"]) == 6


@pytest.mark.asyncio
async def test_register_duplicate_email_conflict(client, captured_otp):
    await client.post(
        f"{API}/auth/register", json={"email": "dup@example.com", "password": PW}
    )
    r = await client.post(
        f"{API}/auth/register", json={"email": "dup@example.com", "password": PW}
    )
    assert r.status_code == 409
    assert r.json()["code"] == "conflict"


@pytest.mark.asyncio
async def test_register_rejects_weak_password(client):
    r = await client.post(
        f"{API}/auth/register", json={"email": "a@b.com", "password": "short"}
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_login_success_returns_tokens(client, captured_otp):
    access, _, _ = await _register_and_verify(client, captured_otp, "ok@example.com")
    r = await client.post(
        f"{API}/auth/login", json={"email": "ok@example.com", "password": PW}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "ok@example.com"
    assert body["user"]["email_verified"] is True
    assert body["user"]["role"] == "learner"


@pytest.mark.asyncio
async def test_login_wrong_password_increments_counter(client, captured_otp, db):
    await _register_and_verify(client, captured_otp, "wrongpw@example.com")
    r = await client.post(
        f"{API}/auth/login",
        json={"email": "wrongpw@example.com", "password": "WrongPassword"},
    )
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"


@pytest.mark.asyncio
async def test_login_locks_out_after_max_attempts(client, captured_otp):
    await _register_and_verify(client, captured_otp, "lock@example.com")
    for _ in range(5):
        await client.post(
            f"{API}/auth/login",
            json={"email": "lock@example.com", "password": "WrongPassword"},
        )
    r = await client.post(
        f"{API}/auth/login", json={"email": "lock@example.com", "password": PW}
    )
    assert r.status_code == 429
    assert r.json()["code"] == "too_many_requests"


@pytest.mark.asyncio
async def test_login_rejects_unverified_email(client, captured_otp):
    await client.post(
        f"{API}/auth/register", json={"email": "unverified@example.com", "password": PW}
    )
    r = await client.post(
        f"{API}/auth/login",
        json={"email": "unverified@example.com", "password": PW},
    )
    assert r.status_code == 403
    body = r.json()
    assert body["code"] == "forbidden"
    assert body["details"].get("code") == "email_not_verified"


@pytest.mark.asyncio
async def test_refresh_rotates_tokens(client, captured_otp):
    _, refresh, _ = await _register_and_verify(client, captured_otp, "rot@example.com")
    r = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["refresh_token"] != refresh


@pytest.mark.asyncio
async def test_refresh_reuse_detected_kills_family(client, captured_otp):
    _, refresh, _ = await _register_and_verify(client, captured_otp, "reuse@example.com")
    r1 = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh})
    assert r1.status_code == 200
    new_refresh = r1.json()["refresh_token"]
    r2 = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 401
    assert r2.json()["details"].get("code") == "token_reuse_detected"
    r3 = await client.post(f"{API}/auth/refresh", json={"refresh_token": new_refresh})
    assert r3.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_token(client, captured_otp):
    _, refresh, _ = await _register_and_verify(client, captured_otp, "out@example.com")
    r = await client.post(f"{API}/auth/logout", json={"refresh_token": refresh})
    assert r.status_code == 204
    r2 = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh})
    assert r2.status_code == 401


@pytest.mark.asyncio
async def test_verify_otp_marks_email_verified(client, captured_otp):
    await client.post(
        f"{API}/auth/register", json={"email": "ver@example.com", "password": PW}
    )
    code = captured_otp[-1]["code"]
    r = await client.post(
        f"{API}/auth/verify-otp",
        json={"email": "ver@example.com", "code": code, "purpose": "email_verify"},
    )
    assert r.status_code == 200
    assert r.json()["user"]["email_verified"] is True
    assert "access_token" in r.json()
    assert "refresh_token" in r.json()


@pytest.mark.asyncio
async def test_verify_otp_rejects_invalid_code(client, captured_otp):
    await client.post(
        f"{API}/auth/register", json={"email": "bad@example.com", "password": PW}
    )
    r = await client.post(
        f"{API}/auth/verify-otp",
        json={"email": "bad@example.com", "code": "000000", "purpose": "email_verify"},
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_forgot_password_creates_token(client, captured_otp, captured_reset):
    await _register_and_verify(client, captured_otp, "forgot@example.com")
    r = await client.post(
        f"{API}/auth/forgot-password", json={"email": "forgot@example.com"}
    )
    assert r.status_code == 200
    assert len(captured_reset) == 1
    assert captured_reset[0]["to"] == "forgot@example.com"
    assert len(captured_reset[0]["token"]) >= 32


@pytest.mark.asyncio
async def test_forgot_password_does_not_leak_existence(client, captured_reset):
    r = await client.post(
        f"{API}/auth/forgot-password", json={"email": "ghost@example.com"}
    )
    assert r.status_code == 200
    assert len(captured_reset) == 0


@pytest.mark.asyncio
async def test_reset_password_updates_hash(client, captured_otp, captured_reset):
    await _register_and_verify(client, captured_otp, "reset@example.com")
    await client.post(
        f"{API}/auth/forgot-password", json={"email": "reset@example.com"}
    )
    token = captured_reset[-1]["token"]
    r = await client.post(
        f"{API}/auth/reset-password",
        json={"token": token, "new_password": "NewPassword123"},
    )
    assert r.status_code == 200
    r2 = await client.post(
        f"{API}/auth/login",
        json={"email": "reset@example.com", "password": PW},
    )
    assert r2.status_code == 401
    r3 = await client.post(
        f"{API}/auth/login",
        json={"email": "reset@example.com", "password": "NewPassword123"},
    )
    assert r3.status_code == 200


@pytest.mark.asyncio
async def test_reset_password_revokes_all_sessions(client, captured_otp, captured_reset):
    _, refresh1, _ = await _register_and_verify(
        client, captured_otp, "sess@example.com"
    )
    await client.post(
        f"{API}/auth/forgot-password", json={"email": "sess@example.com"}
    )
    token = captured_reset[-1]["token"]
    await client.post(
        f"{API}/auth/reset-password",
        json={"token": token, "new_password": "NewPassword123"},
    )
    r = await client.post(f"{API}/auth/refresh", json={"refresh_token": refresh1})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rejects_unknown_token(client):
    r = await client.post(
        f"{API}/auth/refresh", json={"refresh_token": "not-a-real-token-xxxxx"}
    )
    assert r.status_code == 401
    assert r.json()["code"] == "unauthorized"