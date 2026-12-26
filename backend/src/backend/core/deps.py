"""FastAPI dependency helpers: current user extraction, role guards."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from backend.core.database import get_db  # re-exported for convenience
from backend.core.enums import Role
from backend.core.exceptions import ForbiddenError, UnauthorizedError
from backend.core.security import decode_access_token


async def get_current_user(request: Request) -> dict:
    """Extract and validate the bearer token; return the decoded payload."""
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise UnauthorizedError("Missing or invalid Authorization header")
    token = auth[7:].strip()
    try:
        payload = decode_access_token(token)
    except ValueError as e:
        raise UnauthorizedError(
            "Invalid or expired token", details={"reason": str(e)}
        ) from e
    return payload


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_roles(*allowed: Role):
    """Dependency factory: allow only users whose role is in `allowed`."""

    async def _checker(user: CurrentUser) -> dict:
        if user.get("role") not in {r.value for r in allowed}:
            raise ForbiddenError(
                "Insufficient permissions",
                details={"required": [r.value for r in allowed]},
            )
        return user

    return _checker


__all__ = ["get_db", "get_current_user", "CurrentUser", "require_roles"]