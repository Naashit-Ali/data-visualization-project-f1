"""Load immutable source CSVs from data/raw/.

Ergast encodes missing values as the literal string ``\\N``. That encoding is
handled here at load time so downstream code sees pandas NA. This is not a
cleaning step: original files are never modified.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, Optional

import pandas as pd

from src.config import (
    ALL_TABLES,
    ERGAST_NA_VALUES,
    ORIGINAL_DATASET_DIR,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
)


def raw_csv_path(table_name: str, data_dir: Optional[Path] = None) -> Path:
    """Return the path to a raw CSV such as ``races`` -> ``races.csv``."""
    directory = Path(data_dir) if data_dir is not None else RAW_DATA_DIR
    return directory / f"{table_name}.csv"


def load_raw_table(
    table_name: str,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Load one raw CSV, converting Ergast ``\\N`` sentinels to NA.

    Raises
    ------
    FileNotFoundError
        If the expected CSV is not present under ``data/raw/``.
    """
    path = raw_csv_path(table_name, data_dir=data_dir)
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset file not found: {path}")
    return pd.read_csv(path, na_values=ERGAST_NA_VALUES, keep_default_na=True)


def load_raw_tables(
    table_names: Optional[Iterable[str]] = None,
    data_dir: Optional[Path] = None,
) -> Dict[str, pd.DataFrame]:
    """Load multiple raw tables. Defaults to every CSV in the source dump."""
    names = tuple(table_names) if table_names is not None else ALL_TABLES
    return {name: load_raw_table(name, data_dir=data_dir) for name in names}


def list_raw_files(data_dir: Optional[Path] = None) -> list[Path]:
    """Return sorted CSV paths in the raw-data directory."""
    directory = Path(data_dir) if data_dir is not None else RAW_DATA_DIR
    return sorted(directory.glob("*.csv"))


def processed_csv_path(table_name: str, data_dir: Optional[Path] = None) -> Path:
    """Return the path to a processed CSV, accepting names with or without .csv."""
    directory = Path(data_dir) if data_dir is not None else PROCESSED_DATA_DIR
    filename = table_name if table_name.endswith(".csv") else f"{table_name}.csv"
    return directory / filename


def write_processed_table(
    df: pd.DataFrame,
    table_name: str,
    data_dir: Optional[Path] = None,
) -> Path:
    """Write a processed table. Never used for dataset/ or data/raw/."""
    directory = Path(data_dir) if data_dir is not None else PROCESSED_DATA_DIR
    forbidden = {RAW_DATA_DIR.resolve(), ORIGINAL_DATASET_DIR.resolve()}
    if directory.resolve() in forbidden:
        raise ValueError("Refusing to write processed output into a raw-data directory.")
    directory.mkdir(parents=True, exist_ok=True)
    path = processed_csv_path(table_name, data_dir=directory)
    df.to_csv(path, index=False)
    return path


def load_processed_table(
    table_name: str,
    data_dir: Optional[Path] = None,
) -> pd.DataFrame:
    """Load a previously written processed CSV."""
    path = processed_csv_path(table_name, data_dir=data_dir)
    if not path.exists():
        raise FileNotFoundError(f"Processed dataset file not found: {path}")
    return pd.read_csv(path)
