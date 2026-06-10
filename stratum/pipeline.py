"""End-to-end cleansing pipeline with audit trail and reproducible configs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from stratum.audit import AuditTrail
from stratum.cleanser import cleanse_dataframe
from stratum.config import build_pipeline_config, save_config
from stratum.connectors.files import load_dataset
from stratum.drift import detect_drift
from stratum.exporters.ai_ready import export_dataset
from stratum.models import (
    AuditEventType,
    CleansingOptions,
    ExportFormat,
    PipelineResult,
    PipelineStatus,
)
from stratum.profiler import profile_dataframe


def run_pipeline(
    source_path: str | Path,
    output_dir: str | Path,
    *,
    pipeline_id: str | None = None,
    options: CleansingOptions | None = None,
    export_formats: list[ExportFormat] | None = None,
    user_id: str | None = None,
    engagement_id: str | None = None,
    config_name: str | None = None,
    previous_result: PipelineResult | None = None,
) -> PipelineResult:
    """Profile, cleanse, export, and audit a single dataset."""
    pid = pipeline_id or str(uuid.uuid4())
    source = Path(source_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    opts = options or CleansingOptions()
    fmts = export_formats
    audit = AuditTrail(pipeline_id=pid, user_id=user_id)

    try:
        audit.log(
            AuditEventType.PIPELINE_START,
            "pipeline_started",
            step="init",
            details={"source": str(source), "engagement_id": engagement_id},
        )

        df = load_dataset(source)
        rows_in = len(df)

        profile = profile_dataframe(df, source_path=str(source))
        readiness = profile.readiness
        audit.log(
            AuditEventType.PROFILE,
            "dataset_profiled",
            step="profile",
            details={
                "row_count": profile.row_count,
                "column_count": profile.column_count,
                "readiness_score": readiness.total if readiness else profile.overall_quality_score,
                "readiness_grade": readiness.grade if readiness else None,
                "duplicate_rate": profile.duplicate_row_rate,
            },
        )

        cleansed, fixes = cleanse_dataframe(df, options=opts)
        rows_out = len(cleansed)
        for fix in fixes:
            audit.log(
                AuditEventType.TRANSFORM,
                fix,
                step="cleanse",
                rows_affected=max(0, rows_in - rows_out) if "duplicate" in fix else 0,
            )

        stem = source.stem + "_cleansed"
        paths = export_dataset(cleansed, out, stem=stem, formats=fmts)
        for fmt, path in paths.items():
            audit.log(
                AuditEventType.EXPORT,
                f"exported_{fmt}",
                step="export",
                details={"path": path, "format": fmt},
            )

        config = build_pipeline_config(
            name=config_name or f"pipeline_{pid[:8]}",
            source_path=str(source),
            options=opts,
            export_formats=fmts,
            engagement_id=engagement_id,
        )
        config_path = save_config(config, out / "pipeline_config.yaml")

        drift = None
        if previous_result and previous_result.profile:
            drift = detect_drift(profile, previous_result, pipeline_id=pid)
            if drift:
                audit.log(
                    AuditEventType.DRIFT,
                    "drift_detected",
                    step="drift",
                    details=drift.model_dump(mode="json"),
                )

        audit.log(
            AuditEventType.PIPELINE_COMPLETE,
            "pipeline_complete",
            step="complete",
            details={"rows_in": rows_in, "rows_out": rows_out, "fixes": fixes},
            rows_affected=rows_out,
        )

        return PipelineResult(
            pipeline_id=pid,
            status=PipelineStatus.COMPLETE,
            profile=profile,
            output_paths=paths,
            config_path=str(config_path),
            audit_log=audit.to_list(),
            drift=drift,
            rows_in=rows_in,
            rows_out=rows_out,
            issues_fixed=fixes,
            completed_at=datetime.now(timezone.utc),
        )
    except Exception as exc:
        audit.log(
            AuditEventType.PIPELINE_FAILED,
            "pipeline_failed",
            step="error",
            details={"error": str(exc)},
        )
        return PipelineResult(
            pipeline_id=pid,
            status=PipelineStatus.FAILED,
            audit_log=audit.to_list(),
            error=str(exc),
            completed_at=datetime.now(timezone.utc),
        )
