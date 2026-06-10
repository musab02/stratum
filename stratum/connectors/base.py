"""Base connector interface for enterprise data sources."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import pandas as pd

from stratum.models import ConnectorStatus, ConnectorType


class BaseConnector(ABC):
    connector_type: ConnectorType
    display_name: str
    description: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when API credentials are present."""

    @abstractmethod
    def list_sources(self) -> list[dict[str, Any]]:
        """List available objects/tables/files in the source."""

    @abstractmethod
    def fetch(self, source_id: str, *, output_dir: Path) -> Path:
        """Pull a dataset and return the local file path."""

    def status(self) -> ConnectorStatus:
        return ConnectorStatus(
            connector=self.connector_type,
            configured=self.is_configured(),
            display_name=self.display_name,
            description=self.description,
            auth_url=self.auth_url() if not self.is_configured() else None,
        )

    def auth_url(self) -> str | None:
        return None


def _env(*keys: str) -> str:
    for key in keys:
        val = os.getenv(key, "")
        if val:
            return val
    return ""
