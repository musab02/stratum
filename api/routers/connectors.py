"""Enterprise connector routes."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from api.deps import get_current_user, get_store
from stratum.connectors.registry import all_connectors, get_connector
from stratum.models import ConnectorSyncRequest, ConnectorType, PipelineResult, UserOut
from stratum.pipeline import run_pipeline
from stratum.store import StratumStore

router = APIRouter(prefix="/api/connectors", tags=["connectors"])


@router.get("/")
async def list_connectors(_: UserOut = Depends(get_current_user)):
    return [c.status().model_dump() for c in all_connectors()]


@router.get("/{connector_type}/sources")
async def list_sources(
    connector_type: ConnectorType,
    _: UserOut = Depends(get_current_user),
):
    connector = get_connector(connector_type)
    if not connector.is_configured():
        return {
            "configured": False,
            "sources": connector.list_sources(),
            "message": f"{connector.display_name} credentials not configured — contact admin.",
        }
    return {"configured": True, "sources": connector.list_sources()}


@router.post("/sync", response_model=PipelineResult)
async def sync_and_cleanse(
    payload: ConnectorSyncRequest,
    user: UserOut = Depends(get_current_user),
    store: StratumStore = Depends(get_store),
):
    from api.app import OUTPUT_DIR, UPLOAD_DIR

    connector = get_connector(payload.connector)
    if not connector.is_configured():
        raise HTTPException(
            400,
            f"{connector.display_name} is not configured. Add API credentials to enable sync.",
        )

    sync_dir = UPLOAD_DIR / "connector_sync"
    local_path = connector.fetch(payload.source_id, output_dir=sync_dir)

    previous = None
    if payload.engagement_id:
        previous = store.get_latest_pipeline_for_engagement(payload.engagement_id)

    pipeline_id = str(uuid.uuid4())
    result = run_pipeline(
        local_path,
        OUTPUT_DIR / pipeline_id,
        pipeline_id=pipeline_id,
        user_id=user.id,
        engagement_id=payload.engagement_id,
        config_name=f"{payload.connector.value}_{payload.source_id}",
        previous_result=previous,
    )
    store.save_pipeline(
        result,
        source_path=str(local_path),
        engagement_id=payload.engagement_id,
        user_id=user.id,
    )
    if result.status.value == "failed":
        raise HTTPException(500, result.error or "Pipeline failed")
    return result
