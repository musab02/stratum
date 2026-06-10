"""Production data quality profiler with Data Readiness Score™."""

from __future__ import annotations

import pandas as pd

from stratum.models import ColumnProfile, DatasetProfile
from stratum.readiness import compute_readiness_score
from stratum.schema import infer_column_type


def profile_dataframe(df: pd.DataFrame, source_path: str = "") -> DatasetProfile:
    """Produce a quality profile with Data Readiness Score™ and recommendations."""
    row_count = len(df)
    columns: list[ColumnProfile] = []

    for col in df.columns:
        series = df[col]
        null_rate = float(series.isna().mean()) if row_count else 0.0
        unique_rate = float(series.nunique(dropna=True) / row_count) if row_count else 0.0
        inferred = infer_column_type(series)
        issues: list[str] = []

        if null_rate > 0.5:
            issues.append("high_null_rate")
        if null_rate > 0.0 and inferred in {"integer", "float", "numeric_string"}:
            issues.append("numeric_with_nulls")
        if inferred == "numeric_string":
            issues.append("numbers_stored_as_text")
        if inferred == "datetime" and series.dtype == object:
            issues.append("dates_stored_as_text")
        if unique_rate >= 0.99 and row_count > 10:
            issues.append("near_unique_identifier")
        if str(col).strip() != str(col):
            issues.append("whitespace_in_column_name")
        if " " in str(col) or "-" in str(col):
            issues.append("non_snake_case_column_name")

        samples = series.dropna().astype(str).head(5).tolist()

        columns.append(
            ColumnProfile(
                name=str(col),
                inferred_type=inferred,
                null_rate=round(null_rate, 4),
                unique_rate=round(unique_rate, 4),
                sample_values=samples,
                issues=issues,
            )
        )

    duplicate_rate = _duplicate_row_rate(df)
    readiness = compute_readiness_score(columns, duplicate_rate, row_count)
    recommendations = _recommendations(columns, duplicate_rate, row_count, readiness)

    return DatasetProfile(
        source_path=source_path,
        row_count=row_count,
        column_count=len(df.columns),
        duplicate_row_rate=round(duplicate_rate, 4),
        overall_quality_score=readiness.total,
        readiness=readiness,
        columns=columns,
        recommendations=recommendations,
    )


def _duplicate_row_rate(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    return float(df.duplicated(keep="first").sum() / len(df))


def _recommendations(
    columns: list[ColumnProfile],
    duplicate_rate: float,
    row_count: int,
    readiness,
) -> list[str]:
    recs: list[str] = []

    recs.append(
        f"Data Readiness Score™: {readiness.total}/100 (Grade {readiness.grade}). "
        f"Weakest dimension: {_weakest_dimension(readiness)}."
    )

    if duplicate_rate > 0.01:
        recs.append(
            f"Deduplicate {duplicate_rate:.1%} duplicate rows before feeding internal AI tools."
        )

    text_numeric = [c.name for c in columns if "numbers_stored_as_text" in c.issues]
    if text_numeric:
        recs.append(
            f"Coerce numeric strings in {len(text_numeric)} column(s) for reliable analytics."
        )

    date_cols = [c.name for c in columns if "dates_stored_as_text" in c.issues]
    if date_cols:
        recs.append(f"Standardize date formats in {len(date_cols)} column(s) to ISO-8601.")

    sparse = [c.name for c in columns if c.null_rate > 0.8]
    if sparse:
        recs.append(f"Review or drop {len(sparse)} near-empty column(s) cluttering the schema.")

    messy_names = [c.name for c in columns if "non_snake_case_column_name" in c.issues]
    if messy_names:
        recs.append("Normalize column names to snake_case for agent and SQL compatibility.")

    if readiness.ai_readiness < 70:
        recs.append("AI-readiness is below threshold — run a full cleanse before RAG ingestion.")

    if row_count > 50_000:
        recs.append("Export cleansed data as Parquet for efficient retrieval-augmented generation.")

    if len(recs) == 1 and readiness.total >= 85:
        recs.append("Dataset is in good shape — run export to produce AI-ready artifacts.")

    return recs


def _weakest_dimension(readiness) -> str:
    scores = {
        "Completeness": readiness.completeness,
        "Consistency": readiness.consistency,
        "Duplication": readiness.duplication,
        "Standardization": readiness.standardization,
        "AI-Readiness": readiness.ai_readiness,
    }
    return min(scores, key=scores.get)
