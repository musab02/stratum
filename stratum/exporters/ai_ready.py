"""Export cleansed datasets for RAG, fine-tuning prep, and analytics."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from stratum.models import ExportFormat


def export_dataset(
    df: pd.DataFrame,
    output_dir: str | Path,
    stem: str,
    formats: list[ExportFormat] | None = None,
    rag_text_columns: list[str] | None = None,
    rag_chunk_size: int = 800,
) -> dict[str, str]:
    """Write cleansed data to disk in requested formats."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fmts = formats or [ExportFormat.PARQUET, ExportFormat.JSONL, ExportFormat.RAG_CHUNKS]
    paths: dict[str, str] = {}

    if ExportFormat.PARQUET in fmts:
        path = out_dir / f"{stem}.parquet"
        export_df = df.copy()
        for col in export_df.columns:
            if export_df[col].dtype == object:
                export_df[col] = export_df[col].astype(str).where(export_df[col].notna(), None)
        export_df.to_parquet(path, index=False)
        paths["parquet"] = str(path)

    if ExportFormat.JSONL in fmts:
        path = out_dir / f"{stem}.jsonl"
        df.to_json(path, orient="records", lines=True, date_format="iso")
        paths["jsonl"] = str(path)

    if ExportFormat.RAG_CHUNKS in fmts:
        path = out_dir / f"{stem}_rag_chunks.jsonl"
        _export_rag_chunks(df, path, rag_text_columns, rag_chunk_size)
        paths["rag_chunks"] = str(path)

    return paths


def _export_rag_chunks(
    df: pd.DataFrame,
    path: Path,
    text_columns: list[str] | None,
    chunk_size: int,
) -> None:
    """Flatten rows into text chunks suitable for vector indexing."""
    cols = text_columns or _pick_text_columns(df)
    records: list[dict] = []

    for idx, row in df.iterrows():
        parts = [f"{col}: {row[col]}" for col in cols if _present(row.get(col))]
        if not parts:
            continue
        text = " | ".join(parts)
        for i, start in enumerate(range(0, len(text), chunk_size)):
            chunk = text[start : start + chunk_size]
            records.append(
                {
                    "id": f"row_{idx}_chunk_{i}",
                    "source_row": int(idx) if isinstance(idx, int) else str(idx),
                    "text": chunk,
                    "metadata": {col: _serialize(row.get(col)) for col in cols},
                }
            )

    with path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _pick_text_columns(df: pd.DataFrame) -> list[str]:
    object_cols = [c for c in df.columns if df[c].dtype == object]
    return object_cols[:6] if object_cols else list(df.columns)[:6]


def _present(value) -> bool:
    if value is None:
        return False
    if isinstance(value, float) and pd.isna(value):
        return False
    return str(value).strip() != ""


def _serialize(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value)
