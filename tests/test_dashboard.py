"""Dashboard state, linking, and component tests (Phase 7)."""

from __future__ import annotations

import pandas as pd
import panel as pn
import pytest

from src.dashboard.components import (
    build_rq1_scatter,
    build_rq2_trajectory,
    build_rq3_timeline,
    build_rq4_comparison,
    build_rq4_map,
    build_rq5_explorer,
    build_summary_cards,
    render_view,
)
from src.dashboard.data import (
    ALL_ERAS_LABEL,
    DEFAULT_HIGHLIGHT_N,
    default_highlight_ids,
    enforce_selection_cap,
    resolve_default_race_id,
)
from src.dashboard.filters import (
    ExplorerState,
    apply_driver_selection,
    apply_entity_type,
    apply_race_change,
    init_state,
)
from src.visualizations.prep import (
    VisualizationInputError,
    assert_single_race,
    prepare_pit_overlay,
    prepare_pit_timeline,
    prepare_race_trajectory,
)


pn.extension()


def test_dashboard_initializes_with_valid_defaults(analytical_tables):
    from src.dashboard.app import create_explorer

    explorer = create_explorer(analytical_tables)
    assert explorer.view is not None
    assert isinstance(explorer.state, ExplorerState)
    race_id = explorer.state.race_id
    assert race_id == resolve_default_race_id(analytical_tables["driver_race_summary"])
    assert (analytical_tables["driver_race_summary"]["raceId"] == race_id).any()
    assert 1 <= len(explorer.state.highlight_driver_ids) <= DEFAULT_HIGHLIGHT_N
    in_race = set(
        analytical_tables["driver_race_summary"]
        .loc[lambda d: d["raceId"] == race_id, "driverId"]
    )
    assert set(explorer.state.highlight_driver_ids) <= in_race
    assert explorer.state.era == ALL_ERAS_LABEL
    assert explorer.state.min_race_count == 0
    assert explorer.state.historical_metric != "total_points"


def test_create_app_returns_panel_viewable(analytical_tables):
    from src.dashboard.app import create_app

    view = create_app(analytical_tables)
    assert isinstance(view, pn.viewable.Viewable)


def test_race_selection_propagates_to_trajectory_and_pits(analytical_tables):
    state = init_state(analytical_tables)
    first = state.race_id
    other = int(
        analytical_tables["driver_race_summary"]
        .loc[
            (analytical_tables["driver_race_summary"]["raceId"] != first)
            & (analytical_tables["driver_race_summary"]["n_laps_recorded"] > 10),
            "raceId",
        ]
        .iloc[0]
    )
    apply_race_change(state, analytical_tables, other)
    assert state.race_id == other
    traj = build_rq2_trajectory(
        analytical_tables["race_progression"],
        analytical_tables["pit_stop_analysis"],
        race_id=state.race_id,
        highlight_driver_ids=state.highlight_driver_ids,
        show_overlay=True,
    )
    timeline = prepare_pit_timeline(analytical_tables["pit_stop_analysis"], state.race_id)
    one = prepare_race_trajectory(analytical_tables["race_progression"], state.race_id)
    assert assert_single_race(one) == other
    if not timeline.empty:
        assert timeline["raceId"].eq(other).all()
    assert traj is not None


def test_race_widget_keeps_new_race_default_highlights(analytical_tables):
    from src.dashboard.app import create_explorer

    explorer = create_explorer(analytical_tables)
    first = explorer.state.race_id
    other = int(
        analytical_tables["driver_race_summary"]
        .loc[
            (analytical_tables["driver_race_summary"]["raceId"] != first)
            & (analytical_tables["driver_race_summary"]["n_laps_recorded"] > 10),
            "raceId",
        ]
        .iloc[0]
    )
    inverse = {v: k for k, v in explorer.widgets["race_options"].items()}
    explorer.widgets["race"].value = inverse[other]
    expected = default_highlight_ids(analytical_tables["driver_race_summary"], other)
    assert explorer.state.race_id == other
    assert explorer.state.highlight_driver_ids == expected
    assert len(explorer.widgets["drivers"].value) == len(expected)


def test_driver_cap_is_enforced():
    state = ExplorerState()
    apply_driver_selection(state, list(range(1, 10)))
    assert len(state.highlight_driver_ids) == 6
    assert "At most 6" in state.selection_message
    kept, message = enforce_selection_cap([5, 5, 4], max_n=6)
    assert kept == [5, 4]
    assert message == ""


def test_empty_driver_selection_still_builds(analytical_tables):
    race_id = resolve_default_race_id(analytical_tables["driver_race_summary"])
    plot = build_rq2_trajectory(
        analytical_tables["race_progression"],
        analytical_tables["pit_stop_analysis"],
        race_id=race_id,
        highlight_driver_ids=[],
        show_overlay=False,
    )
    assert plot is not None
    pane = render_view(
        lambda: build_rq5_explorer(
            analytical_tables["driver_season_summary"],
            analytical_tables["constructor_season_summary"],
            entity_ids=[],
        )
    )
    assert isinstance(pane, pn.pane.Alert)


