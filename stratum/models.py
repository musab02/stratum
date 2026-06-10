"""Shared Pydantic models for pipelines, profiling, auth, and engagements."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class UserRole(str, Enum):
    ADMIN = "admin"
    CLIENT = "client"


class EngagementTier(str, Enum):
    STARTER = "starter"
    GROWTH = "growth"
    ENTERPRISE = "enterprise"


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


class ExportFormat(str, Enum):
    PARQUET = "parquet"
    JSONL = "jsonl"
    RAG_CHUNKS = "rag_chunks"


class AuditEventType(str, Enum):
    PIPELINE_START = "pipeline_start"
    PROFILE = "profile"
    TRANSFORM = "transform"
    EXPORT = "export"
    DRIFT = "drift"
    PIPELINE_COMPLETE = "pipeline_complete"
    PIPELINE_FAILED = "pipeline_failed"


class ConnectorType(str, Enum):
    FILE = "file"
    SALESFORCE = "salesforce"
    HUBSPOT = "hubspot"
    DYNAMICS = "dynamics"
    SHAREPOINT = "sharepoint"
    GOOGLE_DRIVE = "google_drive"


class ReadinessDimension(BaseModel):
    name: str
    label: str
    score: float = Field(ge=0.0, le=100.0)
    weight: float = Field(ge=0.0, le=1.0)
    summary: str = ""


class DataReadinessScore(BaseModel):
    """Data Readiness Score™ — proprietary 5-dimension framework."""

    total: float = Field(ge=0.0, le=100.0)
    completeness: float = Field(ge=0.0, le=100.0)
    consistency: float = Field(ge=0.0, le=100.0)
    duplication: float = Field(ge=0.0, le=100.0)
    standardization: float = Field(ge=0.0, le=100.0)
    ai_readiness: float = Field(ge=0.0, le=100.0)
    dimensions: list[ReadinessDimension] = Field(default_factory=list)
    grade: str = "F"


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
    readiness: DataReadinessScore | None = None
    columns: list[ColumnProfile] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class CleansingOptions(BaseModel):
    dedupe: bool = True
    normalize_whitespace: bool = True
    standardize_dates: bool = True
    coerce_numeric_strings: bool = True
    drop_empty_columns: bool = True
    fill_nulls_strategy: str = "none"
    rename_columns_snake_case: bool = True


class PipelineConfig(BaseModel):
    version: str = "1.0"
    name: str
    source_path: str
    engagement_id: str | None = None
    options: CleansingOptions = Field(default_factory=CleansingOptions)
    export_formats: list[ExportFormat] = Field(
        default_factory=lambda: [ExportFormat.PARQUET, ExportFormat.JSONL, ExportFormat.RAG_CHUNKS]
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


class AuditEvent(BaseModel):
    id: str
    pipeline_id: str
    user_id: str | None = None
    event_type: AuditEventType
    step: str = ""
    action: str
    details: dict[str, Any] = Field(default_factory=dict)
    rows_affected: int = 0
    columns_affected: list[str] = Field(default_factory=list)
    created_at: datetime


class DriftReport(BaseModel):
    pipeline_id: str
    previous_pipeline_id: str | None = None
    previous_score: float
    current_score: float
    score_delta: float
    column_changes: list[str] = Field(default_factory=list)
    alerts: list[str] = Field(default_factory=list)
    detected_at: datetime


class PipelineResult(BaseModel):
    pipeline_id: str
    status: PipelineStatus
    profile: DatasetProfile | None = None
    output_paths: dict[str, str] = Field(default_factory=dict)
    config_path: str | None = None
    audit_log: list[AuditEvent] = Field(default_factory=list)
    drift: DriftReport | None = None
    rows_in: int = 0
    rows_out: int = 0
    issues_fixed: list[str] = Field(default_factory=list)
    error: str | None = None
    completed_at: datetime | None = None


class ServicePackage(BaseModel):
    tier: EngagementTier
    name: str
    setup_fee_usd: int
    monthly_retainer_usd: int
    max_data_sources: int | None
    includes_one_time_cleanse: bool
    includes_readiness_report: bool
    includes_monthly_monitoring: bool
    includes_drift_detection: bool
    includes_dedicated_support: bool
    includes_custom_integrations: bool
    description: str
    deliverables: list[str] = Field(default_factory=list)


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
    stripe_subscription_id: str | None = None


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole = UserRole.CLIENT
    client_id: str | None = None
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    role: UserRole
    client_id: str | None
    full_name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ConnectorStatus(BaseModel):
    connector: ConnectorType
    configured: bool
    display_name: str
    description: str
    auth_url: str | None = None


class ConnectorSyncRequest(BaseModel):
    connector: ConnectorType
    source_id: str
    engagement_id: str | None = None


class AdminStats(BaseModel):
    clients: int
    engagements: int
    pipelines: int
    users: int
    avg_readiness_score: float | None
    active_retainers: int
