"""FastAPI dependencies — auth and store access."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from stratum.auth import decode_access_token
from stratum.models import UserOut, UserRole
from stratum.store import StratumStore

security = HTTPBearer(auto_error=False)


def get_store() -> StratumStore:
    from api.app import store

    return store


async def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(security),
    store: StratumStore = Depends(get_store),
) -> UserOut | None:
    if not creds:
        return None
    try:
        payload = decode_access_token(creds.credentials)
        user = store.get_user(payload["sub"])
        return user
    except Exception:
        return None


async def get_current_user(
    user: UserOut | None = Depends(get_optional_user),
) -> UserOut:
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    return user


async def require_admin(user: UserOut = Depends(get_current_user)) -> UserOut:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user
