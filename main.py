"""Formula 1 Race Strategy Explorer entry point.

Current status: Phase 7 — Dashboard architecture and implementation.
"""

from __future__ import annotations

from src.config import (
    HISTORICAL_YEAR_MAX,
    HISTORICAL_YEAR_MIN,
    MODERN_YEAR_MAX,
    MODERN_YEAR_MIN,
    PROCESSED_DATA_DIR,
    PROJECT_ROOT,
    RAW_DATA_DIR,
)
from src.data.cleaning import run_cleaning_pipeline
from src.data.loader import list_raw_files, load_raw_tables
from src.data.transformation import run_feature_engineering_pipeline
from src.data.validation import (
    format_validation_report,
    has_integrity_failures,
    missing_raw_files,
    validate_all,
)


PHASE_STATUS = "Phase 7 — Dashboard architecture and implementation"


def main() -> None:
    print("Formula 1 Race Strategy Explorer")
    print(f"Status: {PHASE_STATUS}")
    print(f"Project root: {PROJECT_ROOT}")
    print(
        "Historical window: "
        f"{HISTORICAL_YEAR_MIN}–{HISTORICAL_YEAR_MAX} (RQ1, RQ5)"
    )
    print(
        "Modern strategy window: "
        f"{MODERN_YEAR_MIN}–{MODERN_YEAR_MAX} (RQ2, RQ3, RQ4)"
    )
    print(f"Raw data directory: {RAW_DATA_DIR}")

    missing = missing_raw_files()
    if missing:
        print("Missing raw files:")
        for name in missing:
            print(f"  - {name}.csv")
        raise SystemExit(1)

    files = list_raw_files()
    print(f"Raw CSV files found: {len(files)}")

    tables = load_raw_tables()
    report = validate_all(tables)
    print()
    print(format_validation_report(report))
    if has_integrity_failures(report):
        print("\nIntegrity failures detected. Processed files were not written.")
        raise SystemExit(1)

    cleaned = run_cleaning_pipeline(tables)
    print("\nCleaned tables:")
    for name, df in cleaned.items():
        print(f"  {name:24s} {len(df):7,} rows × {df.shape[1]} cols")

    analytical = run_feature_engineering_pipeline(cleaned)
    print(f"\nAnalytical tables written to {PROCESSED_DATA_DIR}:")
    for name, df in analytical.items():
        print(f"  {name:24s} {len(df):7,} rows × {df.shape[1]} cols")
    print("\nRaw and *_clean source tables were not used as analysis outputs.")
    print("Dashboard: panel serve dashboard.py --show")
    print("Next step: Phase 8, after approval.")


if __name__ == "__main__":
    main()
