"""Load tabular datasets from common file formats."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SUPPORTED = {".csv", ".json", ".jsonl", ".parquet", ".tsv"}


def supported_extensions() -> set[str]:
    return set(SUPPORTED)


def load_dataset(path: str | Path) -> pd.DataFrame:
    """Load a dataset from disk into a DataFrame."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Dataset not found: {p}")

    suffix = p.suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError(
            f"Unsupported format '{suffix}'. Supported: {', '.join(sorted(SUPPORTED))}"
        )

    if suffix == ".csv":
        return pd.read_csv(p, dtype=str, keep_default_na=True, low_memory=False)
    if suffix == ".tsv":
        return pd.read_csv(p, sep="\t", dtype=str, keep_default_na=True, low_memory=False)
    if suffix == ".json":
        return pd.read_json(p, dtype=str)
    if suffix == ".jsonl":
        return pd.read_json(p, lines=True, dtype=str)
    if suffix == ".parquet":
        return pd.read_parquet(p)

    raise ValueError(f"Unsupported format: {suffix}")
