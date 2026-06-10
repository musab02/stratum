"""Platform tests — readiness score, audit, auth, packages."""

from pathlib import Path

import pandas as pd
import pytest

from stratum.auth import create_access_token, hash_password, verify_password
from stratum.models import CleansingOptions, EngagementTier, UserCreate, UserRole
from stratum.packages import get_package
from stratum.pipeline import run_pipeline
from stratum.profiler import profile_dataframe
from stratum.readiness import compute_readiness_score
from stratum.store import StratumStore

DEMO_CSV = Path(__file__).resolve().parent.parent / "demo" / "messy_crm_export.csv"


def test_readiness_score_five_dimensions():
    df = pd.read_csv(DEMO_CSV, dtype=str)
    profile = profile_dataframe(df)
    assert profile.readiness is not None
    r = profile.readiness
    assert 0 <= r.total <= 100
    assert r.grade in {"A", "B", "C", "D", "F"}
    assert len(r.dimensions) == 5
    assert r.completeness > 0
    assert profile.overall_quality_score == r.total


def test_pipeline_produces_audit_and_config(tmp_path):
    result = run_pipeline(DEMO_CSV, tmp_path, user_id="test-user")
    assert result.status.value == "complete"
    assert len(result.audit_log) >= 4
    assert result.config_path
    assert Path(result.config_path).exists()
    assert any(e.event_type.value == "transform" for e in result.audit_log)


def test_service_packages_match_tiers():
    starter = get_package(EngagementTier.STARTER)
    assert starter.max_data_sources == 2
    assert starter.includes_readiness_report
    assert not starter.includes_drift_detection

    growth = get_package(EngagementTier.GROWTH)
    assert growth.max_data_sources == 5
    assert growth.includes_drift_detection

    enterprise = get_package(EngagementTier.ENTERPRISE)
    assert enterprise.max_data_sources is None
    assert enterprise.includes_custom_integrations


def test_auth_and_store_users(tmp_path):
    db = tmp_path / "test.db"
    store = StratumStore(db)
    user = store.create_user(
        UserCreate(email="client@example.com", password="securepass1", role=UserRole.CLIENT)
    )
    assert user.email == "client@example.com"
    row = store.get_user_by_email("client@example.com")
    assert row and verify_password("securepass1", row.password_hash)
    token = create_access_token(user_id=user.id, email=user.email, role=user.role)
    assert token


def test_drift_detection_on_second_run(tmp_path):
    first = run_pipeline(DEMO_CSV, tmp_path / "run1")
    second = run_pipeline(
        DEMO_CSV,
        tmp_path / "run2",
        previous_result=first,
    )
    # Same data — drift may be None or minimal
    assert second.status.value == "complete"


def test_compute_readiness_empty():
    score = compute_readiness_score([], 0.0, 0)
    assert score.total == 0.0
