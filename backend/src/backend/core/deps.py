from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from backend.core.enums import Role
from backend.core.exceptions import ForbiddenError, UnauthorizedError
from backend.core.security import decode_access_token


async def get_current_user(request: Request) -> dict:
    auth = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise UnauthorizedError("missing or malformed authorization header")
    token = auth.removeprefix("Bearer ").strip()
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise UnauthorizedError("invalid or expired token") from exc
    return payload


def require_roles(*roles: Role):
    allowed = {r.value for r in roles}

    async def _dependency(user: Annotated[dict, Depends(get_current_user)]) -> dict:
        if user.get("role") not in allowed:
            raise ForbiddenError("insufficient role")
        return user

    return _dependency


CurrentUser = Annotated[dict, Depends(get_current_user)]