"""RQ3 — Pit timing, stop-count association, and normal-service duration.

Wording is associational. No trendline is added to pit-count vs finish.
"""

from __future__ import annotations

from typing import Optional, Union

import holoviews as hv
import hvplot.pandas  # noqa: F401
import pandas as pd

from src.visualizations.prep import (
    PIT_DURATION_HOVER,
    prepare_pit_duration_views,
    require_columns,
    require_non_empty,
    validate_metric,
)
from src.visualizations.style import (
    PLOT_HEIGHT,
    PLOT_WIDTH,
    apply_interactive,
    apply_invert_yaxis,
    base_opts,
    count_note,
    pop_invert_flag,
)

TIMING_Y_OPTIONS = ("first_pit_lap_fraction", "pit_lap_fraction", "first_pit_lap")


def create_pit_timing_distribution(
    df: pd.DataFrame,
    *,
    y: str = "first_pit_lap_fraction",
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """First-pit timing (or pit-lap fraction) by approved stop-count category.

    ``no_stop`` rows have no timing fraction and are omitted from the box plot.
    They remain rare among classified finishes.
    """
    y = validate_metric(y, TIMING_Y_OPTIONS, label="timing axis")
    require_columns(df, [y, "pit_count_category"])
    plotted = df.dropna(subset=[y]).copy()
    require_non_empty(plotted, "Pit timing distribution has no rows with a valid fraction.")
    heading = title or (
        "Pit Timing by Stop-Count Category  ·  "
        f"{count_note(len(plotted), 'driver-races with a recorded first pit')}"
    )
    ylabel = {
        "first_pit_lap_fraction": "First pit as a fraction of race length",
        "pit_lap_fraction": "Pit lap as a fraction of race length",
        "first_pit_lap": "First pit lap",
    }[y]
    opts = base_opts(
        title=heading,
        xlabel="Pit-stop count category",
        ylabel=ylabel,
        width=width,
        height=height,
    )
    pop_invert_flag(opts)
    return apply_interactive(
        plotted.hvplot.box(
            y=y,
            by="pit_count_category",
            hover_cols=[y],
            **opts,
        )
    )


def create_pit_count_vs_finish(
    df: pd.DataFrame,
    *,
    invert_yaxis: bool = True,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """Association between pit-count category and classified finish.

    Classified finishes only. No regression / trend line.
    """
    require_columns(df, ["pit_count_category", "classified_finish_position"])
    plotted = df
    if "is_classified_finish" in df.columns:
        plotted = df.loc[df["is_classified_finish"]].copy()
    require_non_empty(plotted, "Pit-count vs finish has no classified rows.")
    heading = title or (
        "Pit-Stop Count and Classified Finish  ·  "
        f"{count_note(len(plotted), 'classified driver-races')}"
    )
    opts = base_opts(
        title=heading,
        xlabel="Pit-stop count category",
        ylabel="Classified Finishing Position",
        width=width,
        height=height,
        invert_yaxis=invert_yaxis,
    )
    invert = pop_invert_flag(opts)
    return apply_interactive(
        apply_invert_yaxis(
            plotted.hvplot.box(
                y="classified_finish_position",
                by="pit_count_category",
                hover_cols=["classified_finish_position"],
                **opts,
            ),
            invert,
        )
    )


def create_pit_duration_distribution(
    pit_df: Union[pd.DataFrame, dict],
    *,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """Normal-service duration histogram plus an interruption-count caption.

    Uses ``analysis_pit_duration_seconds`` only. Raw ``pit_duration_seconds``
    is not plotted, so 40-minute holds cannot stretch the axis.
    """
    if isinstance(pit_df, dict):
        views = pit_df
    else:
        require_columns(pit_df, ["analysis_pit_duration_seconds", "is_valid_for_pit_duration_analysis"])
        views = prepare_pit_duration_views(pit_df)
    normal = views["normal"]
    abnormal = views.get("abnormal", normal.iloc[0:0])
    require_non_empty(normal, "No normal-service pit durations to plot.")
    n_abn = 0 if abnormal is None else len(abnormal)
    heading = title or (
        "Normal-Service Pit Duration (≤ 60s)  ·  "
        f"{count_note(len(normal), 'stops')}"
        f"  ·  {n_abn:,} excluded as unusually long / interruption"
    )
    hover = [c for c in PIT_DURATION_HOVER if c in normal.columns]
    opts = base_opts(
        title=heading,
        xlabel="Analysis pit duration (seconds)",
        ylabel="Stops",
        width=width,
        height=height,
    )
    pop_invert_flag(opts)
    hist = apply_interactive(
        normal.hvplot.hist(
            y="analysis_pit_duration_seconds",
            bins=40,
            hover_cols=hover,
            **opts,
        )
    )
    if n_abn == 0:
        return hist
    summary = pd.DataFrame(
        {
            "pit_duration_category": abnormal["pit_duration_category"].astype(str)
            if "pit_duration_category" in abnormal.columns
            else ["abnormal"] * n_abn,
        }
    )
    counts = (
        summary["pit_duration_category"]
        .value_counts()
        .rename_axis("pit_duration_category")
        .reset_index(name="n")
    )
    table = hv.Table(counts, ["pit_duration_category", "n"], label="Excluded from the histogram")
    return hist + table


def strategy_distribution_plot(*args, **kwargs):
    """Alias kept for the Phase 2 stub name — pit timing distribution."""
    return create_pit_timing_distribution(*args, **kwargs)
