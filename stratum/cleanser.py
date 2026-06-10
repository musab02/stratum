"""Deterministic cleansing transforms for legacy tabular data."""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from stratum.models import CleansingOptions
from stratum.schema import coerce_value, infer_column_type, normalize_dataframe_columns


def cleanse_dataframe(df: pd.DataFrame, options: CleansingOptions | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Apply cleansing pipeline and return transformed frame + list of fixes."""
    opts = options or CleansingOptions()
    out = df.copy()
    fixes: list[str] = []

    if opts.rename_columns_snake_case:
        before = list(out.columns)
        out = normalize_dataframe_columns(out, snake_case=True)
        if list(out.columns) != [str(c).strip() for c in before]:
            fixes.append("normalized_column_names_to_snake_case")

    if opts.normalize_whitespace:
        out, whitespace_fixes = _normalize_whitespace(out)
        fixes.extend(whitespace_fixes)

    if opts.drop_empty_columns:
        empty_cols = [c for c in out.columns if out[c].isna().all()]
        if empty_cols:
            out = out.drop(columns=empty_cols)
            fixes.append(f"dropped_{len(empty_cols)}_empty_columns")

    type_map = {col: infer_column_type(out[col]) for col in out.columns}

    if opts.coerce_numeric_strings or opts.standardize_dates:
        out, coercion_fixes = _coerce_types(out, type_map, opts)
        fixes.extend(coercion_fixes)

    if opts.fill_nulls_strategy != "none":
        out, fill_fixes = _fill_nulls(out, opts.fill_nulls_strategy)
        fixes.extend(fill_fixes)

    if opts.dedupe and not out.empty:
        before = len(out)
        out = out.drop_duplicates(keep="first")
        removed = before - len(out)
        if removed:
            fixes.append(f"removed_{removed}_duplicate_rows")

    return out, fixes


def _normalize_whitespace(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    fixes: list[str] = []
    out = df.copy()
    changed = False

    for col in out.columns:
        if out[col].dtype == object:
            stripped = out[col].apply(_strip_cell)
            if not stripped.equals(out[col]):
                out[col] = stripped
                changed = True

    if changed:
        fixes.append("trimmed_whitespace_in_text_fields")
    return out, fixes


def _strip_cell(value: Any) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return value
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip()
    return value


def _coerce_types(
    df: pd.DataFrame,
    type_map: dict[str, str],
    opts: CleansingOptions,
) -> tuple[pd.DataFrame, list[str]]:
    out = df.copy()
    fixes: list[str] = []

    for col, inferred in type_map.items():
        if col not in out.columns:
            continue

        target = inferred
        if inferred == "numeric_string" and opts.coerce_numeric_strings:
            target = "float"
        elif inferred == "datetime" and opts.standardize_dates:
            target = "datetime"
        elif inferred == "boolean":
            target = "boolean"
        else:
            continue

        if target == "float":
            cleaned = out[col].astype(str).str.replace(r"[$,\s]", "", regex=True)
            coerced = pd.to_numeric(cleaned, errors="coerce")
        elif target == "integer":
            cleaned = out[col].astype(str).str.replace(r"[$,\s]", "", regex=True)
            coerced = pd.to_numeric(cleaned, errors="coerce").astype("Int64")
        elif target == "datetime":
            ts = pd.to_datetime(out[col], errors="coerce", utc=True)
            coerced = ts.apply(lambda x: x.isoformat() if pd.notna(x) else None)
        else:
            coerced = out[col].apply(lambda v: coerce_value(v, target))

        if not coerced.equals(out[col]):
            out[col] = coerced
            fixes.append(f"coerced_{col}_to_{target}")

    return out, fixes


def _fill_nulls(df: pd.DataFrame, strategy: str) -> tuple[pd.DataFrame, list[str]]:
    out = df.copy()
    if strategy == "empty_string":
        for col in out.columns:
            if out[col].dtype == object:
                out[col] = out[col].fillna("")
        return out, ["filled_nulls_with_empty_string"]

    if strategy == "mode":
        for col in out.columns:
            mode = out[col].mode(dropna=True)
            if not mode.empty:
                out[col] = out[col].fillna(mode.iloc[0])
        return out, ["filled_nulls_with_column_mode"]

    return out, []
