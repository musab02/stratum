"""Shared Pydantic models for pipelines, profiling, and engagements."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class EngagementTier(str, Enum):
    STARTER = "starter"  # $5k setup
    GROWTH = "growth"  # $12k setup
    ENTERPRISE = "enterprise"  # $20k setup


class EngagementStatus(str, Enum):
    PROSPECT = "prospect"
    SETUP = "setup"
    ACTIVE_RETAINER = "active_retainer"
    PAUSED = "paused"
    CHURNED = "churned"


class PipelineStatus(str, Enum):
    PENDING = "pending"
    PROFILING = "profiling"
    CLEANSING = "cleansing"
    EXPORTING = "exporting"
    COMPLETE = "complete"
    FAILED = "failed"


class ColumnProfile(BaseModel):
    name: str
    inferred_type: str
    null_rate: float = Field(ge=0.0, le=1.0)
    unique_rate: float = Field(ge=0.0, le=1.0)
    sample_values: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class DatasetProfile(BaseModel):
    source_path: str
    row_count: int
    column_count: int
    duplicate_row_rate: float = Field(ge=0.0, le=1.0)
    overall_quality_score: float = Field(ge=0.0, le=100.0)
    columns: list[ColumnProfile] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class CleansingOptions(BaseModel):
    dedupe: bool = True
    normalize_whitespace: bool = True
    standardize_dates: bool = True
    coerce_numeric_strings: bool = True
    drop_empty_columns: bool = True
    fill_nulls_strategy: str = "none"  # none | empty_string | mode
    rename_columns_snake_case: bool = True


class ExportFormat(str, Enum):
    PARQUET = "parquet"
    JSONL = "jsonl"
    RAG_CHUNKS = "rag_chunks"


class PipelineResult(BaseModel):
    pipeline_id: str
    status: PipelineStatus
    profile: DatasetProfile | None = None
    output_paths: dict[str, str] = Field(default_factory=dict)
    rows_in: int = 0
    rows_out: int = 0
    issues_fixed: list[str] = Field(default_factory=list)
    error: str | None = None
    completed_at: datetime | None = None


class ClientCreate(BaseModel):
    name: str
    industry: str = ""
    employee_count: int = Field(ge=1, default=100)
    contact_email: str = ""


class ClientOut(BaseModel):
    id: str
    name: str
    industry: str
    employee_count: int
    contact_email: str
    created_at: datetime


class EngagementCreate(BaseModel):
    client_id: str
    tier: EngagementTier = EngagementTier.GROWTH
    setup_fee_usd: int | None = None
    monthly_retainer_usd: int | None = None
    data_sources: list[str] = Field(default_factory=list)


class EngagementOut(BaseModel):
    id: str
    client_id: str
    tier: EngagementTier
    status: EngagementStatus
    setup_fee_usd: int
    monthly_retainer_usd: int
    data_sources: list[str]
    created_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)
