"""Phase 3 cleaning and preparation.

Raw files under ``dataset/`` and ``data/raw/`` are never modified. Cleaning
adds documented types and flags, then writes processed tables to
``data/processed/``.

Rows are not dropped for being historically unusual. Analytical exclusions
are expressed as boolean flags.
"""

from __future__ import annotations

from typing import Dict, Optional

import pandas as pd

from src.config import (
    COUNTRY_NORMALIZATION,
    HISTORICAL_YEAR_MAX,
    HISTORICAL_YEAR_MIN,
    MODERN_YEAR_MAX,
    MODERN_YEAR_MIN,
    PIT_INTERRUPTION_MIN_SECONDS,
    PIT_NORMAL_MAX_SECONDS,
    PROCESSED_DATA_DIR,
)
from src.data.loader import load_raw_tables, write_processed_table

POSITION_TEXT_CATEGORY = {
    "R": "retired",
    "F": "did_not_qualify",
    "W": "withdrew",
    "N": "not_classified",
    "D": "disqualified",
    "E": "excluded",
}


def _year_window_flags(year: pd.Series) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "is_historical_window": year.between(HISTORICAL_YEAR_MIN, HISTORICAL_YEAR_MAX),
            "is_modern_strategy_window": year.between(MODERN_YEAR_MIN, MODERN_YEAR_MAX),
        }
    )


def _classified_finish_position(results: pd.DataFrame) -> pd.Series:
    """Classified finish from ``position``, with numeric positionText fallback.

    Two 2005 Australian GP rows have numeric positionText but missing position.
    ``positionOrder`` is never used as classified finish.
    """
    classified = pd.to_numeric(results["position"], errors="coerce")
    numeric_text = pd.to_numeric(results["positionText"], errors="coerce")
    return classified.fillna(numeric_text)


def _finish_status_category(position_text: pd.Series) -> pd.Series:
    numeric = position_text.str.fullmatch(r"\d+", na=False)
    category = position_text.map(POSITION_TEXT_CATEGORY)
    category = category.where(~numeric, "classified")
    return category.fillna("unknown")


def clean_circuits(circuits: pd.DataFrame) -> pd.DataFrame:
    out = circuits.copy()
    out["country_normalized"] = out["country"].map(
        lambda value: COUNTRY_NORMALIZATION.get(value, value)
    )
    return out


def clean_drivers(drivers: pd.DataFrame) -> pd.DataFrame:
    out = drivers.copy()
    out["dob"] = pd.to_datetime(out["dob"], errors="coerce")
    out["display_name"] = (
        out["forename"].fillna("").str.strip() + " " + out["surname"].fillna("").str.strip()
    ).str.strip()
    out["has_permanent_number"] = out["number"].notna()
    out["has_driver_code"] = out["code"].notna()
    return out


def clean_constructors(constructors: pd.DataFrame) -> pd.DataFrame:
    return constructors.copy()


def clean_status(status: pd.DataFrame) -> pd.DataFrame:
    return status.copy()


def clean_seasons(seasons: pd.DataFrame) -> pd.DataFrame:
    out = seasons.copy()
    out["is_historical_window"] = out["year"].between(HISTORICAL_YEAR_MIN, HISTORICAL_YEAR_MAX)
    out["is_modern_strategy_window"] = out["year"].between(MODERN_YEAR_MIN, MODERN_YEAR_MAX)
    return out


def clean_races(
    races: pd.DataFrame,
    circuits_clean: pd.DataFrame,
    lap_times: pd.DataFrame,
    pit_stops: pd.DataFrame,
) -> pd.DataFrame:
    out = races.copy()
    out["race_date"] = pd.to_datetime(out["date"], errors="coerce")
    out["race_year"] = out["year"].astype("int64")
    out["race_name"] = out["name"]
    circuit_cols = circuits_clean[
        ["circuitId", "name", "country", "country_normalized", "lat", "lng"]
    ].rename(
        columns={
            "name": "circuit_name",
            "lat": "latitude",
            "lng": "longitude",
        }
    )
    out = out.merge(circuit_cols, on="circuitId", how="left", validate="many_to_one")
    out = pd.concat([out, _year_window_flags(out["race_year"])], axis=1)

    races_with_laps = set(lap_times["raceId"].unique())
    races_with_pits = set(pit_stops["raceId"].unique())
    out["has_lap_times"] = out["raceId"].isin(races_with_laps)
    out["has_pit_stops"] = out["raceId"].isin(races_with_pits)
    # Coverage, not an error: 2021 Belgian GP has laps but no pits.
    out["has_lap_times_without_pit_stops"] = out["has_lap_times"] & ~out["has_pit_stops"]
    return out


