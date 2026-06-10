"""Connector registry."""

from __future__ import annotations

from stratum.connectors.dynamics import DynamicsConnector
from stratum.connectors.google_drive import GoogleDriveConnector
from stratum.connectors.hubspot import HubSpotConnector
from stratum.connectors.salesforce import SalesforceConnector
from stratum.connectors.sharepoint import SharePointConnector
from stratum.models import ConnectorType

_REGISTRY = {
    ConnectorType.SALESFORCE: SalesforceConnector,
    ConnectorType.HUBSPOT: HubSpotConnector,
    ConnectorType.DYNAMICS: DynamicsConnector,
    ConnectorType.SHAREPOINT: SharePointConnector,
    ConnectorType.GOOGLE_DRIVE: GoogleDriveConnector,
}


def get_connector(connector_type: ConnectorType):
    cls = _REGISTRY.get(connector_type)
    if not cls:
        raise ValueError(f"Unknown connector: {connector_type}")
    return cls()


def all_connectors():
    return [get_connector(t) for t in _REGISTRY]
