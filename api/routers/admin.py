"""Admin dashboard API."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from api.deps import get_store, require_admin
from stratum.models import AdminStats, AuditEvent, ClientOut, EngagementOut, PipelineResult, UserOut
from stratum.store import StratumStore

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats", response_model=AdminStats)
async def stats(
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return AdminStats(**store.admin_stats())


@router.get("/audit", response_model=list[AuditEvent])
async def audit_logs(
    pipeline_id: str | None = None,
    limit: int = 200,
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return store.list_audit_logs(pipeline_id=pipeline_id, limit=limit)


@router.get("/pipelines", response_model=list[PipelineResult])
async def all_pipelines(
    limit: int = 100,
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return store.list_pipelines(limit=limit)


@router.get("/users", response_model=list[UserOut])
async def all_users(
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return store.list_users()


@router.get("/clients", response_model=list[ClientOut])
async def all_clients(
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return store.list_clients()


@router.get("/engagements", response_model=list[EngagementOut])
async def all_engagements(
    _: UserOut = Depends(require_admin),
    store: StratumStore = Depends(get_store),
):
    return store.list_engagements()