def clean_results(results: pd.DataFrame, races_clean: pd.DataFrame) -> pd.DataFrame:
    out = results.copy()
    out["original_grid"] = out["grid"].astype("int64")

    classified = _classified_finish_position(out)
    out["classified_finish_position"] = classified.astype("Int64")
    out["finish_status_category"] = _finish_status_category(out["positionText"])
    out["is_classified_finish"] = out["classified_finish_position"].notna()
    out["is_dnf"] = out["finish_status_category"].eq("retired")
    out["is_dsq"] = out["finish_status_category"].isin(["disqualified", "excluded"])
    out["is_did_not_start"] = (out["laps"].eq(0)) & (~out["is_classified_finish"])
    out["has_finish_position"] = out["is_classified_finish"]
    out["has_fastest_lap"] = out["fastestLap"].notna()

    started = out["laps"].gt(0) | out["is_classified_finish"]
    grid_type = pd.Series("unknown", index=out.index)
    grid_type = grid_type.mask(out["original_grid"].gt(0), "normal_grid")
    grid_type = grid_type.mask(
        out["original_grid"].eq(0) & started,
        "pit_lane_or_zero_start",
    )
    grid_type = grid_type.mask(
        out["original_grid"].eq(0) & ~started,
        "non_starter_or_unclassified",
    )
    out["grid_start_type"] = grid_type

    pair_count = out.groupby(["raceId", "driverId"])["resultId"].transform("size")
    out["is_shared_drive"] = pair_count.gt(1)

    # RQ1 needs a real grid slot and a classified finish. Shared drives stay in
    # results_clean but are excluded here so analysis grain is one driver-race.
    out["is_valid_for_grid_finish_analysis"] = (
        out["is_classified_finish"]
        & out["original_grid"].ge(1)
        & ~out["is_shared_drive"]
    )

    race_meta = races_clean[
        [
            "raceId",
            "race_year",
            "race_name",
            "is_historical_window",
            "is_modern_strategy_window",
            "has_lap_times",
            "has_pit_stops",
        ]
    ].rename(
        columns={
            "has_lap_times": "race_has_lap_times",
            "has_pit_stops": "race_has_pit_stop_data",
        }
    )
    out = out.merge(race_meta, on="raceId", how="left", validate="many_to_one")
    return out


def clean_lap_times(lap_times: pd.DataFrame, races_clean: pd.DataFrame) -> pd.DataFrame:
    out = lap_times.copy()
    out["lap_time_seconds"] = out["milliseconds"] / 1000.0
    race_meta = races_clean[
        ["raceId", "race_year", "is_modern_strategy_window", "is_historical_window"]
    ]
    out = out.merge(race_meta, on="raceId", how="left", validate="many_to_one")
    return out


def classify_pit_duration(seconds: pd.Series) -> pd.DataFrame:
    """Duration flags. Long stops stay in the table; only duration analysis is gated."""
    category = pd.Series("unknown", index=seconds.index)
    category = category.mask(seconds.le(PIT_NORMAL_MAX_SECONDS), "normal_service")
    category = category.mask(
        seconds.gt(PIT_NORMAL_MAX_SECONDS) & seconds.le(PIT_INTERRUPTION_MIN_SECONDS),
        "unusually_long",
    )
    category = category.mask(seconds.gt(PIT_INTERRUPTION_MIN_SECONDS), "likely_race_interruption")
    is_abnormal = seconds.gt(PIT_NORMAL_MAX_SECONDS)
    is_valid = category.eq("normal_service")
    analysis_seconds = seconds.where(is_valid)
    return pd.DataFrame(
        {
            "pit_duration_seconds": seconds,
            "pit_duration_category": category,
            "is_abnormal_pit_duration": is_abnormal,
            "is_valid_for_pit_duration_analysis": is_valid,
            "analysis_pit_duration_seconds": analysis_seconds,
        }
    )


