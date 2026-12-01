"""Phase 6 visualization component tests.

These check inputs, grain, caps, and object construction — not pixels.
"""

from __future__ import annotations

import holoviews as hv
import pandas as pd
import pytest
from holoviews import Element, Layout, Overlay

from src.visualizations.circuit_map import create_circuit_comparison, create_circuit_map
from src.visualizations.grid_finish import (
    create_grid_band_finish_distribution,
    create_grid_finish_plot,
    create_position_change_distribution,
)
from src.visualizations.historical import create_era_summary, create_historical_explorer
from src.visualizations.parallel_coordinates import parallel_coordinates_plot
from src.visualizations.pit_strategy import create_pit_overlay_marks, create_pit_timeline
from src.visualizations.prep import (
    VisualizationInputError,
    prepare_circuit_map,
    prepare_constructor_timeline,
    prepare_driver_timeline,
    prepare_era_metric_table,
    prepare_grid_finish_scatter,
    prepare_highlighted_trajectory,
    prepare_pit_count_vs_result,
    prepare_pit_overlay,
    prepare_pit_timeline,
    prepare_pit_timing_distribution,
    prepare_position_change_distribution,
    prepare_race_trajectory,
    validate_selected_ids,
)
from src.visualizations.race_trajectory import create_race_trajectory
from src.visualizations.strategy_distribution import (
    create_pit_count_vs_finish,
    create_pit_duration_distribution,
    create_pit_timing_distribution,
)

hv.extension("bokeh", logo=False)


def _is_plot(obj) -> bool:
    return isinstance(obj, (Element, Overlay, Layout, hv.NdOverlay, hv.DynamicMap))


def _abu_dhabi_id(driver_race: pd.DataFrame) -> int:
    return int(
        driver_race.loc[
            (driver_race["race_year"] == 2024)
            & (driver_race["race_name"] == "Abu Dhabi Grand Prix"),
            "raceId",
        ].iloc[0]
    )


def _y_range(plot):
    rendered = hv.render(plot, backend="bokeh")
    fig = rendered
    if hasattr(rendered, "children"):
        fig = rendered
    y_range = getattr(fig, "y_range", None)
    if y_range is None and hasattr(fig, "renderers"):
        return None
    return y_range


def test_grid_finish_requires_columns_and_keeps_point_count(analytical_tables):
    grid = prepare_grid_finish_scatter(
        analytical_tables["grid_finish_analysis"], era="2010s", max_points=None
    )
    before = grid.copy()
    plot = create_grid_finish_plot(grid)
    assert _is_plot(plot)
    scatters = plot.traverse(lambda x: x, [hv.Scatter])
    assert scatters
    assert len(scatters[0].data) == len(grid)
    pd.testing.assert_frame_equal(grid, before)
    plotted = scatters[0].data
    assert "original_grid" in plotted.columns
    assert "classified_finish_position" in plotted.columns
    pd.testing.assert_series_equal(
        plotted["original_grid"].astype(int),
        grid["original_grid"].astype(int),
        check_names=False,
    )
    with pytest.raises(VisualizationInputError, match="Missing required columns"):
        create_grid_finish_plot(pd.DataFrame({"x": [1]}))


def test_position_change_group_by_aliases(analytical_tables):
    dist = prepare_position_change_distribution(analytical_tables["grid_finish_analysis"])
    by_band = create_position_change_distribution(dist, group_by="grid_band")
    by_era = create_position_change_distribution(dist, group_by="era")
    assert _is_plot(by_band) and _is_plot(by_era)
    with pytest.raises(VisualizationInputError, match="group_by"):
        create_position_change_distribution(dist, group_by="constructor")
    finish = create_grid_band_finish_distribution(dist)
    assert _is_plot(finish)


def test_race_trajectory_requires_one_race_and_caps_highlights(analytical_tables):
    prog = analytical_tables["race_progression"]
    summary = analytical_tables["driver_race_summary"]
    race_id = _abu_dhabi_id(summary)
    one = prepare_race_trajectory(prog, race_id)
    ids = one["driverId"].drop_duplicates().head(2).tolist()
    plot = create_race_trajectory(one, highlight_driver_ids=ids)
    assert _is_plot(plot)
    y_range = _y_range(plot)
    if y_range is not None:
        assert y_range.start > y_range.end

    change = create_race_trajectory(one, y="position_change_from_grid", highlight_driver_ids=ids)
    assert _is_plot(change)

    with pytest.raises(ValueError, match="one raceId"):
        create_race_trajectory(prog.head(5000))
    too_many = one["driverId"].drop_duplicates().head(7).tolist()
    with pytest.raises(VisualizationInputError, match="At most 6"):
        create_race_trajectory(one, highlight_driver_ids=too_many)
    with pytest.raises(VisualizationInputError, match="y-axis"):
        create_race_trajectory(one, y="milliseconds")


def test_validate_selected_ids_is_deterministic():
    assert validate_selected_ids([3, 3, 1, 2]) == [3, 1, 2]
    with pytest.raises(VisualizationInputError):
        validate_selected_ids(range(7))


