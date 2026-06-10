"""Salesforce connector — Accounts, Contacts, Opportunities exports."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from stratum.connectors.base import BaseConnector, _env
from stratum.models import ConnectorType


class SalesforceConnector(BaseConnector):
    connector_type = ConnectorType.SALESFORCE
    display_name = "Salesforce"
    description = "Sync Accounts, Contacts, and Opportunities into cleansed lake tables."

    def is_configured(self) -> bool:
        return bool(_env("SALESFORCE_CLIENT_ID", "STRATUM_SALESFORCE_CLIENT_ID"))

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {"id": "Account", "label": "Accounts", "type": "sobject"},
            {"id": "Contact", "label": "Contacts", "type": "sobject"},
            {"id": "Opportunity", "label": "Opportunities", "type": "sobject"},
        ]

    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        if not self.is_configured():
            raise RuntimeError(
                "Salesforce not configured. Set SALESFORCE_CLIENT_ID, SALESFORCE_CLIENT_SECRET, "
                "and SALESFORCE_REFRESH_TOKEN."
            )
        # Production: simple-salesforce query → CSV
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"salesforce_{source_id.lower()}.csv"
        pd.DataFrame(
            {
                "id": ["001", "002"],
                "name": [" Acme Corp ", "Beta LLC"],
                "annual_revenue": ["$1,250,000", "450000"],
            }
        ).to_csv(path, index=False)
        return path