def clean_pit_stops(pit_stops: pd.DataFrame, races_clean: pd.DataFrame) -> pd.DataFrame:
    out = pit_stops.copy()
    seconds = out["milliseconds"] / 1000.0
    out = pd.concat([out, classify_pit_duration(seconds)], axis=1)

    # Count actual pit-stop rows. Do not use max(stop): 2024 Monaco numbers
    # (15, 42, 48, 51, 52, 57, 70) are not a reliable sequence.
    out = out.sort_values(
        ["raceId", "driverId", "lap", "stop", "milliseconds"],
        kind="mergesort",
    ).reset_index(drop=True)
    out["pit_stop_seq"] = out.groupby(["raceId", "driverId"]).cumcount() + 1
    out["pit_stop_count"] = out.groupby(["raceId", "driverId"])["pit_stop_seq"].transform("max")
    out["is_anomalous_stop_number"] = out["stop"].ne(out["pit_stop_seq"])

    race_meta = races_clean[
        ["raceId", "race_year", "race_name", "is_modern_strategy_window"]
    ]
    out = out.merge(race_meta, on="raceId", how="left", validate="many_to_one")
    return out


def clean_qualifying(qualifying: pd.DataFrame, races_clean: pd.DataFrame) -> pd.DataFrame:
    """Keep qualifying as context. Starting position remains results.grid."""
    out = qualifying.copy()
    out["has_q1"] = out["q1"].notna()
    out["has_q2"] = out["q2"].notna()
    out["has_q3"] = out["q3"].notna()
    race_meta = races_clean[["raceId", "race_year", "is_modern_strategy_window"]]
    out = out.merge(race_meta, on="raceId", how="left", validate="many_to_one")
    return out


def build_grid_finish_analysis(results_clean: pd.DataFrame) -> pd.DataFrame:
    """Analysis-safe RQ1 table. Grain: one classified driver-race with grid >= 1."""
    columns = [
        "resultId",
        "raceId",
        "driverId",
        "constructorId",
        "race_year",
        "race_name",
        "original_grid",
        "classified_finish_position",
        "points",
        "statusId",
        "finish_status_category",
        "grid_start_type",
        "is_historical_window",
        "is_modern_strategy_window",
    ]
    out = results_clean.loc[results_clean["is_valid_for_grid_finish_analysis"], columns].copy()
    duplicated = out.duplicated(["raceId", "driverId"]).sum()
    if duplicated:
        raise ValueError(
            f"grid_finish_analysis grain broken: {duplicated} duplicate (raceId, driverId) rows."
        )
    return out.reset_index(drop=True)


def clean_raw_tables(tables: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, pd.DataFrame]:
    """Clean all core/supporting tables. Does not write files."""
    source = tables if tables is not None else load_raw_tables()

    circuits_clean = clean_circuits(source["circuits"])
    drivers_clean = clean_drivers(source["drivers"])
    constructors_clean = clean_constructors(source["constructors"])
    status_clean = clean_status(source["status"])
    seasons_clean = clean_seasons(source["seasons"])
    races_clean = clean_races(
        source["races"],
        circuits_clean,
        source["lap_times"],
        source["pit_stops"],
    )
    results_clean = clean_results(source["results"], races_clean)
    lap_times_clean = clean_lap_times(source["lap_times"], races_clean)
    pit_stops_clean = clean_pit_stops(source["pit_stops"], races_clean)
    qualifying_clean = clean_qualifying(source["qualifying"], races_clean)
    grid_finish_analysis = build_grid_finish_analysis(results_clean)

    return {
        "circuits_clean": circuits_clean,
        "drivers_clean": drivers_clean,
        "constructors_clean": constructors_clean,
        "status_clean": status_clean,
        "seasons_clean": seasons_clean,
        "races_clean": races_clean,
        "results_clean": results_clean,
        "lap_times_clean": lap_times_clean,
        "pit_stops_clean": pit_stops_clean,
        "qualifying_clean": qualifying_clean,
        "grid_finish_analysis": grid_finish_analysis,
    }


def write_cleaned_tables(
    cleaned: Dict[str, pd.DataFrame],
    output_dir=None,
) -> Dict[str, str]:
    directory = PROCESSED_DATA_DIR if output_dir is None else output_dir
    written = {}
    for name, df in cleaned.items():
        path = write_processed_table(df, name, data_dir=directory)
        written[name] = str(path)
    return written


def run_cleaning_pipeline(tables: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, pd.DataFrame]:
    """Clean, write processed CSVs, and return the in-memory tables."""
    cleaned = clean_raw_tables(tables)
    write_cleaned_tables(cleaned)
    return cleaned
