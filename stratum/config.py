"""Versioned pipeline configuration files for reproducible runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from stratum.models import CleansingOptions, ExportFormat, PipelineConfig


CONFIG_VERSION = "1.0"


def build_pipeline_config(
    *,
    name: str,
    source_path: str,
    options: CleansingOptions | None = None,
    export_formats: list[ExportFormat] | None = None,
    engagement_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> PipelineConfig:
    opts = options or CleansingOptions()
    fmts = export_formats or [
        ExportFormat.PARQUET,
        ExportFormat.JSONL,
        ExportFormat.RAG_CHUNKS,
    ]
    return PipelineConfig(
        version=CONFIG_VERSION,
        name=name,
        source_path=source_path,
        engagement_id=engagement_id,
        options=opts,
        export_formats=fmts,
        metadata=metadata or {},
    )


def save_config(config: PipelineConfig, path: str | Path) -> Path:
    """Persist config as YAML for auditability and re-runs."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = config.model_dump(mode="json")
    if p.suffix in {".json"}:
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    else:
        p.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return p


def load_config(path: str | Path) -> PipelineConfig:
    p = Path(path)
    raw = p.read_text(encoding="utf-8")
    if p.suffix == ".json":
        data = json.loads(raw)
    else:
        data = yaml.safe_load(raw)
    return PipelineConfig.model_validate(data)