def test_pit_timeline_one_race_preserves_rows(analytical_tables):
    pits = analytical_tables["pit_stop_analysis"]
    summary = analytical_tables["driver_race_summary"]
    race_id = _abu_dhabi_id(summary)
    timeline = prepare_pit_timeline(pits, race_id)
    plot = create_pit_timeline(timeline)
    assert _is_plot(plot)
    marks = plot.traverse(lambda x: x, [hv.Scatter])
    assert marks
    assert len(marks[0].data) == len(timeline)
    with pytest.raises(ValueError, match="one raceId"):
        create_pit_timeline(pits.head(200))


def test_pit_overlay_is_grain_safe(analytical_tables):
    prog = analytical_tables["race_progression"]
    pits = analytical_tables["pit_stop_analysis"]
    summary = analytical_tables["driver_race_summary"]
    race_id = _abu_dhabi_id(summary)
    traj = prepare_race_trajectory(prog, race_id)
    timeline = prepare_pit_timeline(pits, race_id)
    overlay = prepare_pit_overlay(traj, timeline)
    assert overlay[["raceId", "driverId", "lap"]].duplicated().sum() == 0
    assert len(overlay) == len(timeline)
    assert overlay["raceId"].eq(race_id).all()
    keys = set(map(tuple, overlay[["raceId", "driverId", "lap"]].to_numpy()))
    pit_keys = set(map(tuple, timeline[["raceId", "driverId", "lap"]].to_numpy()))
    assert keys == pit_keys
    marks = create_pit_overlay_marks(overlay)
    assert _is_plot(marks)
    with_overlay = create_race_trajectory(
        traj, highlight_driver_ids=traj["driverId"].drop_duplicates().head(2), pit_overlay_df=overlay
    )
    assert _is_plot(with_overlay)


def test_circuit_map_coordinates_and_sample_size(analytical_tables):
    circ = prepare_circuit_map(analytical_tables["circuit_strategy_summary"])
    assert circ["latitude"].between(-90, 90).all()
    assert circ["longitude"].between(-180, 180).all()
    assert "sample_size_note" in circ.columns
    assert (circ["race_count"] == 1).any()
    mapped = create_circuit_map(circ)
    assert _is_plot(mapped)
    filtered = create_circuit_map(circ, min_race_count=5)
    assert _is_plot(filtered)


def test_circuit_comparison_metric_validation(analytical_tables):
    circ = analytical_tables["circuit_strategy_summary"]
    plot = create_circuit_comparison(circ, metric="median_first_pit_lap")
    assert _is_plot(plot)
    with pytest.raises(VisualizationInputError, match="circuit metric"):
        create_circuit_comparison(circ, metric="best_circuit_score")


def test_historical_explorer_caps_and_rejects_points(analytical_tables):
    drv = analytical_tables["driver_season_summary"]
    selected = prepare_driver_timeline(drv, [1, 4, 830])
    plot = create_historical_explorer(selected, entity_type="driver", metric="dnf_rate")
    assert _is_plot(plot)
    finish = create_historical_explorer(
        selected, entity_type="driver", metric="average_classified_finish"
    )
    y_range = _y_range(finish)
    if y_range is not None:
        assert y_range.start > y_range.end
    with pytest.raises(VisualizationInputError, match="driver metric"):
        create_historical_explorer(selected, metric="total_points")
    wide = drv.loc[drv["driverId"].isin(drv["driverId"].drop_duplicates().head(7))]
    with pytest.raises(VisualizationInputError, match="At most 6"):
        create_historical_explorer(wide, entity_type="driver")
    cons = prepare_constructor_timeline(analytical_tables["constructor_season_summary"], [6, 131])
    assert _is_plot(create_historical_explorer(cons, entity_type="constructor", metric="wins"))


def test_era_summary_and_pit_distributions(analytical_tables):
    era = prepare_era_metric_table(analytical_tables["driver_season_summary"])
    assert {"result_records", "dnf_count", "n_seasons"} <= set(era.columns)
    assert _is_plot(create_era_summary(era))
    timing = prepare_pit_timing_distribution(analytical_tables["pit_strategy_summary"])
    assert _is_plot(create_pit_timing_distribution(timing))
    assoc = prepare_pit_count_vs_result(analytical_tables["pit_strategy_summary"])
    plot = create_pit_count_vs_finish(assoc)
    assert _is_plot(plot)
    duration = create_pit_duration_distribution(analytical_tables["pit_stop_analysis"])
    assert _is_plot(duration)
    with pytest.raises(NotImplementedError, match="rejected"):
        parallel_coordinates_plot()


def test_highlighted_prep_still_available(analytical_tables):
    prog = analytical_tables["race_progression"]
    race_id = int(prog["raceId"].iloc[0])
    driver = int(prog.loc[prog["raceId"] == race_id, "driverId"].iloc[0])
    flagged = prepare_highlighted_trajectory(prog, race_id, [driver])
    assert flagged["is_highlighted"].any()
