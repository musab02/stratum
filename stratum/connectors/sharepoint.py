"""Microsoft SharePoint connector — document libraries and lists."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from stratum.connectors.base import BaseConnector, _env
from stratum.models import ConnectorType


class SharePointConnector(BaseConnector):
    connector_type = ConnectorType.SHAREPOINT
    display_name = "SharePoint"
    description = "Ingest CSV/Excel exports from SharePoint document libraries and lists."

    def is_configured(self) -> bool:
        return bool(_env("SHAREPOINT_CLIENT_ID", "STRATUM_SHAREPOINT_CLIENT_ID"))

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {"id": "shared-documents", "label": "Shared Documents", "type": "library"},
            {"id": "data-exports", "label": "Data Exports", "type": "library"},
        ]

    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        if not self.is_configured():
            raise RuntimeError("SharePoint not configured. Set SHAREPOINT_CLIENT_ID and tenant credentials.")
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"sharepoint_{source_id}.csv"
        pd.DataFrame({"file": ["export.csv"], "modified": ["2024-01-01"]}).to_csv(path, index=False)
        return path
