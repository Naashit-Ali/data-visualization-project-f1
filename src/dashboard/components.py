"""Dashboard view builders.

Each function receives prepared/source DataFrames and explicit parameters,
then calls Phase 6 ``create_*`` visualization functions. No CSV loading.
"""

from __future__ import annotations

from typing import Callable, Optional

import pandas as pd

from src.dashboard.data import ALL_ERAS_LABEL, GRID_BAND_NOTES
from src.visualizations import (
    create_circuit_comparison,
    create_circuit_map,
    create_era_summary,
    create_grid_band_finish_distribution,
    create_grid_finish_plot,
    create_historical_explorer,
    create_pit_count_vs_finish,
    create_pit_duration_distribution,
    create_pit_timeline,
    create_pit_timing_distribution,
    create_position_change_distribution,
    create_race_trajectory,
)
from src.visualizations.prep import (
    VisualizationInputError,
    prepare_circuit_map,
    prepare_constructor_timeline,
    prepare_driver_timeline,
    prepare_era_metric_table,
    prepare_grid_finish_scatter,
    prepare_pit_count_vs_result,
    prepare_pit_overlay,
    prepare_pit_timeline,
    prepare_pit_timing_distribution,
    prepare_position_change_distribution,
    prepare_race_trajectory,
)


def _era_arg(era: Optional[str]) -> Optional[str]:
    if era is None or era == ALL_ERAS_LABEL:
        return None
    return era


def render_view(builder: Callable):
    """Return a Panel pane, or a readable message instead of a traceback."""
    import panel as pn

    try:
        obj = builder()
    except VisualizationInputError as exc:
        return pn.pane.Alert(str(exc), alert_type="warning")
    except Exception as exc:  # noqa: BLE001 — user-facing fallback
        return pn.pane.Alert(
            f"This view could not be drawn. {exc}",
            alert_type="danger",
        )
    if obj is None:
        return pn.pane.Alert("Nothing to display for the current filters.", alert_type="info")
    if hasattr(obj, "servable") and obj.__class__.__module__.startswith("panel"):
        return obj
    return pn.pane.HoloViews(obj, sizing_mode="stretch_width", min_height=400, linked_axes=False)


def build_summary_cards(tables: dict):
    """Compact coverage figures for the overview page."""
    import panel as pn

    races = tables["driver_race_summary"]["raceId"].nunique()
    historical = tables["grid_finish_analysis"]
    return pn.Row(
        pn.pane.Markdown(
            f"**{len(historical):,}** classified grid-to-finish results  \n"
            f"**{races}** modern Grands Prix with strategy tables  \n"
            f"**{tables['circuit_strategy_summary'].shape[0]}** circuits in the 2011–2024 window"
        ),
        sizing_mode="stretch_width",
    )


def build_rq1_scatter(grid_finish: pd.DataFrame, era: str = ALL_ERAS_LABEL):
    prepared = prepare_grid_finish_scatter(
        grid_finish, era=_era_arg(era), max_points=None
    )
    return create_grid_finish_plot(prepared)


def build_rq1_position_change(
    grid_finish: pd.DataFrame,
    *,
    era: str = ALL_ERAS_LABEL,
    group_by: str = "grid_band",
):
    prepared = prepare_position_change_distribution(
        grid_finish, era=_era_arg(era), group_col="era" if group_by == "era" else "grid_group"
    )
    return create_position_change_distribution(prepared, group_by=group_by)


def build_rq1_grid_band(grid_finish: pd.DataFrame, era: str = ALL_ERAS_LABEL):
    prepared = prepare_position_change_distribution(grid_finish, era=_era_arg(era))
    return create_grid_band_finish_distribution(prepared)


def build_rq2_trajectory(
    progression: pd.DataFrame,
    pit_stops: pd.DataFrame,
    *,
    race_id: int,
    highlight_driver_ids: Optional[list[int]] = None,
    y: str = "position",
    show_overlay: bool = True,
):
    race_df = prepare_race_trajectory(progression, int(race_id))
    overlay = None
    if show_overlay:
        pits = prepare_pit_timeline(pit_stops, int(race_id))
        if not pits.empty:
            overlay = prepare_pit_overlay(race_df, pits)
    return create_race_trajectory(
        race_df,
        highlight_driver_ids=highlight_driver_ids or [],
        y=y,
        pit_overlay_df=overlay,
    )


