"""Stratum FastAPI service — client portal and pipeline API."""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from stratum.models import (
    CleansingOptions,
    ClientCreate,
    EngagementCreate,
    PipelineResult,
)
from stratum.pipeline import run_pipeline
from stratum.store import StratumStore

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DEMO_CSV = BASE_DIR / "demo" / "messy_crm_export.csv"
DATA_DIR = Path(os.getenv("STRATUM_DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "output"
WEB_DIR = BASE_DIR / "web"
DB_PATH = DATA_DIR / "stratum.db"

for d in (DATA_DIR, UPLOAD_DIR, OUTPUT_DIR):
    d.mkdir(parents=True, exist_ok=True)

store = StratumStore(DB_PATH)

app = FastAPI(
    title="Stratum",
    description="AI-ready data lake cleansing for mid-market enterprises",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/", response_class=HTMLResponse)
async def landing():
    index = WEB_DIR / "index.html"
    if not index.exists():
        raise HTTPException(404, "Landing page not found")
    return HTMLResponse(index.read_text(encoding="utf-8"))


@app.get("/portal", response_class=HTMLResponse)
async def portal():
    page = WEB_DIR / "portal.html"
    if not page.exists():
        raise HTTPException(404, "Portal not found")
    return HTMLResponse(page.read_text(encoding="utf-8"))


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "stratum"}


@app.get("/api/demo/sample")
async def demo_sample():
    """Sample messy CRM export for portal demos and sales calls."""
    if not DEMO_CSV.exists():
        raise HTTPException(404, "Sample file not found")
    return FileResponse(
        DEMO_CSV,
        filename="messy_crm_export.csv",
        media_type="text/csv",
    )


@app.get("/api/pricing")
async def pricing():
    from stratum.store import TIER_PRICING

    return {
        tier.value: {
            "setup_fee_usd": vals["setup"],
            "monthly_retainer_usd": vals["retainer"],
            "description": _tier_description(tier.value),
        }
        for tier, vals in TIER_PRICING.items()
    }


def _tier_description(tier: str) -> str:
    return {
        "starter": "Single source system, up to 5M rows, quarterly health checks.",
        "growth": "Multi-source lake, schema registry, monthly maintenance + SLA.",
        "enterprise": "Complex legacy estate, custom connectors, weekly monitoring.",
    }.get(tier, "")


@app.post("/api/clients")
async def create_client(payload: ClientCreate):
    return store.create_client(payload)


@app.get("/api/clients")
async def list_clients():
    return store.list_clients()


@app.post("/api/engagements")
async def create_engagement(payload: EngagementCreate):
    clients = {c.id for c in store.list_clients()}
    if payload.client_id not in clients:
        raise HTTPException(404, "Client not found")
    return store.create_engagement(payload)


@app.get("/api/engagements")
async def list_engagements():
    return store.list_engagements()


@app.get("/api/pipelines")
async def list_pipelines(engagement_id: str | None = None):
    return store.list_pipelines(engagement_id=engagement_id)


@app.get("/api/pipelines/{pipeline_id}")
async def get_pipeline(pipeline_id: str):
    result = store.get_pipeline(pipeline_id)
    if not result:
        raise HTTPException(404, "Pipeline not found")
    return result


@app.post("/api/pipelines/run", response_model=PipelineResult)
async def run_pipeline_upload(
    file: UploadFile = File(...),
    engagement_id: str | None = None,
    dedupe: bool = True,
    normalize_whitespace: bool = True,
    standardize_dates: bool = True,
    coerce_numeric_strings: bool = True,
):
    suffix = Path(file.filename or "upload.csv").suffix.lower()
    allowed = {".csv", ".json", ".jsonl", ".parquet", ".tsv"}
    if suffix not in allowed:
        raise HTTPException(400, f"Unsupported file type. Allowed: {', '.join(sorted(allowed))}")

    pipeline_id = str(uuid.uuid4())
    dest = UPLOAD_DIR / f"{pipeline_id}{suffix}"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    options = CleansingOptions(
        dedupe=dedupe,
        normalize_whitespace=normalize_whitespace,
        standardize_dates=standardize_dates,
        coerce_numeric_strings=coerce_numeric_strings,
    )
    result = run_pipeline(
        dest,
        OUTPUT_DIR / pipeline_id,
        pipeline_id=pipeline_id,
        options=options,
    )
    store.save_pipeline(result, source_path=str(dest), engagement_id=engagement_id)
    return result


@app.get("/api/pipelines/{pipeline_id}/download/{artifact}")
async def download_artifact(pipeline_id: str, artifact: str):
    run_dir = OUTPUT_DIR / pipeline_id
    if not run_dir.exists():
        raise HTTPException(404, "Pipeline output not found")

    mapping = {
        "parquet": list(run_dir.glob("*_cleansed.parquet")),
        "jsonl": list(run_dir.glob("*_cleansed.jsonl")),
        "rag_chunks": list(run_dir.glob("*_rag_chunks.jsonl")),
    }
    files = mapping.get(artifact, [])
    if not files:
        raise HTTPException(404, f"Artifact '{artifact}' not found")

    return FileResponse(files[0], filename=files[0].name)
