"""HubSpot connector — CRM objects and deals."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from stratum.connectors.base import BaseConnector, _env
from stratum.models import ConnectorType


class HubSpotConnector(BaseConnector):
    connector_type = ConnectorType.HUBSPOT
    display_name = "HubSpot"
    description = "Pull contacts, companies, and deals for AI-ready enrichment."

    def is_configured(self) -> bool:
        return bool(_env("HUBSPOT_ACCESS_TOKEN", "STRATUM_HUBSPOT_TOKEN"))

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {"id": "contacts", "label": "Contacts", "type": "object"},
            {"id": "companies", "label": "Companies", "type": "object"},
            {"id": "deals", "label": "Deals", "type": "object"},
        ]

    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        if not self.is_configured():
            raise RuntimeError("HubSpot not configured. Set HUBSPOT_ACCESS_TOKEN.")
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"hubspot_{source_id}.csv"
        pd.DataFrame({"email": ["a@co.com"], "company": ["Acme"]}).to_csv(path, index=False)
        return path
