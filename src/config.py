"""Project-wide paths and analysis-window constants.

All filesystem locations are resolved relative to the repository root so the
project can be moved to another machine without changing code.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
ORIGINAL_DATASET_DIR = PROJECT_ROOT / "dataset"

NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
ASSETS_DIR = PROJECT_ROOT / "assets"
TESTS_DIR = PROJECT_ROOT / "tests"

# Approved analysis windows (Phase 1 decisions). Do not change without asking.
HISTORICAL_YEAR_MIN = 1950
HISTORICAL_YEAR_MAX = 2024
MODERN_YEAR_MIN = 2011
MODERN_YEAR_MAX = 2024

# Pit-duration classification (seconds). Documented in DATA_DICTIONARY.md.
# Observed distribution is bimodal: typical service ~13–46s (95th pct), then a
# sparse 1–3 minute tail, then a separate cluster of 5–51 minute stops.
PIT_NORMAL_MAX_SECONDS = 60.0
PIT_INTERRUPTION_MIN_SECONDS = 180.0

# Clear label equivalences only. Original country values are preserved.
COUNTRY_NORMALIZATION = {
    "USA": "United States",
    "United States": "United States",
    "UK": "United Kingdom",
    "Korea": "South Korea",
}

CLEANED_CORE_TABLES = (
    "races_clean",
    "results_clean",
    "drivers_clean",
    "constructors_clean",
    "circuits_clean",
    "status_clean",
    "lap_times_clean",
    "pit_stops_clean",
)

CLEANED_SUPPORTING_TABLES = (
    "seasons_clean",
    "qualifying_clean",
)

# Mutually exclusive starting-grid bands (not nested).
# front_row 1–2; top_5 means grid 3–5; top_10 means grid 6–10.
GRID_GROUP_FRONT_ROW = (1, 2)
GRID_GROUP_TOP_5 = (3, 5)
GRID_GROUP_TOP_10 = (6, 10)
GRID_GROUP_MIDFIELD = (11, 15)
# back_of_grid: 16 and above

# First-pit-lap fraction of race length (only when race_lap_count is valid).
PIT_TIMING_EARLY_MAX = 1.0 / 3.0
PIT_TIMING_LATE_MIN = 2.0 / 3.0

ANALYSIS_READY_TABLES = (
    "grid_finish_analysis",
    "race_progression",
    "driver_race_summary",
    "pit_stop_analysis",
    "pit_strategy_summary",
    "circuit_strategy_summary",
    "driver_season_summary",
    "constructor_season_summary",
)

ERGAST_NA_VALUES = ["\\N"]

CORE_TABLES = (
    "races",
    "results",
    "drivers",
    "constructors",
    "circuits",
    "status",
    "lap_times",
    "pit_stops",
)

SUPPORTING_TABLES = (
    "seasons",
    "qualifying",
)

NON_CORE_TABLES = (
    "driver_standings",
    "constructor_standings",
    "constructor_results",
    "sprint_results",
)

ALL_TABLES = CORE_TABLES + SUPPORTING_TABLES + NON_CORE_TABLES
