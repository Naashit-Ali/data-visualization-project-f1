"""Lightweight tests for visualization input preparation (Phase 5)."""

from __future__ import annotations

import pandas as pd
import pytest

from src.visualizations.prep import (
    DEFAULT_COMPARISON_MAX_SERIES,
    GRID_GROUP_ORDER,
    assert_single_race,
    inverted_position_ylim,
    prepare_circuit_comparison,
    prepare_circuit_map,
    prepare_constructor_timeline,
    prepare_driver_timeline,
    prepare_era_metric_table,
    prepare_grid_finish_scatter,
    prepare_highlighted_trajectory,
    prepare_pit_count_vs_result,
    prepare_pit_duration_views,
    prepare_pit_overlay,
    prepare_pit_timeline,
    prepare_pit_timing_distribution,
    prepare_position_change_distribution,
    prepare_race_trajectory,
    sample_rows,
    sample_size_note,
)


def test_sample_rows_never_exceeds_cap(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    sampled = sample_rows(grid, max_points=500, random_state=0)
    assert len(sampled) == 500
    assert len(sample_rows(grid, max_points=len(grid) + 10)) == len(grid)


def test_grid_finish_scatter_filters_and_samples(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    sampled = prepare_grid_finish_scatter(grid, era="2010s", max_points=400)
    assert sampled["era"].eq("2010s").all()
    assert sampled["race_year"].between(2010, 2019).all()
    assert len(sampled) == 400
    full_2010s = prepare_grid_finish_scatter(grid, era="2010s", max_points=None)
    assert len(full_2010s) == (grid["era"] == "2010s").sum()
    assert list(sampled["grid_group"].cat.categories) == list(GRID_GROUP_ORDER)


def test_position_change_distribution_is_not_sampled(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    dist = prepare_position_change_distribution(grid, year_min=2011, year_max=2024)
    expected = grid["race_year"].between(2011, 2024).sum()
    assert len(dist) == expected
    assert dist["position_change"].notna().all()


def test_race_trajectory_is_single_race_and_respects_top_n(analytical_tables):
    prog = analytical_tables["race_progression"]
    summary = analytical_tables["driver_race_summary"]
    race_id = int(
        summary.loc[
            (summary["race_year"] == 2024) & (summary["race_name"] == "Abu Dhabi Grand Prix"),
            "raceId",
        ].iloc[0]
    )
    one = prepare_race_trajectory(prog, race_id)
    assert_single_race(one)
    assert one["raceId"].eq(race_id).all()
    assert one["lap"].ge(1).all()
    assert one["position"].ge(1).all()
    top = prepare_race_trajectory(prog, race_id, top_n=5, driver_race_summary=summary)
    assert top["driverId"].nunique() == 5
    assert len(top) < len(one)
    ylim = inverted_position_ylim(one["position"])
    assert ylim[0] > ylim[1]


def test_highlighted_trajectory_flags_selection(analytical_tables):
    prog = analytical_tables["race_progression"]
    race_id = int(prog["raceId"].iloc[0])
    driver = int(prog.loc[prog["raceId"] == race_id, "driverId"].iloc[0])
    flagged = prepare_highlighted_trajectory(prog, race_id, [driver])
    assert flagged["is_highlighted"].dtype == bool
    assert flagged.loc[flagged["driverId"] == driver, "is_highlighted"].all()
    assert not flagged.loc[flagged["driverId"] != driver, "is_highlighted"].any()


def test_pit_timeline_and_overlay_stay_in_one_race(analytical_tables):
    pits = analytical_tables["pit_stop_analysis"]
    prog = analytical_tables["race_progression"]
    race_id = int(pits["raceId"].iloc[0])
    timeline = prepare_pit_timeline(pits, race_id)
    assert_single_race(timeline)
    if timeline.empty:
        pytest.skip("first pit race had no stops")
    assert timeline["lap"].ge(1).all()
    frac = timeline["pit_lap_fraction"].dropna()
    assert frac.gt(0).all()
    assert frac.le(1).all()
    traj = prepare_race_trajectory(prog, race_id)
    overlay = prepare_pit_overlay(traj, timeline)
    assert overlay["raceId"].eq(race_id).all()
    assert len(overlay) == len(timeline)


def test_pit_result_prep_classified_default(analytical_tables):
    pss = analytical_tables["pit_strategy_summary"]
    classified = prepare_pit_count_vs_result(pss, classified_only=True)
    assert classified["is_classified_finish"].all()
    timing = prepare_pit_timing_distribution(pss, classified_only=False)
    assert len(timing) == len(pss)
    views = prepare_pit_duration_views(pits := analytical_tables["pit_stop_analysis"])
    assert views["normal"]["is_valid_for_pit_duration_analysis"].all()
    assert not views["abnormal"]["is_valid_for_pit_duration_analysis"].any()
    assert len(views["normal"]) + len(views["abnormal"]) == len(pits)
    assert views["normal"]["analysis_pit_duration_seconds"].notna().all()
    assert views["normal"]["analysis_pit_duration_seconds"].le(60).all()


def test_circuit_map_keeps_small_samples(analytical_tables):
    circ = analytical_tables["circuit_strategy_summary"]
    mapped = prepare_circuit_map(circ)
    assert len(mapped) == len(circ)
    assert (circ["race_count"] == 1).any()
    small = mapped.loc[mapped["race_count"] == 1]
    assert small["sample_size_note"].eq("1 race — interpret with caution").all()
    assert mapped["latitude"].between(-90, 90).all()
    assert mapped["longitude"].between(-180, 180).all()
    ordered = prepare_circuit_comparison(circ, sort_by="median_first_pit_lap")
    values = ordered["median_first_pit_lap"].dropna()
    assert values.is_monotonic_increasing
    assert sample_size_note(1).startswith("1 race")
    assert "small sample" in sample_size_note(3)


def test_driver_timeline_rejects_spaghetti(analytical_tables):
    drv = analytical_tables["driver_season_summary"]
    hamilton = prepare_driver_timeline(drv, [1])
    assert hamilton["driverId"].eq(1).all()
    assert hamilton["race_year"].is_monotonic_increasing
    too_many = list(drv["driverId"].drop_duplicates().head(DEFAULT_COMPARISON_MAX_SERIES + 1))
    with pytest.raises(ValueError, match="at most"):
        prepare_driver_timeline(drv, too_many)
    con = analytical_tables["constructor_season_summary"]
    ferrari = prepare_constructor_timeline(con, [6])
    assert ferrari["constructorId"].eq(6).all()


def test_era_metric_table_has_denominators(analytical_tables):
    table = prepare_era_metric_table(analytical_tables["driver_season_summary"])
    assert table["dnf_rate"].between(0, 1).all()
    assert (table["result_records"] >= table["dnf_count"]).all()
    assert table["n_seasons"].ge(1).all()
    assert table["average_classified_finish"].notna().all()
    assert {"result_records", "classified_finishes", "dnf_count", "n_seasons"} <= set(
        table.columns
    )
