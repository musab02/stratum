"""End-to-end cleansing pipeline orchestration."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from stratum.cleanser import cleanse_dataframe
from stratum.connectors.files import load_dataset
from stratum.exporters.ai_ready import export_dataset
from stratum.models import (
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
) -> PipelineResult:
    """Profile, cleanse, and export a single dataset."""
    pid = pipeline_id or str(uuid.uuid4())
    source = Path(source_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    try:
        df = load_dataset(source)
        rows_in = len(df)

        profile = profile_dataframe(df, source_path=str(source))
        cleansed, fixes = cleanse_dataframe(df, options=options)
        rows_out = len(cleansed)

        stem = source.stem + "_cleansed"
        paths = export_dataset(
            cleansed,
            out,
            stem=stem,
            formats=export_formats,
        )

        return PipelineResult(
            pipeline_id=pid,
            status=PipelineStatus.COMPLETE,
            profile=profile,
            output_paths=paths,
            rows_in=rows_in,
            rows_out=rows_out,
            issues_fixed=fixes,
            completed_at=datetime.now(timezone.utc),
        )
    except Exception as exc:
        return PipelineResult(
            pipeline_id=pid,
            status=PipelineStatus.FAILED,
            error=str(exc),
            completed_at=datetime.now(timezone.utc),
        )
