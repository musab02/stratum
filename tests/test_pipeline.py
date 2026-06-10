"""Tests for Stratum cleansing pipeline."""

from pathlib import Path

import pandas as pd

from stratum.cleanser import cleanse_dataframe
from stratum.models import CleansingOptions
from stratum.pipeline import run_pipeline
from stratum.profiler import profile_dataframe


DEMO_CSV = Path(__file__).resolve().parent.parent / "demo" / "messy_crm_export.csv"


def test_profile_detects_quality_issues():
    df = pd.read_csv(DEMO_CSV, dtype=str)
    profile = profile_dataframe(df, source_path=str(DEMO_CSV))
    assert profile.row_count == 9
    assert profile.duplicate_row_rate > 0
    assert profile.overall_quality_score < 100
    assert any("duplicate" in r.lower() for r in profile.recommendations)


def test_cleanse_reduces_rows_and_normalizes_columns():
    df = pd.read_csv(DEMO_CSV, dtype=str)
    cleansed, fixes = cleanse_dataframe(df, CleansingOptions())
    assert len(cleansed) < len(df)
    assert "customer_id" in cleansed.columns
    assert any("duplicate" in f for f in fixes)


def test_pipeline_exports_artifacts(tmp_path):
    result = run_pipeline(DEMO_CSV, tmp_path)
    assert result.status.value == "complete"
    assert result.profile is not None
    assert result.rows_out < result.rows_in
    assert "parquet" in result.output_paths
    assert Path(result.output_paths["parquet"]).exists()
