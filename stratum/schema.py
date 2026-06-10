"""Schema inference and normalization helpers."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import pandas as pd


_SNAKE_RE_1 = re.compile(r"[\s\-\.]+")
_SNAKE_RE_2 = re.compile(r"([a-z0-9])([A-Z])")


def to_snake_case(name: str) -> str:
    """Convert column names to snake_case for downstream AI tooling."""
    s = str(name).strip()
    s = _SNAKE_RE_2.sub(r"\1_\2", s)
    s = _SNAKE_RE_1.sub("_", s)
    s = re.sub(r"[^\w]", "", s, flags=re.UNICODE)
    return s.lower().strip("_")


def infer_column_type(series: pd.Series) -> str:
    """Infer a human-readable column type from sample values."""
    non_null = series.dropna()
    if non_null.empty:
        return "empty"

    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_numeric_dtype(series):
        if pd.api.types.is_integer_dtype(series):
            return "integer"
        return "float"

    as_str = non_null.astype(str).str.strip()
    if _looks_boolean(as_str):
        return "boolean"
    if _looks_datetime(as_str):
        return "datetime"
    if _looks_numeric(as_str):
        return "numeric_string"
    if non_null.map(lambda v: isinstance(v, (dict, list))).any():
        return "nested"
    return "string"


def _looks_boolean(values: pd.Series) -> bool:
    normalized = values.str.lower()
    allowed = {"true", "false", "yes", "no", "y", "n", "1", "0", "t", "f"}
    return normalized.isin(allowed).mean() >= 0.9


def _looks_datetime(values: pd.Series) -> bool:
    sample = values.head(200).astype(str).str.strip()
    # Short all-digit tokens are usually IDs, not dates.
    if sample.str.fullmatch(r"\d{1,6}").mean() >= 0.8:
        return False
    # Require common date separators or ISO-ish patterns before inferring datetime.
    if sample.str.contains(r"[-/T]|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)", case=False, regex=True).mean() < 0.5:
        return False
    parsed = pd.to_datetime(sample, errors="coerce", utc=True)
    return parsed.notna().mean() >= 0.8


def _looks_numeric(values: pd.Series) -> bool:
    sample = values.head(200)
    cleaned = sample.str.replace(r"[$,]", "", regex=True)
    coerced = pd.to_numeric(cleaned, errors="coerce")
    return coerced.notna().mean() >= 0.8


def coerce_value(value: Any, target_type: str) -> Any:
    """Best-effort coercion for cleansing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    if target_type == "boolean":
        s = str(value).strip().lower()
        if s in {"true", "yes", "y", "1", "t"}:
            return True
        if s in {"false", "no", "n", "0", "f"}:
            return False
        return value

    if target_type in {"integer", "float", "numeric_string"}:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value) if target_type == "integer" else float(value)
        cleaned = re.sub(r"[$,\s]", "", str(value))
        try:
            num = float(cleaned)
            return int(num) if target_type == "integer" and num.is_integer() else num
        except ValueError:
            return value

    if target_type == "datetime":
        try:
            ts = pd.to_datetime(value, utc=True, errors="coerce")
            if pd.isna(ts):
                return value
            return ts.isoformat()
        except (ValueError, TypeError):
            return value

    if target_type == "string" and not isinstance(value, str):
        return str(value)

    return value


def normalize_dataframe_columns(df: pd.DataFrame, snake_case: bool = True) -> pd.DataFrame:
    out = df.copy()
    if snake_case:
        out.columns = [to_snake_case(c) for c in out.columns]
    else:
        out.columns = [str(c).strip() for c in out.columns]
    return out
