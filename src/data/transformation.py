"""Phase 4 feature engineering and analytical tables.

Reads cleaned tables (in memory or from ``data/processed/*_clean.csv``) and
writes separate analytical files. Cleaned CSVs are never overwritten except
``grid_finish_analysis.csv``, which is an analysis table rather than a clean
source table.
"""

from __future__ import annotations

from typing import Dict, Optional, Sequence

import pandas as pd

from src.config import (
    GRID_GROUP_FRONT_ROW,
    GRID_GROUP_MIDFIELD,
    GRID_GROUP_TOP_10,
    GRID_GROUP_TOP_5,
    MODERN_YEAR_MAX,
    MODERN_YEAR_MIN,
    PIT_TIMING_EARLY_MAX,
    PIT_TIMING_LATE_MIN,
    PROCESSED_DATA_DIR,
)
from src.data.loader import load_processed_table, write_processed_table

CLEAN_INPUT_TABLES = (
    "races_clean",
    "results_clean",
    "drivers_clean",
    "constructors_clean",
    "circuits_clean",
    "status_clean",
    "lap_times_clean",
    "pit_stops_clean",
)


def _assert_unique(df: pd.DataFrame, keys: Sequence[str], name: str) -> None:
    n = int(df.duplicated(list(keys)).sum())
    if n:
        raise ValueError(f"{name}: expected unique {list(keys)}, found {n} extra rows.")


def _assert_row_count(df: pd.DataFrame, expected: int, name: str) -> None:
    if len(df) != expected:
        raise ValueError(f"{name}: expected {expected} rows after merge, got {len(df)}.")