def build_rq3_timeline(pit_stops: pd.DataFrame, *, race_id: int):
    timeline = prepare_pit_timeline(pit_stops, int(race_id))
    if timeline.empty:
        raise VisualizationInputError(
            "This Grand Prix has no recorded pit stops in the modern strategy window."
        )
    return create_pit_timeline(timeline)


def build_rq3_timing(pit_strategy: pd.DataFrame):
    prepared = prepare_pit_timing_distribution(pit_strategy, classified_only=True)
    return create_pit_timing_distribution(prepared)


def build_rq3_count_vs_finish(pit_strategy: pd.DataFrame):
    prepared = prepare_pit_count_vs_result(pit_strategy, classified_only=True)
    return create_pit_count_vs_finish(prepared)


def build_rq3_duration(pit_stops: pd.DataFrame):
    return create_pit_duration_distribution(pit_stops)


def build_rq4_map(circuits: pd.DataFrame, *, min_race_count: int = 0):
    prepared = prepare_circuit_map(circuits)
    minimum = min_race_count if min_race_count and min_race_count > 0 else None
    return create_circuit_map(prepared, min_race_count=minimum)


def build_rq4_comparison(
    circuits: pd.DataFrame,
    *,
    metric: str = "median_first_pit_lap",
    min_race_count: int = 0,
):
    prepared = prepare_circuit_map(circuits)
    minimum = min_race_count if min_race_count and min_race_count > 0 else None
    return create_circuit_comparison(
        prepared, metric=metric, min_race_count=minimum
    )


def build_rq5_explorer(
    driver_season: pd.DataFrame,
    constructor_season: pd.DataFrame,
    *,
    entity_type: str = "driver",
    entity_ids: Optional[list[int]] = None,
    metric: str = "dnf_rate",
):
    ids = list(entity_ids or [])
    if not ids:
        raise VisualizationInputError(
            "Select at least one driver or constructor (maximum 6)."
        )
    if entity_type == "constructor":
        prepared = prepare_constructor_timeline(constructor_season, ids)
    else:
        prepared = prepare_driver_timeline(driver_season, ids)
    return create_historical_explorer(
        prepared, entity_type=entity_type, metric=metric
    )


def build_rq5_era(driver_season: pd.DataFrame):
    table = prepare_era_metric_table(driver_season)
    return create_era_summary(table)


def rq1_notes() -> str:
    return (
        f"**Classified finishes only.** Retirements and non-classified results "
        f"are not in this scatter. {GRID_BAND_NOTES} Positive position change "
        "means places gained (grid − finish). This is an association, not a "
        "claim that grid position determines the result."
    )


def rq2_notes() -> str:
    return (
        "Position data are shown only for recorded laps; missing laps are not "
        "interpolated. P1 is at the top. Highlighted drivers (maximum 6) are "
        "coloured; the rest of the field is grey. Short races such as the 2021 "
        "Belgian Grand Prix have almost no trajectory."
    )


def rq3_notes() -> str:
    return (
        "Pit-stop **count** is the number of pit-stop rows, not the printed stop "
        "number. The finish comparison uses classified results only and is "
        "**associational** — a two-stop race is not shown as causing a better "
        "result. Long-duration stops may reflect race interruptions rather than "
        "normal pit service; they are excluded from the normal-service histogram. "
        "`no_stop` classified finishes are rare."
    )


def rq4_notes() -> str:
    return (
        "Points are circuit locations, not track outlines. Colour is median first "
        "pit lap; size is race count. Geography does not cause strategy. Circuits "
        "with one race stay visible unless you apply the optional 5-race filter. "
        "Ordering is an analytical sort, not a ranking of best circuits."
    )


def rq5_notes() -> str:
    return (
        "At most six series are drawn. Raw championship points are not compared "
        "across eras (scoring systems changed). Average classified finish shifts "
        "with field size — later decades have more cars classified. DNF rate is "
        "entries-weighted (`dnf_count / result_records`). The default names are "
        "a demonstration selection, not a historical ranking."
    )
