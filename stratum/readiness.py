"""Data Readiness Score™ — proprietary 5-dimension scoring framework."""

from __future__ import annotations

from stratum.models import ColumnProfile, DataReadinessScore, ReadinessDimension


DIMENSION_WEIGHTS = {
    "completeness": 0.25,
    "consistency": 0.20,
    "duplication": 0.20,
    "standardization": 0.20,
    "ai_readiness": 0.15,
}


def compute_readiness_score(
    columns: list[ColumnProfile],
    duplicate_rate: float,
    row_count: int,
) -> DataReadinessScore:
    """Score dataset readiness for internal AI tools (0–100)."""
    if not columns or row_count == 0:
        return DataReadinessScore(
            total=0.0,
            completeness=0.0,
            consistency=0.0,
            duplication=0.0,
            standardization=0.0,
            ai_readiness=0.0,
            dimensions=[],
            grade="F",
        )

    completeness = _score_completeness(columns)
    consistency = _score_consistency(columns)
    duplication = max(0.0, 100.0 - duplicate_rate * 100.0)
    standardization = _score_standardization(columns)
    ai_readiness = _score_ai_readiness(columns, duplicate_rate, row_count)

    dimensions = [
        ReadinessDimension(
            name="completeness",
            label="Completeness",
            score=round(completeness, 1),
            weight=DIMENSION_WEIGHTS["completeness"],
            summary="Measures null density and sparse columns across the schema.",
        ),
        ReadinessDimension(
            name="consistency",
            label="Consistency",
            score=round(consistency, 1),
            weight=DIMENSION_WEIGHTS["consistency"],
            summary="Detects type mismatches — numbers as text, dates as strings, mixed booleans.",
        ),
        ReadinessDimension(
            name="duplication",
            label="Duplication",
            score=round(duplication, 1),
            weight=DIMENSION_WEIGHTS["duplication"],
            summary="Penalizes duplicate rows that pollute retrieval and analytics.",
        ),
        ReadinessDimension(
            name="standardization",
            label="Standardization",
            score=round(standardization, 1),
            weight=DIMENSION_WEIGHTS["standardization"],
            summary="Evaluates column naming, whitespace, and schema conventions.",
        ),
        ReadinessDimension(
            name="ai_readiness",
            label="AI-Readiness",
            score=round(ai_readiness, 1),
            weight=DIMENSION_WEIGHTS["ai_readiness"],
            summary="Composite signal for RAG/copilot ingestion viability.",
        ),
    ]

    total = sum(d.score * d.weight for d in dimensions)
    return DataReadinessScore(
        total=round(total, 1),
        completeness=round(completeness, 1),
        consistency=round(consistency, 1),
        duplication=round(duplication, 1),
        standardization=round(standardization, 1),
        ai_readiness=round(ai_readiness, 1),
        dimensions=dimensions,
        grade=_grade(total),
    )


def _score_completeness(columns: list[ColumnProfile]) -> float:
    if not columns:
        return 0.0
    avg_null = sum(c.null_rate for c in columns) / len(columns)
    sparse_penalty = sum(1 for c in columns if c.null_rate > 0.8) * 5
    return max(0.0, min(100.0, (1.0 - avg_null) * 100.0 - sparse_penalty))


def _score_consistency(columns: list[ColumnProfile]) -> float:
    if not columns:
        return 0.0
    issue_types = {
        "numbers_stored_as_text",
        "dates_stored_as_text",
        "numeric_with_nulls",
    }
    penalty = sum(
        12 for c in columns for issue in c.issues if issue in issue_types
    )
    return max(0.0, min(100.0, 100.0 - penalty))


def _score_standardization(columns: list[ColumnProfile]) -> float:
    if not columns:
        return 0.0
    penalty = 0
    for col in columns:
        if "non_snake_case_column_name" in col.issues:
            penalty += 8
        if "whitespace_in_column_name" in col.issues:
            penalty += 6
    return max(0.0, min(100.0, 100.0 - penalty))


def _score_ai_readiness(
    columns: list[ColumnProfile],
    duplicate_rate: float,
    row_count: int,
) -> float:
    if not columns or row_count == 0:
        return 0.0
    score = 100.0
    if duplicate_rate > 0.05:
        score -= min(40.0, duplicate_rate * 100)
    text_cols = sum(1 for c in columns if c.inferred_type == "string")
    if text_cols == 0:
        score -= 25.0
    critical = sum(
        1
        for c in columns
        if c.null_rate > 0.5 or "numbers_stored_as_text" in c.issues
    )
    score -= critical * 8
    if row_count < 10:
        score -= 15.0
    return max(0.0, min(100.0, score))


def _grade(total: float) -> str:
    if total >= 90:
        return "A"
    if total >= 80:
        return "B"
    if total >= 70:
        return "C"
    if total >= 60:
        return "D"
    return "F"
