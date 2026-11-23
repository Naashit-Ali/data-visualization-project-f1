"""RQ3 — Pit-stop timeline and trajectory overlay.

Duration size never uses raw interruption-length ``pit_duration_seconds``.
"""

from __future__ import annotations

from typing import Optional

import hvplot.pandas  # noqa: F401
import pandas as pd

from src.visualizations.prep import (
    PIT_TIMELINE_HOVER,
    assert_single_race,
    require_columns,
    require_non_empty,
)
from src.visualizations.style import (
    PLOT_HEIGHT_TALL,
    PLOT_WIDTH_WIDE,
    PIT_MARKER_SIZE,
    PIT_OVERLAY_SIZE,
    apply_interactive,
    base_opts,
    pop_invert_flag,
)


def create_pit_timeline(
    pit_df: pd.DataFrame,
    *,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH_WIDE,
    height: int = PLOT_HEIGHT_TALL,
):
    """Driver × lap pit-stop marks for one Grand Prix.

    Colour encodes ``pit_duration_category``. Marker size is constant so a
    red-flag hold does not dominate the chart. Hover includes duration and
    ``analysis_pit_duration_seconds`` when present.
    """
    require_columns(pit_df, ["raceId", "driverId", "lap", "driver_name"])
    require_non_empty(pit_df, "Pit timeline has no stops for the selected race.")
    assert_single_race(pit_df)
    hover = [c for c in PIT_TIMELINE_HOVER if c in pit_df.columns]
    if "analysis_pit_duration_seconds" in pit_df.columns:
        hover = hover + ["analysis_pit_duration_seconds"]
    race_name = ""
    if "race_name" in pit_df.columns and "race_year" in pit_df.columns:
        race_name = f"{int(pit_df['race_year'].iloc[0])} {pit_df['race_name'].iloc[0]}  ·  "
    heading = title or f"{race_name}Pit-Stop Timeline"
    color_kw = {}
    if "pit_duration_category" in pit_df.columns:
        color_kw = {"c": "pit_duration_category"}
    opts = base_opts(
        title=heading,
        xlabel="Lap",
        ylabel="Driver",
        width=width,
        height=height,
        legend="right",
    )
    pop_invert_flag(opts)
    plot = pit_df.hvplot.scatter(
        x="lap",
        y="driver_name",
        size=PIT_MARKER_SIZE,
        hover_cols=hover,
        **color_kw,
        **opts,
    )
    return apply_interactive(plot).opts(
        hover_tooltips=[
            ("Driver", "@driver_name"),
            ("Constructor", "@constructor_name"),
            ("Lap", "@lap"),
            ("Stop", "@pit_stop_seq"),
            ("Duration (s)", "@pit_duration_seconds"),
            ("Category", "@pit_duration_category"),
        ]
    )


def create_pit_overlay_marks(
    overlay_df: pd.DataFrame,
    *,
    y: str = "position",
):
    """Scatter marks for pits already joined onto trajectory rows.

    Grain is ``raceId`` × ``driverId`` × ``lap``. This function does not join
    or multiply rows — callers must pass ``prepare_pit_overlay`` output.
    """
    require_columns(overlay_df, ["raceId", "driverId", "lap", y])
    require_non_empty(overlay_df, "Pit overlay has no matching driver-lap rows.")
    hover = [
        c
        for c in (
            "driver_name",
            "lap",
            "pit_stop_seq",
            "pit_duration_category",
            "analysis_pit_duration_seconds",
        )
        if c in overlay_df.columns
    ]
    color_kw = {}
    if "pit_duration_category" in overlay_df.columns:
        color_kw = {"c": "pit_duration_category"}
    return overlay_df.hvplot.scatter(
        x="lap",
        y=y,
        marker="diamond",
        size=PIT_OVERLAY_SIZE,
        hover_cols=hover,
        legend=False,
        tools=["hover"],
        **color_kw,
    )


def overlay_pits_on_trajectory(
    trajectory_plot,
    overlay_df: pd.DataFrame,
    *,
    y: str = "position",
):
    """Compose an existing trajectory with pit marks. Overlay is optional at the call site."""
    return trajectory_plot * create_pit_overlay_marks(overlay_df, y=y)


def pit_strategy_timeline(*args, **kwargs):
    """Alias kept for the Phase 2 stub name."""
    return create_pit_timeline(*args, **kwargs)
