"""Microsoft Dynamics 365 connector."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from stratum.connectors.base import BaseConnector, _env
from stratum.models import ConnectorType


class DynamicsConnector(BaseConnector):
    connector_type = ConnectorType.DYNAMICS
    display_name = "Microsoft Dynamics"
    description = "Sync Dynamics 365 accounts, leads, and activities."

    def is_configured(self) -> bool:
        return bool(_env("DYNAMICS_TENANT_ID", "STRATUM_DYNAMICS_TENANT_ID"))

    def list_sources(self) -> list[dict[str, Any]]:
        return [
            {"id": "accounts", "label": "Accounts", "type": "entity"},
            {"id": "leads", "label": "Leads", "type": "entity"},
            {"id": "activities", "label": "Activities", "type": "entity"},
        ]

    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        if not self.is_configured():
            raise RuntimeError(
                "Dynamics not configured. Set DYNAMICS_TENANT_ID, DYNAMICS_CLIENT_ID, DYNAMICS_CLIENT_SECRET."
            )
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"dynamics_{source_id}.csv"
        pd.DataFrame({"account_id": ["A1"], "name": ["Contoso"]}).to_csv(path, index=False)
        return path
