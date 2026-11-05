"""Phase 4 feature-engineering tests."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import CLEANED_CORE_TABLES, PROCESSED_DATA_DIR, RAW_DATA_DIR
from src.data.loader import load_processed_table
from src.data.transformation import (
    era_from_year,
    finish_group,
    grid_group,
    write_analytical_tables,
)
from src.data.validation import duplicate_key_count


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_position_change_is_grid_minus_finish(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    expected = grid["original_grid"] - grid["classified_finish_position"]
    assert (grid["position_change"] == expected).all()
    assert grid["gained_positions"].eq(grid["position_change"] > 0).all()
    assert grid["lost_positions"].eq(grid["position_change"] < 0).all()
    assert grid["unchanged_position"].eq(grid["position_change"] == 0).all()
    assert grid["original_grid"].ge(1).all()
    assert grid["classified_finish_position"].notna().all()
    assert duplicate_key_count(grid, ["raceId", "driverId"]) == 0


def test_grid_and_finish_groups(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    assert (grid.loc[grid["original_grid"] <= 2, "grid_group"] == "front_row").all()
    assert (grid.loc[grid["original_grid"].between(3, 5), "grid_group"] == "top_5").all()
    assert (grid.loc[grid["original_grid"].between(6, 10), "grid_group"] == "top_10").all()
    assert (grid.loc[grid["original_grid"].between(11, 15), "grid_group"] == "midfield").all()
    assert (grid.loc[grid["original_grid"] >= 16, "grid_group"] == "back_of_grid").all()
    assert (grid.loc[grid["classified_finish_position"] == 1, "finish_group"] == "P1").all()
    assert (grid.loc[grid["classified_finish_position"] >= 11, "finish_group"] == "P11+").all()
    assert grid_group(pd.Series([1, 4, 8, 12, 20])).tolist() == [
        "front_row",
        "top_5",
        "top_10",
        "midfield",
        "back_of_grid",
    ]
    assert finish_group(pd.Series([1, 2, 3, 7, 14])).tolist() == [
        "P1",
        "P2",
        "P3",
        "P4-P10",
        "P11+",
    ]


def test_race_progression_grain_and_window(analytical_tables, cleaned_tables):
    prog = analytical_tables["race_progression"]
    modern_laps = cleaned_tables["lap_times_clean"]
    modern_laps = modern_laps[modern_laps["is_modern_strategy_window"]]
    assert len(prog) == len(modern_laps)
    assert duplicate_key_count(prog, ["raceId", "driverId", "lap"]) == 0
    assert prog["race_year"].between(2011, 2024).all()
    assert (prog["lap"] >= 1).all()
    expected = prog["grid"] - prog["position"]
    assert (prog["position_change_from_grid"] == expected).all()


def test_driver_race_trajectory_metrics(analytical_tables):
    summary = analytical_tables["driver_race_summary"]
    assert duplicate_key_count(summary, ["raceId", "driverId"]) == 0
    assert summary["race_year"].between(2011, 2024).all()
    recorded = summary[summary["n_laps_recorded"] > 0]
    assert recorded["first_lap_position"].notna().all()
    assert recorded["last_recorded_lap_position"].notna().all()
    assert recorded["max_position_gained"].ge(0).all()
    assert recorded["max_position_lost"].ge(0).all()
    # One-lap Belgian 2021: last recorded lap is not advertised as official finish.
    belgian = summary[
        (summary["race_year"] == 2021) & (summary["race_name"] == "Belgian Grand Prix")
    ]
    assert (belgian["n_laps_recorded"] == 1).all()
    assert (belgian["last_recorded_lap"] == 1).all()
    assert "last_recorded_lap_position" in belgian.columns
    assert "final_position" not in belgian.columns


def test_pit_stop_count_uses_rows_not_max_stop(analytical_tables, cleaned_tables):
    pits = analytical_tables["pit_stop_analysis"]
    summary = analytical_tables["pit_strategy_summary"]
    assert len(pits) == len(cleaned_tables["pit_stops_clean"])
    assert duplicate_key_count(pits, ["raceId", "driverId", "stop"]) == 0

    monaco = pits[(pits["race_year"] == 2024) & (pits["race_name"] == "Monaco Grand Prix")]
    monaco_summary = summary[
        (summary["race_year"] == 2024) & (summary["race_name"] == "Monaco Grand Prix")
    ]
    counts = monaco.groupby("driverId").size()
    merged = monaco_summary.merge(
        counts.rename("n_rows"), on="driverId", how="left"
    )
    merged["n_rows"] = merged["n_rows"].fillna(0)
    assert (merged["pit_stop_count"] == merged["n_rows"]).all()
    assert merged["pit_stop_count"].max() < 10
    assert monaco["stop"].max() >= 70


def test_pit_lap_fraction_and_duration_metrics(analytical_tables):
    pits = analytical_tables["pit_stop_analysis"]
    valid = pits["pit_lap_fraction"].notna()
    assert valid.any()
    assert pits.loc[valid, "pit_lap_fraction"].gt(0).all()
    assert pits.loc[valid, "pit_lap_fraction"].le(1).all()
    assert pits.loc[valid, "race_lap_count"].ge(1).all()

    interruptions = pits[pits["pit_duration_category"] == "likely_race_interruption"]
    assert interruptions["analysis_pit_duration_seconds"].isna().all()

    summary = analytical_tables["pit_strategy_summary"]
    monaco_ham = summary[
        (summary["race_year"] == 2024)
        & (summary["race_name"] == "Monaco Grand Prix")
        & (summary["driverId"] == 1)
    ]
    assert len(monaco_ham) == 1
    # Hamilton: one ~39-minute interruption + one ~24s service.
    assert monaco_ham["pit_stop_count"].iloc[0] == 2
    assert monaco_ham["n_normal_service_stops"].iloc[0] == 1
    assert abs(monaco_ham["total_normal_service_time"].iloc[0] - 24.232) < 0.01


def test_pit_position_join_does_not_multiply_rows(analytical_tables, cleaned_tables):
    pits = analytical_tables["pit_stop_analysis"]
    assert len(pits) == len(cleaned_tables["pit_stops_clean"])
    around = pits["position_change_around_pit"]
    has_both = pits["position_before_pit"].notna() & pits["position_after_pit"].notna()
    assert around.isna().eq(~has_both).all()
    computed = pits["position_before_pit"] - pits["position_after_pit"]
    comparable = has_both
    assert (around[comparable] == computed[comparable]).all()


def test_circuit_summary_grain_and_sample_sizes(analytical_tables):
    circuits = analytical_tables["circuit_strategy_summary"]
    assert duplicate_key_count(circuits, ["circuitId"]) == 0
    for col in (
        "race_count",
        "driver_race_count",
        "pit_stop_count",
        "valid_pit_duration_count",
    ):
        assert (circuits[col] >= 0).all()
    duration = circuits["average_pit_duration"]
    assert not np.isinf(duration.dropna()).any()
    empty_duration = circuits["valid_pit_duration_count"].eq(0)
    assert duration[empty_duration].isna().all()


def test_driver_and_constructor_season_grain(analytical_tables):
    drivers = analytical_tables["driver_season_summary"]
    constructors = analytical_tables["constructor_season_summary"]
    assert duplicate_key_count(drivers, ["race_year", "driverId"]) == 0
    assert duplicate_key_count(constructors, ["race_year", "constructorId"]) == 0
    assert drivers["race_year"].between(1950, 2024).all()
    assert constructors["race_year"].between(1950, 2024).all()
    assert (drivers["dnf_rate"].dropna() >= 0).all()
    assert (drivers["dnf_rate"].dropna() <= 1).all()
    assert (constructors["dnf_rate"].dropna() >= 0).all()
    assert drivers["era"].eq(era_from_year(drivers["race_year"])).all()
    assert (era_from_year(pd.Series([1950, 2011, 2024])) == ["1950s", "2010s", "2020s"]).all()


def test_dnf_is_not_all_non_classified(analytical_tables, cleaned_tables):
    results = cleaned_tables["results_clean"]
    assert results.loc[results["is_dnf"], "finish_status_category"].eq("retired").all()
    non_finish = ~results["is_classified_finish"]
    assert results.loc[results["is_dnf"], "is_dnf"].sum() < non_finish.sum()
    summary = analytical_tables["driver_race_summary"]
    assert summary["is_dnf"].eq(summary["finish_status_category"].eq("retired")).all()
    assert summary["is_non_finish"].eq(~summary["is_classified_finish"]).all()


def test_feature_engineering_does_not_change_clean_or_raw_files(
    cleaned_tables, analytical_tables
):
    clean_before = {
        name: _digest(PROCESSED_DATA_DIR / f"{name}.csv")
        for name in CLEANED_CORE_TABLES
        if (PROCESSED_DATA_DIR / f"{name}.csv").exists()
    }
    raw_before = {
        path.name: _digest(path) for path in RAW_DATA_DIR.glob("*.csv")
    }
    write_analytical_tables(analytical_tables)
    for name, digest in clean_before.items():
        assert _digest(PROCESSED_DATA_DIR / f"{name}.csv") == digest
    for name, digest in raw_before.items():
        assert _digest(RAW_DATA_DIR / name) == digest
    for table in (
        "race_progression",
        "driver_race_summary",
        "pit_stop_analysis",
        "pit_strategy_summary",
        "circuit_strategy_summary",
        "driver_season_summary",
        "constructor_season_summary",
        "grid_finish_analysis",
    ):
        loaded = load_processed_table(table)
        assert len(loaded) == len(analytical_tables[table])
