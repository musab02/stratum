"""Standardized service packages — scope definitions for repeatable engagements."""

from __future__ import annotations

from stratum.models import EngagementTier, ServicePackage


SERVICE_PACKAGES: dict[EngagementTier, ServicePackage] = {
    EngagementTier.STARTER: ServicePackage(
        tier=EngagementTier.STARTER,
        name="Starter",
        setup_fee_usd=5_000,
        monthly_retainer_usd=0,
        max_data_sources=2,
        includes_one_time_cleanse=True,
        includes_readiness_report=True,
        includes_monthly_monitoring=False,
        includes_drift_detection=False,
        includes_dedicated_support=False,
        includes_custom_integrations=False,
        description="One-time cleanse and AI readiness report for up to 2 data sources.",
        deliverables=[
            "Data source inventory (up to 2 sources)",
            "Data Readiness Score™ report",
            "One-time cleanse with Parquet, JSONL, and RAG exports",
            "Pipeline configuration file (reproducible YAML)",
            "Transformation audit log",
        ],
    ),
    EngagementTier.GROWTH: ServicePackage(
        tier=EngagementTier.GROWTH,
        name="Growth",
        setup_fee_usd=12_000,
        monthly_retainer_usd=3_500,
        max_data_sources=5,
        includes_one_time_cleanse=True,
        includes_readiness_report=True,
        includes_monthly_monitoring=True,
        includes_drift_detection=True,
        includes_dedicated_support=False,
        includes_custom_integrations=False,
        description="Multi-source lake with monthly monitoring and drift detection.",
        deliverables=[
            "Up to 5 connected data sources",
            "Initial cleanse + AI readiness baseline",
            "Monthly pipeline re-runs",
            "Schema drift detection alerts",
            "Monthly Data Readiness Score™ report",
            "Audit logs for every transformation",
        ],
    ),
    EngagementTier.ENTERPRISE: ServicePackage(
        tier=EngagementTier.ENTERPRISE,
        name="Enterprise",
        setup_fee_usd=20_000,
        monthly_retainer_usd=6_500,
        max_data_sources=None,
        includes_one_time_cleanse=True,
        includes_readiness_report=True,
        includes_monthly_monitoring=True,
        includes_drift_detection=True,
        includes_dedicated_support=True,
        includes_custom_integrations=True,
        description="Unlimited sources, custom connectors, and dedicated support.",
        deliverables=[
            "Unlimited data sources",
            "Custom enterprise connectors (Salesforce, HubSpot, Dynamics, etc.)",
            "Dedicated support channel",
            "Weekly monitoring and drift reports",
            "Custom pipeline configurations per source",
            "Full audit trail and compliance exports",
        ],
    ),
}


def get_package(tier: EngagementTier) -> ServicePackage:
    return SERVICE_PACKAGES[tier]


def list_packages() -> list[ServicePackage]:
    return list(SERVICE_PACKAGES.values())
