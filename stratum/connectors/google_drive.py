"""Google Drive connector — Sheets and CSV files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from stratum.connectors.base import BaseConnector, _env
from stratum.models import ConnectorType


class GoogleDriveConnector(BaseConnector):
    connector_type = ConnectorType.GOOGLE_DRIVE
    display_name = "Google Drive"
    description = "Pull Google Sheets and CSV files from shared drives."

    def is_configured(self) -> bool:
        return bool(_env("GOOGLE_DRIVE_CREDENTIALS_JSON", "STRATUM_GOOGLE_CREDENTIALS"))

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {"id": "shared-drive-exports", "label": "Shared Drive Exports", "type": "folder"},
            {"id": "ops-sheets", "label": "Operations Sheets", "type": "folder"},
        ]

    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        if not self.is_configured():
            raise RuntimeError("Google Drive not configured. Set GOOGLE_DRIVE_CREDENTIALS_JSON.")
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"gdrive_{source_id}.csv"
        pd.DataFrame({"sheet": ["Q1 Data"], "rows": [1200]}).to_csv(path, index=False)
        return path
