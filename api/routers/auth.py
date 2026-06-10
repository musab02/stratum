"""Authentication routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.deps import get_current_user, get_store, require_admin
from stratum.auth import create_access_token, verify_password
from stratum.models import TokenResponse, UserCreate, UserLogin, UserOut
from stratum.store import StratumStore

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut)
async def register(
    payload: UserCreate,
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    try:
        return store.create_user(payload)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, store: StratumStore = Depends(get_store)):
    row = store.get_user_by_email(str(payload.email))
    if not row or not verify_password(payload.password, row.password_hash):
        raise HTTPException(401, "Invalid email or password")
    user = store.get_user(row.id)
    assert user is not None
    token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    return TokenResponse(access_token=token, user=user)


@router.get("/me", response_model=UserOut)
async def me(user: UserOut = Depends(get_current_user)):
    return user
