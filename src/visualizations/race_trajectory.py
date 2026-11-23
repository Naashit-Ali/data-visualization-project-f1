"""RQ2 — Race position trajectory.

Requires a single-race DataFrame. Highlight-on-grey is the default encoding.
Missing laps are not invented: only recorded driver-lap rows are drawn.
"""

from __future__ import annotations

from typing import Iterable, Optional

import holoviews as hv
import hvplot.pandas  # noqa: F401
import pandas as pd

from src.visualizations.prep import (
    TRAJECTORY_HOVER,
    TRAJECTORY_Y_OPTIONS,
    assert_single_race,
    require_columns,
    require_non_empty,
    validate_metric,
    validate_selected_ids,
)
from src.visualizations.style import (
    HIGHLIGHT_LINE_WIDTH,
    HIGHLIGHT_PALETTE,
    MUTED_LINE,
    MUTED_LINE_WIDTH,
    PLOT_HEIGHT,
    PLOT_WIDTH_WIDE,
    apply_interactive,
    apply_invert_yaxis,
    base_opts,
    pop_invert_flag,
)


def create_race_trajectory(
    race_df: pd.DataFrame,
    *,
    highlight_driver_ids: Optional[Iterable[int]] = None,
    y: str = "position",
    pit_overlay_df: Optional[pd.DataFrame] = None,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH_WIDE,
    height: int = PLOT_HEIGHT,
):
    """Lap-by-lap trajectory for one Grand Prix.

    Parameters
    ----------
    race_df
        Prepared rows for **one** ``raceId`` (use ``prepare_race_trajectory``).
    highlight_driver_ids
        At most six drivers drawn in colour; everyone else is muted grey.
    y
        ``position`` (default, inverted so P1 is at the top) or
        ``position_change_from_grid``.
    pit_overlay_df
        Optional pit marks already joined on ``raceId`` / ``driverId`` / ``lap``.
        Overlay is skipped when ``None``.
    """
    require_columns(race_df, ["raceId", "driverId", "lap", y])
    require_non_empty(race_df, "Race trajectory has no rows for the selected race.")
    assert_single_race(race_df)
    y = validate_metric(y, TRAJECTORY_Y_OPTIONS, label="trajectory y-axis")
    highlight = validate_selected_ids(highlight_driver_ids, label="drivers")

    invert = y == "position"
    if y == "position":
        ylabel = "Race Position (P1 at top)"
        default_title = "Race Position Trajectory"
    else:
        ylabel = "Position change from grid (positive = ahead of start)"
        default_title = "Places Relative to Starting Grid"

    race_name = ""
    if "race_name" in race_df.columns and "race_year" in race_df.columns:
        race_name = f"{int(race_df['race_year'].iloc[0])} {race_df['race_name'].iloc[0]}  ·  "
    heading = title or f"{race_name}{default_title}"

    hover = [c for c in TRAJECTORY_HOVER if c in race_df.columns]
    shared = base_opts(
        title=heading,
        xlabel="Lap",
        ylabel=ylabel,
        width=width,
        height=height,
        invert_yaxis=invert,
        legend="right" if highlight else False,
    )
    invert = pop_invert_flag(shared)
    # All recorded laps only — no rows are synthesized for missing laps.
    # Grey field is not hoverable so the tooltip stays on the selected drivers.
    field = apply_invert_yaxis(
        race_df.hvplot.line(
            x="lap",
            y=y,
            by="driver_name",
            color=MUTED_LINE,
            line_width=MUTED_LINE_WIDTH,
            hover=False,
            **{**shared, "legend": False},
        ),
        invert,
    )
    plot = field
    if highlight:
        selected = race_df.loc[race_df["driverId"].isin(highlight)]
        if not selected.empty:
            fg_opts = dict(shared)
            cycle = hv.Cycle(list(HIGHLIGHT_PALETTE))
            emphasized = apply_invert_yaxis(
                selected.hvplot.line(
                    x="lap",
                    y=y,
                    by="driver_name",
                    color=cycle,
                    line_width=HIGHLIGHT_LINE_WIDTH,
                    hover=False,
                    **fg_opts,
                ),
                invert,
            )
            points = apply_invert_yaxis(
                selected.hvplot.scatter(
                    x="lap",
                    y=y,
                    by="driver_name",
                    color=hv.Cycle(list(HIGHLIGHT_PALETTE)),
                    size=8,
                    hover_cols=hover,
                    legend=False,
                ),
                invert,
            )
            plot = field * emphasized * points
    if y == "position_change_from_grid":
        plot = plot * hv.HLine(0).opts(color="grey", line_dash="dotted", line_width=1, tools=[])
    if pit_overlay_df is not None and not pit_overlay_df.empty:
        from src.visualizations.pit_strategy import create_pit_overlay_marks

        plot = plot * create_pit_overlay_marks(pit_overlay_df, y=y)
    return apply_interactive(plot)


def race_trajectory_plot(*args, **kwargs):
    """Alias kept for the Phase 2 stub name."""
    return create_race_trajectory(*args, **kwargs)
