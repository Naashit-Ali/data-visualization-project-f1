"""Tests for raw-data presence and loading.

Row counts below come from the Phase 1 inspection of the Kaggle/Ergast dump.
"""

from __future__ import annotations

from src.config import ALL_TABLES, ORIGINAL_DATASET_DIR, RAW_DATA_DIR
from src.data.loader import load_raw_table, raw_csv_path
from src.data.validation import EXPECTED_COLUMNS, assert_raw_files_present, missing_raw_files

EXPECTED_ROW_COUNTS = {
    "circuits": 77,
    "constructor_results": 12625,
    "constructor_standings": 13391,
    "constructors": 212,
    "driver_standings": 34863,
    "drivers": 861,
    "lap_times": 589081,
    "pit_stops": 11371,
    "qualifying": 10494,
    "races": 1125,
    "results": 26759,
    "seasons": 75,
    "sprint_results": 360,
    "status": 139,
}


def test_all_raw_files_are_present():
    assert missing_raw_files() == []
    assert_raw_files_present()


def test_original_dataset_folder_still_exists():
    for table in ALL_TABLES:
        original = ORIGINAL_DATASET_DIR / f"{table}.csv"
        copied = raw_csv_path(table)
        assert original.exists(), f"Original file missing: {original}"
        assert copied.exists(), f"Raw copy missing: {copied}"
        assert original.stat().st_size == copied.stat().st_size


def test_core_and_supporting_tables_load_with_expected_columns():
    for table, columns in EXPECTED_COLUMNS.items():
        df = load_raw_table(table)
        assert tuple(df.columns) == columns
        assert len(df) == EXPECTED_ROW_COUNTS[table]


def test_ergast_null_sentinel_is_converted_on_load():
    results = load_raw_table("results")
    assert results["position"].isna().sum() == 10953


def test_processed_directory_exists():
    processed = RAW_DATA_DIR.parent / "processed"
    assert processed.is_dir()