def era_from_year(year: pd.Series) -> pd.Series:
    """Calendar decade label such as ``2010s``. Not an interpretive F1-regulation era."""
    decade = (pd.to_numeric(year, errors="coerce") // 10 * 10).astype("Int64")
    return decade.astype(str) + "s"


def grid_group(grid: pd.Series) -> pd.Series:
    """Disjoint starting-grid bands. Numeric ``grid`` is left unchanged."""
    low_front, high_front = GRID_GROUP_FRONT_ROW
    low_top5, high_top5 = GRID_GROUP_TOP_5
    low_top10, high_top10 = GRID_GROUP_TOP_10
    low_mid, high_mid = GRID_GROUP_MIDFIELD
    out = pd.Series(pd.NA, index=grid.index, dtype="object")
    out = out.mask(grid.between(low_front, high_front), "front_row")
    out = out.mask(grid.between(low_top5, high_top5), "top_5")
    out = out.mask(grid.between(low_top10, high_top10), "top_10")
    out = out.mask(grid.between(low_mid, high_mid), "midfield")
    out = out.mask(grid >= 16, "back_of_grid")
    return out


def finish_group(position: pd.Series) -> pd.Series:
    """Position-based finish bands. Avoids era-dependent points thresholds."""
    out = pd.Series(pd.NA, index=position.index, dtype="object")
    out = out.mask(position.eq(1), "P1")
    out = out.mask(position.eq(2), "P2")
    out = out.mask(position.eq(3), "P3")
    out = out.mask(position.between(4, 10), "P4-P10")
    out = out.mask(position >= 11, "P11+")
    return out


def pit_count_category(count: pd.Series) -> pd.Series:
    out = pd.Series("four_plus_stop", index=count.index, dtype="object")
    out = out.mask(count.eq(0), "no_stop")
    out = out.mask(count.eq(1), "one_stop")
    out = out.mask(count.eq(2), "two_stop")
    out = out.mask(count.eq(3), "three_stop")
    out = out.mask(count.isna(), pd.NA)
    return out


def first_pit_timing_band(fraction: pd.Series, pit_count: pd.Series) -> pd.Series:
    """early < 1/3, middle 1/3–2/3, late ≥ 2/3 of recorded race length."""
    out = pd.Series(pd.NA, index=fraction.index, dtype="object")
    out = out.mask(pit_count.eq(0), "no_stop")
    valid = pit_count.gt(0) & fraction.notna()
    out = out.mask(valid & (fraction < PIT_TIMING_EARLY_MAX), "early")
    out = out.mask(
        valid & fraction.ge(PIT_TIMING_EARLY_MAX) & fraction.lt(PIT_TIMING_LATE_MIN),
        "middle",
    )
    out = out.mask(valid & fraction.ge(PIT_TIMING_LATE_MIN), "late")
    return out


def load_cleaned_tables(
    tables: Optional[Dict[str, pd.DataFrame]] = None,
) -> Dict[str, pd.DataFrame]:
    if tables is not None:
        return tables
    return {name: load_processed_table(name) for name in CLEAN_INPUT_TABLES}


def _lookup_frames(cleaned: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    drivers = cleaned["drivers_clean"][["driverId", "display_name"]].rename(
        columns={"display_name": "driver_name"}
    )
    constructors = cleaned["constructors_clean"][["constructorId", "name"]].rename(
        columns={"name": "constructor_name"}
    )
    status = cleaned["status_clean"][["statusId", "status"]].rename(
        columns={"status": "status_label"}
    )
    races = cleaned["races_clean"][
        [
            "raceId",
            "race_year",
            "race_name",
            "circuitId",
            "circuit_name",
            "country",
            "country_normalized",
            "latitude",
            "longitude",
            "is_modern_strategy_window",
            "is_historical_window",
            "has_lap_times",
            "has_pit_stops",
        ]
    ]
    return {
        "drivers": drivers,
        "constructors": constructors,
        "status": status,
        "races": races,
    }


def enrich_grid_finish_analysis(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """RQ1 table. Grain: one classified driver-race with grid >= 1.

    Rebuilt from ``results_clean`` so the file can be regenerated without
    depending on a previously enriched ``grid_finish_analysis.csv``.
    """
    lookups = _lookup_frames(cleaned)
    base_cols = [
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
    out = cleaned["results_clean"].loc[
        cleaned["results_clean"]["is_valid_for_grid_finish_analysis"],
        base_cols,
    ].copy()
    n_in = len(out)
    out = out.merge(
        lookups["drivers"], on="driverId", how="left", validate="many_to_one"
    )
    out = out.merge(
        lookups["constructors"], on="constructorId", how="left", validate="many_to_one"
    )
    race_cols = lookups["races"][
        ["raceId", "circuitId", "circuit_name", "country_normalized", "latitude", "longitude"]
    ]
    out = out.merge(race_cols, on="raceId", how="left", validate="many_to_one")
    _assert_row_count(out, n_in, "grid_finish_analysis after lookup merges")
    _assert_unique(out, ["raceId", "driverId"], "grid_finish_analysis")

    grid = pd.to_numeric(out["original_grid"], errors="coerce")
    finish = pd.to_numeric(out["classified_finish_position"], errors="coerce")
    out["position_change"] = grid - finish
    out["gained_positions"] = out["position_change"] > 0
    out["lost_positions"] = out["position_change"] < 0
    out["unchanged_position"] = out["position_change"] == 0
    out["grid_group"] = grid_group(grid)
    out["finish_group"] = finish_group(finish)
    out["era"] = era_from_year(out["race_year"])
    return out


def _modern_result_keys(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per modern driver-race. Shared drives do not exist in 2011–2024."""
    results = cleaned["results_clean"]
    modern = results[results["is_modern_strategy_window"]].copy()
    _assert_unique(modern, ["raceId", "driverId"], "modern results_clean")
    lookups = _lookup_frames(cleaned)
    n = len(modern)
    modern = modern.merge(lookups["drivers"], on="driverId", how="left", validate="many_to_one")
    modern = modern.merge(
        lookups["constructors"], on="constructorId", how="left", validate="many_to_one"
    )
    modern = modern.merge(lookups["status"], on="statusId", how="left", validate="many_to_one")
    race_extra = cleaned["races_clean"][
        ["raceId", "circuitId", "circuit_name", "country_normalized", "latitude", "longitude"]
    ]
    modern = modern.merge(race_extra, on="raceId", how="left", validate="many_to_one")
    _assert_row_count(modern, n, "modern result keys after lookup merges")
    modern["era"] = era_from_year(modern["race_year"])
    modern["is_non_finish"] = ~modern["is_classified_finish"]
    return modern


def build_race_progression(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """RQ2 lap trajectories. Grain: one driver × lap × race, 2011–2024."""
    laps = cleaned["lap_times_clean"]
    modern_laps = laps[laps["is_modern_strategy_window"]].copy()
    n_in = len(modern_laps)
    _assert_unique(modern_laps, ["raceId", "driverId", "lap"], "race_progression source laps")

    keys = _modern_result_keys(cleaned)[
        [
            "raceId",
            "driverId",
            "constructorId",
            "driver_name",
            "constructor_name",
            "original_grid",
            "classified_finish_position",
            "status_label",
            "finish_status_category",
            "is_classified_finish",
            "is_dnf",
            "is_dsq",
            "is_did_not_start",
            "grid_start_type",
            "circuitId",
            "circuit_name",
            "race_name",
        ]
    ]
    out = modern_laps.merge(keys, on=["raceId", "driverId"], how="left", validate="many_to_one")
    _assert_row_count(out, n_in, "race_progression after result join")
    _assert_unique(out, ["raceId", "driverId", "lap"], "race_progression")

    out["grid"] = out["original_grid"]
    out["position_change_from_grid"] = out["grid"] - out["position"]
    out["era"] = era_from_year(out["race_year"])
    columns = [
        "raceId",
        "race_year",
        "race_name",
        "circuitId",
        "circuit_name",
        "driverId",
        "driver_name",
        "constructorId",
        "constructor_name",
        "lap",
        "position",
        "time",
        "milliseconds",
        "lap_time_seconds",
        "grid",
        "grid_start_type",
        "classified_finish_position",
        "status_label",
        "finish_status_category",
        "is_classified_finish",
        "position_change_from_grid",
        "era",
        "is_modern_strategy_window",
    ]
    return out[columns]


def _lap_trajectory_metrics(progression: pd.DataFrame) -> pd.DataFrame:
    ordered = progression.sort_values(["raceId", "driverId", "lap"], kind="mergesort")
    grouped = ordered.groupby(["raceId", "driverId"], sort=False)
    metrics = grouped.agg(
        n_laps_recorded=("lap", "size"),
        first_recorded_lap=("lap", "first"),
        last_recorded_lap=("lap", "last"),
        first_lap_position=("position", "first"),
        last_recorded_lap_position=("position", "last"),
        average_position=("position", "mean"),
        median_position=("position", "median"),
        position_std=("position", "std"),
        max_position_change_from_grid=("position_change_from_grid", "max"),
        min_position_change_from_grid=("position_change_from_grid", "min"),
    ).reset_index()
    metrics["max_position_gained"] = metrics["max_position_change_from_grid"].clip(lower=0)
    metrics["max_position_lost"] = (-metrics["min_position_change_from_grid"]).clip(lower=0)
    return metrics


def _race_lap_counts(progression: pd.DataFrame) -> pd.Series:
    return progression.groupby("raceId")["lap"].max().rename("race_lap_count")


def build_pit_stop_analysis(
    cleaned: Dict[str, pd.DataFrame],
    progression: pd.DataFrame,
) -> pd.DataFrame:
    """RQ3 pit-stop records. Grain: one pit stop. Modern window only."""
    pits = cleaned["pit_stops_clean"].copy()
    n_in = len(pits)
    _assert_unique(pits, ["raceId", "driverId", "stop"], "pit_stop_analysis source")

    keys = _modern_result_keys(cleaned)[
        [
            "raceId",
            "driverId",
            "constructorId",
            "driver_name",
            "constructor_name",
            "original_grid",
            "classified_finish_position",
            "status_label",
            "finish_status_category",
            "is_classified_finish",
            "is_dnf",
            "grid_start_type",
            "circuitId",
            "circuit_name",
        ]
    ]
    out = pits.merge(keys, on=["raceId", "driverId"], how="left", validate="many_to_one")
    _assert_row_count(out, n_in, "pit_stop_analysis after result join")

    race_laps = _race_lap_counts(progression)
    out = out.merge(race_laps, on="raceId", how="left", validate="many_to_one")
    _assert_row_count(out, n_in, "pit_stop_analysis after race_lap_count join")
    valid_length = out["race_lap_count"].gt(0)
    out["pit_lap_fraction"] = (out["lap"] / out["race_lap_count"]).where(valid_length)

    lap_pos = progression[["raceId", "driverId", "lap", "position"]].copy()
    _assert_unique(lap_pos, ["raceId", "driverId", "lap"], "lap positions for pit match")

    at_pit = lap_pos.rename(columns={"position": "position_at_pit"})
    out = out.merge(
        at_pit,
        on=["raceId", "driverId", "lap"],
        how="left",
        validate="many_to_one",
    )
    _assert_row_count(out, n_in, "pit_stop_analysis after position_at_pit join")

    before = lap_pos.rename(columns={"lap": "lap_before", "position": "position_before_pit"})
    out["lap_before"] = out["lap"] - 1
    out = out.merge(
        before,
        on=["raceId", "driverId", "lap_before"],
        how="left",
        validate="many_to_one",
    )
    _assert_row_count(out, n_in, "pit_stop_analysis after position_before_pit join")

    after = lap_pos.rename(columns={"lap": "lap_after", "position": "position_after_pit"})
    out["lap_after"] = out["lap"] + 1
    out = out.merge(
        after,
        on=["raceId", "driverId", "lap_after"],
        how="left",
        validate="many_to_one",
    )
    _assert_row_count(out, n_in, "pit_stop_analysis after position_after_pit join")

    # Positive = gained places (position number fell) from the lap before to the lap after.
    out["position_change_around_pit"] = (
        out["position_before_pit"] - out["position_after_pit"]
    )
    out["grid"] = out["original_grid"]
    out["era"] = era_from_year(out["race_year"])
    return out.drop(columns=["lap_before", "lap_after"])


def build_pit_strategy_summary(
    pit_stop_analysis: pd.DataFrame,
    modern_results: pd.DataFrame,
    race_lap_counts: pd.Series,
) -> pd.DataFrame:
    """RQ3 driver-race pit profile. Grain: one modern driver × race."""
    pit_agg = pit_stop_analysis.groupby(["raceId", "driverId"], sort=False).agg(
        pit_stop_count=("stop", "size"),
        first_pit_lap=("lap", "min"),
        last_pit_lap=("lap", "max"),
        average_pit_lap=("lap", "mean"),
        median_pit_lap=("lap", "median"),
        total_normal_service_time=("analysis_pit_duration_seconds", "sum"),
        n_normal_service_stops=("is_valid_for_pit_duration_analysis", "sum"),
        n_abnormal_duration_stops=("is_abnormal_pit_duration", "sum"),
        pit_stop_laps=("lap", lambda s: ",".join(str(int(v)) for v in s)),
        avg_position_change_around_pit=("position_change_around_pit", "mean"),
        n_pits_with_before_after=("position_change_around_pit", "count"),
    ).reset_index()
    # sum() on all-NA analysis duration yields 0; restore NA when no normal-service stops.
    pit_agg["total_normal_service_time"] = pit_agg["total_normal_service_time"].where(
        pit_agg["n_normal_service_stops"] > 0
    )

    n = len(modern_results)
    out = modern_results.merge(
        pit_agg, on=["raceId", "driverId"], how="left", validate="one_to_one"
    )
    _assert_row_count(out, n, "pit_strategy_summary after pit aggregate join")
    out["pit_stop_count"] = out["pit_stop_count"].fillna(0).astype(int)
    out["n_normal_service_stops"] = out["n_normal_service_stops"].fillna(0).astype(int)
    out["n_abnormal_duration_stops"] = out["n_abnormal_duration_stops"].fillna(0).astype(int)
    out = out.merge(race_lap_counts, on="raceId", how="left", validate="many_to_one")
    _assert_row_count(out, n, "pit_strategy_summary after race_lap_count join")
    out["first_pit_lap_fraction"] = (out["first_pit_lap"] / out["race_lap_count"]).where(
        out["race_lap_count"].gt(0) & out["first_pit_lap"].notna()
    )
    out["pit_count_category"] = pit_count_category(out["pit_stop_count"])
    out["first_pit_timing_band"] = first_pit_timing_band(
        out["first_pit_lap_fraction"], out["pit_stop_count"]
    )
    out["position_change"] = out["original_grid"] - out["classified_finish_position"]
    keep = [
        "raceId",
        "race_year",
        "race_name",
        "circuitId",
        "circuit_name",
        "driverId",
        "driver_name",
        "constructorId",
        "constructor_name",
        "original_grid",
        "grid_start_type",
        "classified_finish_position",
        "position_change",
        "status_label",
        "finish_status_category",
        "is_classified_finish",
        "is_dnf",
        "is_dsq",
        "is_did_not_start",
        "is_non_finish",
        "pit_stop_count",
        "pit_count_category",
        "pit_stop_laps",
        "first_pit_lap",
        "last_pit_lap",
        "average_pit_lap",
        "median_pit_lap",
        "first_pit_lap_fraction",
        "first_pit_timing_band",
        "race_lap_count",
        "total_normal_service_time",
        "n_normal_service_stops",
        "n_abnormal_duration_stops",
        "avg_position_change_around_pit",
        "n_pits_with_before_after",
        "era",
        "points",
    ]
    _assert_unique(out, ["raceId", "driverId"], "pit_strategy_summary")
    return out[keep]


def build_driver_race_summary(
    modern_results: pd.DataFrame,
    progression: pd.DataFrame,
    pit_strategy: pd.DataFrame,
) -> pd.DataFrame:
    """Modern driver-race grain combining result, trajectory, and pit profile."""
    metrics = _lap_trajectory_metrics(progression)
    n = len(modern_results)
    out = modern_results.merge(
        metrics, on=["raceId", "driverId"], how="left", validate="one_to_one"
    )
    _assert_row_count(out, n, "driver_race_summary after trajectory join")
    pit_cols = pit_strategy[
        [
            "raceId",
            "driverId",
            "pit_stop_count",
            "pit_count_category",
            "first_pit_lap",
            "last_pit_lap",
            "first_pit_timing_band",
            "total_normal_service_time",
            "race_lap_count",
        ]
    ]
    out = out.merge(pit_cols, on=["raceId", "driverId"], how="left", validate="one_to_one")
    _assert_row_count(out, n, "driver_race_summary after pit-strategy join")
    out["starting_grid"] = out["original_grid"]
    out["position_change"] = out["starting_grid"] - out["classified_finish_position"]
    out["n_laps_recorded"] = out["n_laps_recorded"].fillna(0).astype(int)
    _assert_unique(out, ["raceId", "driverId"], "driver_race_summary")
    keep = [
        "raceId",
        "race_year",
        "race_name",
        "circuitId",
        "circuit_name",
        "driverId",
        "driver_name",
        "constructorId",
        "constructor_name",
        "starting_grid",
        "grid_start_type",
        "first_lap_position",
        "last_recorded_lap_position",
        "last_recorded_lap",
        "classified_finish_position",
        "position_change",
        "max_position_gained",
        "max_position_lost",
        "average_position",
        "median_position",
        "position_std",
        "n_laps_recorded",
        "status_label",
        "finish_status_category",
        "is_classified_finish",
        "is_dnf",
        "is_dsq",
        "is_did_not_start",
        "is_non_finish",
        "pit_stop_count",
        "pit_count_category",
        "first_pit_lap",
        "last_pit_lap",
        "first_pit_timing_band",
        "total_normal_service_time",
        "race_lap_count",
        "points",
        "era",
    ]
    return out[keep]


def build_circuit_strategy_summary(
    driver_race: pd.DataFrame,
    pit_stop_analysis: pd.DataFrame,
    races_clean: pd.DataFrame,
) -> pd.DataFrame:
    """RQ4 circuit comparison. Grain: one circuit in the modern window."""
    classified = driver_race[driver_race["is_classified_finish"]]
    finish_stats = classified.groupby("circuitId").agg(
        average_classified_finish=("classified_finish_position", "mean"),
        median_classified_finish=("classified_finish_position", "median"),
        classified_finish_count=("classified_finish_position", "size"),
        average_position_change=("position_change", "mean"),
        median_position_change=("position_change", "median"),
    )
    entry_stats = driver_race.groupby("circuitId").agg(
        driver_race_count=("driverId", "size"),
        race_count=("raceId", "nunique"),
        average_pit_stops_per_driver=("pit_stop_count", "mean"),
        median_pit_stops_per_driver=("pit_stop_count", "median"),
        average_first_pit_lap=("first_pit_lap", "mean"),
        median_first_pit_lap=("first_pit_lap", "median"),
        n_driver_races_with_pits=("pit_stop_count", lambda s: int(s.gt(0).sum())),
    )
    duration = pit_stop_analysis[pit_stop_analysis["is_valid_for_pit_duration_analysis"]]
    duration_stats = duration.groupby("circuitId").agg(
        average_pit_duration=("analysis_pit_duration_seconds", "mean"),
        median_pit_duration=("analysis_pit_duration_seconds", "median"),
        valid_pit_duration_count=("analysis_pit_duration_seconds", "size"),
    )
    around = pit_stop_analysis[pit_stop_analysis["position_change_around_pit"].notna()]
    around_stats = around.groupby("circuitId").agg(
        average_position_change_around_pit=("position_change_around_pit", "mean"),
        n_pits_with_around_change=("position_change_around_pit", "size"),
    )
    pit_counts = pit_stop_analysis.groupby("circuitId").size().rename("pit_stop_count")

    modern_races = races_clean[races_clean["is_modern_strategy_window"]]
    meta = (
        modern_races.groupby("circuitId", as_index=False)
        .agg(
            circuit_name=("circuit_name", "first"),
            country=("country", "first"),
            country_normalized=("country_normalized", "first"),
            latitude=("latitude", "first"),
            longitude=("longitude", "first"),
        )
    )
    out = (
        meta.merge(entry_stats, on="circuitId", how="left", validate="one_to_one")
        .merge(finish_stats, on="circuitId", how="left", validate="one_to_one")
        .merge(duration_stats, on="circuitId", how="left", validate="one_to_one")
        .merge(around_stats, on="circuitId", how="left", validate="one_to_one")
        .merge(pit_counts, on="circuitId", how="left", validate="one_to_one")
    )
    out["pit_stop_count"] = out["pit_stop_count"].fillna(0).astype(int)
    out["valid_pit_duration_count"] = out["valid_pit_duration_count"].fillna(0).astype(int)
    out["n_pits_with_around_change"] = out["n_pits_with_around_change"].fillna(0).astype(int)
    out["driver_race_count"] = out["driver_race_count"].fillna(0).astype(int)
    out["race_count"] = out["race_count"].fillna(0).astype(int)
    _assert_unique(out, ["circuitId"], "circuit_strategy_summary")
    return out


def build_driver_season_summary(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """RQ5 driver × season. Grain: one driverId × year, 1950–2024."""
    results = cleaned["results_clean"].copy()
    lookups = _lookup_frames(cleaned)
    n = len(results)
    results = results.merge(lookups["drivers"], on="driverId", how="left", validate="many_to_one")
    _assert_row_count(results, n, "driver_season source after driver name join")
    results["era"] = era_from_year(results["race_year"])
    results["grid_for_average"] = results["original_grid"].where(results["original_grid"] >= 1)
    results["is_win"] = results["classified_finish_position"].eq(1)
    results["is_podium"] = results["classified_finish_position"].between(1, 3)
    results["is_top_5"] = results["classified_finish_position"].between(1, 5)
    results["is_non_finish"] = ~results["is_classified_finish"]
    grouped = results.groupby(["race_year", "driverId"], sort=False)
    out = grouped.agg(
        driver_name=("driver_name", "first"),
        era=("era", "first"),
        constructor_count=("constructorId", "nunique"),
        race_entries=("raceId", "nunique"),
        result_records=("resultId", "size"),
        classified_finishes=("is_classified_finish", "sum"),
        wins=("is_win", "sum"),
        podiums=("is_podium", "sum"),
        top_5_finishes=("is_top_5", "sum"),
        average_grid=("grid_for_average", "mean"),
        average_classified_finish=("classified_finish_position", "mean"),
        total_points=("points", "sum"),
        dnf_count=("is_dnf", "sum"),
        dsq_count=("is_dsq", "sum"),
        dns_count=("is_did_not_start", "sum"),
        non_finish_count=("is_non_finish", "sum"),
    ).reset_index()
    out["dnf_rate"] = (out["dnf_count"] / out["result_records"]).where(out["result_records"] > 0)
    out["classified_rate"] = (out["classified_finishes"] / out["result_records"]).where(
        out["result_records"] > 0
    )
    _assert_unique(out, ["race_year", "driverId"], "driver_season_summary")
    return out


def build_constructor_season_summary(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """RQ5 constructor × season. Grain: one constructorId × year, 1950–2024."""
    results = cleaned["results_clean"].copy()
    lookups = _lookup_frames(cleaned)
    n = len(results)
    results = results.merge(
        lookups["constructors"], on="constructorId", how="left", validate="many_to_one"
    )
    _assert_row_count(results, n, "constructor_season source after name join")
    results["era"] = era_from_year(results["race_year"])
    results["grid_for_average"] = results["original_grid"].where(results["original_grid"] >= 1)
    results["is_win"] = results["classified_finish_position"].eq(1)
    results["is_podium"] = results["classified_finish_position"].between(1, 3)
    grouped = results.groupby(["race_year", "constructorId"], sort=False)
    out = grouped.agg(
        constructor_name=("constructor_name", "first"),
        era=("era", "first"),
        race_count=("raceId", "nunique"),
        driver_race_entries=("resultId", "size"),
        classified_finishes=("is_classified_finish", "sum"),
        wins=("is_win", "sum"),
        podiums=("is_podium", "sum"),
        average_grid=("grid_for_average", "mean"),
        average_classified_finish=("classified_finish_position", "mean"),
        total_points=("points", "sum"),
        dnf_count=("is_dnf", "sum"),
        dsq_count=("is_dsq", "sum"),
        dns_count=("is_did_not_start", "sum"),
    ).reset_index()
    out["dnf_rate"] = (out["dnf_count"] / out["driver_race_entries"]).where(
        out["driver_race_entries"] > 0
    )
    _assert_unique(out, ["race_year", "constructorId"], "constructor_season_summary")
    return out


def build_processed_datasets(
    tables: Optional[Dict[str, pd.DataFrame]] = None,
) -> Dict[str, pd.DataFrame]:
    """Build all Phase 4 analytical tables from cleaned inputs."""
    cleaned = load_cleaned_tables(tables)
    grid_finish = enrich_grid_finish_analysis(cleaned)
    progression = build_race_progression(cleaned)
    modern_results = _modern_result_keys(cleaned)
    pit_stop_analysis = build_pit_stop_analysis(cleaned, progression)
    race_laps = _race_lap_counts(progression)
    pit_strategy = build_pit_strategy_summary(pit_stop_analysis, modern_results, race_laps)
    driver_race = build_driver_race_summary(modern_results, progression, pit_strategy)
    circuit_summary = build_circuit_strategy_summary(
        driver_race, pit_stop_analysis, cleaned["races_clean"]
    )
    driver_season = build_driver_season_summary(cleaned)
    constructor_season = build_constructor_season_summary(cleaned)

    if not progression["race_year"].between(MODERN_YEAR_MIN, MODERN_YEAR_MAX).all():
        raise ValueError("race_progression contains years outside 2011–2024.")
    if not pit_stop_analysis["race_year"].between(MODERN_YEAR_MIN, MODERN_YEAR_MAX).all():
        raise ValueError("pit_stop_analysis contains years outside 2011–2024.")
    if not grid_finish["race_year"].between(1950, 2024).all():
        raise ValueError("grid_finish_analysis contains years outside 1950–2024.")

    return {
        "grid_finish_analysis": grid_finish,
        "race_progression": progression,
        "driver_race_summary": driver_race,
        "pit_stop_analysis": pit_stop_analysis,
        "pit_strategy_summary": pit_strategy,
        "circuit_strategy_summary": circuit_summary,
        "driver_season_summary": driver_season,
        "constructor_season_summary": constructor_season,
    }


def write_analytical_tables(
    datasets: Dict[str, pd.DataFrame],
    output_dir=None,
) -> Dict[str, str]:
    directory = PROCESSED_DATA_DIR if output_dir is None else output_dir
    written = {}
    for name, df in datasets.items():
        written[name] = str(write_processed_table(df, name, data_dir=directory))
    return written


def run_feature_engineering_pipeline(
    tables: Optional[Dict[str, pd.DataFrame]] = None,
) -> Dict[str, pd.DataFrame]:
    datasets = build_processed_datasets(tables)
    write_analytical_tables(datasets)
    return datasets