def test_entity_type_widget_keeps_constructor_defaults(analytical_tables):
    from src.dashboard.app import create_explorer
    from src.dashboard.filters import default_constructor_ids_present

    explorer = create_explorer(analytical_tables)
    explorer.widgets["entity_type"].value = "constructor"
    expected = default_constructor_ids_present(
        analytical_tables["constructor_season_summary"]
    )
    assert explorer.state.entity_type == "constructor"
    assert explorer.state.entity_ids == expected
    assert explorer.state.historical_metric != "total_points"
    assert len(explorer.widgets["entities"].value) == len(expected)


def test_metric_validation_and_entity_switch(analytical_tables):
    state = init_state(analytical_tables)
    apply_entity_type(state, analytical_tables, "constructor")
    assert state.entity_type == "constructor"
    assert state.historical_metric != "total_points"
    with pytest.raises(VisualizationInputError, match="constructor metric"):
        build_rq5_explorer(
            analytical_tables["driver_season_summary"],
            analytical_tables["constructor_season_summary"],
            entity_type="constructor",
            entity_ids=state.entity_ids[:1] or [6],
            metric="total_points",
        )


def test_circuit_min_n_filter(analytical_tables):
    circ = analytical_tables["circuit_strategy_summary"]
    assert (circ["race_count"] == 1).any()
    all_plot = build_rq4_map(circ, min_race_count=0)
    filtered = build_rq4_comparison(circ, min_race_count=5)
    assert all_plot is not None
    assert filtered is not None
    pane = render_view(lambda: build_rq4_map(circ, min_race_count=10_000))
    assert isinstance(pane, pn.pane.Alert)


def test_major_sections_return_components(analytical_tables):
    race_id = resolve_default_race_id(analytical_tables["driver_race_summary"])
    highlights = default_highlight_ids(analytical_tables["driver_race_summary"], race_id)
    cards = build_summary_cards(analytical_tables)
    scatter = build_rq1_scatter(analytical_tables["grid_finish_analysis"], ALL_ERAS_LABEL)
    traj = build_rq2_trajectory(
        analytical_tables["race_progression"],
        analytical_tables["pit_stop_analysis"],
        race_id=race_id,
        highlight_driver_ids=highlights,
    )
    pits = build_rq3_timeline(analytical_tables["pit_stop_analysis"], race_id=race_id)
    cmap = build_rq4_map(analytical_tables["circuit_strategy_summary"])
    hist = build_rq5_explorer(
        analytical_tables["driver_season_summary"],
        analytical_tables["constructor_season_summary"],
        entity_ids=highlights[:3] if highlights else [1],
        metric="dnf_rate",
    )
    assert cards is not None
    assert scatter is not None
    assert traj is not None
    assert pits is not None
    assert cmap is not None
    assert hist is not None
    assert isinstance(render_view(lambda: scatter), pn.viewable.Viewable)


def test_components_do_not_load_csv(analytical_tables, monkeypatch):
    def _blocked(*_args, **_kwargs):
        raise AssertionError("dashboard components must not load CSV files")

    monkeypatch.setattr("src.data.loader.load_processed_table", _blocked)
    monkeypatch.setattr("src.dashboard.data.load_dashboard_tables", _blocked)
    race_id = resolve_default_race_id(analytical_tables["driver_race_summary"])
    build_rq1_scatter(analytical_tables["grid_finish_analysis"])
    build_rq2_trajectory(
        analytical_tables["race_progression"],
        analytical_tables["pit_stop_analysis"],
        race_id=race_id,
        highlight_driver_ids=[],
        show_overlay=False,
    )


def test_filtering_does_not_mutate_source(analytical_tables):
    grid = analytical_tables["grid_finish_analysis"]
    before = grid.copy()
    build_rq1_scatter(grid, era="2010s")
    pd.testing.assert_frame_equal(grid, before)
    prog = analytical_tables["race_progression"]
    prog_before = prog.copy()
    race_id = resolve_default_race_id(analytical_tables["driver_race_summary"])
    build_rq2_trajectory(
        prog,
        analytical_tables["pit_stop_analysis"],
        race_id=race_id,
        highlight_driver_ids=[],
        show_overlay=False,
    )
    pd.testing.assert_frame_equal(prog, prog_before)


def test_race_filter_and_overlay_remain_grain_safe(analytical_tables):
    race_id = resolve_default_race_id(analytical_tables["driver_race_summary"])
    traj = prepare_race_trajectory(analytical_tables["race_progression"], race_id)
    assert_single_race(traj)
    pits = prepare_pit_timeline(analytical_tables["pit_stop_analysis"], race_id)
    if pits.empty:
        pytest.skip("default race has no pits")
    overlay = prepare_pit_overlay(traj, pits)
    assert overlay["raceId"].nunique() == 1
    assert overlay[["raceId", "driverId", "lap"]].duplicated().sum() == 0
    assert len(overlay) == len(pits)
