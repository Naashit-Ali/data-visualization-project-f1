"""RQ1 — Grid vs classified finish explorer.

Functions accept prepared DataFrames. They do not load CSVs, own Panel widgets,
or keep filter state.
"""

from __future__ import annotations

from typing import Optional

import holoviews as hv
import hvplot.pandas  # noqa: F401
import numpy as np
import pandas as pd

from src.visualizations.prep import (
    GRID_FINISH_HOVER,
    require_columns,
    require_non_empty,
    resolve_group_by,
)
from src.visualizations.style import (
    CHANGE_CLIM,
    CHANGE_CMAP,
    PLOT_HEIGHT,
    PLOT_WIDTH,
    SCATTER_ALPHA,
    SCATTER_SIZE,
    apply_interactive,
    apply_invert_yaxis,
    base_opts,
    count_note,
    pop_invert_flag,
)


def _integer_position_ticks(plot, _element):
    """Keep axis ticks on whole grid/finish slots when the user zooms."""
    from bokeh.models import PrintfTickFormatter, SingleIntervalTicker

    fig = plot.state
    ticker = SingleIntervalTicker(interval=1, num_minor_ticks=0)
    formatter = PrintfTickFormatter(format="%d")
    fig.xaxis.ticker = ticker
    fig.yaxis.ticker = ticker
    fig.xaxis.formatter = formatter
    fig.yaxis.formatter = formatter


def create_grid_finish_plot(
    df: pd.DataFrame,
    *,
    invert_yaxis: bool = True,
    color_by_change: bool = False,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """Scatter of starting grid vs classified finishing position.

    Y-axis inversion (default on) puts P1 at the top so better finishes sit
    higher, matching F1 position semantics. The diagonal is still
    ``grid = finish``. Colour by ``position_change`` is optional — a diverging
    red/green scale (losses / gains), not a rainbow.
    """
    require_columns(df, ["original_grid", "classified_finish_position"])
    require_non_empty(df, "Grid vs finish scatter has no rows.")
    hover = [c for c in GRID_FINISH_HOVER if c in df.columns]
    n = len(df)
    heading = title or (
        "Starting Grid and Classified Finish  ·  "
        f"{count_note(n, 'classified results')}"
    )
    opts = base_opts(
        title=heading,
        xlabel="Starting Grid Position",
        ylabel="Classified Finishing Position (P1 at top)",
        width=width,
        height=height,
        invert_yaxis=invert_yaxis,
        colorbar=color_by_change,
    )
    invert = pop_invert_flag(opts)
    # Plot the true integer grid and finish. Same (grid, finish) pairs share a
    # pixel; transparency shows how many results sit there.
    scatter_kwargs = dict(
        x="original_grid",
        y="classified_finish_position",
        alpha=SCATTER_ALPHA,
        size=SCATTER_SIZE,
        hover_cols=hover,
        padding=0.04,
        **opts,
    )
    if color_by_change and "position_change" in df.columns:
        scatter_kwargs.update(
            c="position_change",
            cmap=CHANGE_CMAP,
            clim=CHANGE_CLIM,
        )
    scatter = apply_invert_yaxis(df.hvplot.scatter(**scatter_kwargs), invert)
    scatter = scatter.opts(
        hover_tooltips=[
            ("Driver", "@driver_name"),
            ("Constructor", "@constructor_name"),
            ("Race", "@race_name"),
            ("Year", "@race_year"),
            ("Grid", "@original_grid"),
            ("Finish", "@classified_finish_position"),
            ("Places gained", "@position_change"),
        ]
    )
    max_pos = int(
        max(df["original_grid"].max(), df["classified_finish_position"].max())
    )
    max_pos = max(max_pos, 1)
    diagonal = hv.Curve(
        (np.arange(1, max_pos + 1), np.arange(1, max_pos + 1)),
        "original_grid",
        "classified_finish_position",
        label="grid = finish",
    ).opts(color="grey", line_dash="dashed", line_width=1.5, tools=[], default_tools=[])
    return apply_interactive(
        (scatter * diagonal).opts(
            legend_position="top_left",
            hooks=[_integer_position_ticks],
        )
    )


def grid_finish_scatter(*args, **kwargs):
    """Alias kept for the Phase 2 stub name."""
    return create_grid_finish_plot(*args, **kwargs)


def create_position_change_distribution(
    df: pd.DataFrame,
    *,
    group_by: str = "grid_band",
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """Box plot of ``position_change`` grouped by grid band or era.

    Box plots are used instead of violins (SciPy is not a dependency).
    """
    column = resolve_group_by(group_by)
    require_columns(df, ["position_change", column])
    require_non_empty(df, "Position-change distribution has no rows.")
    heading = title or (
        f"Position Change by {column.replace('_', ' ')}  ·  "
        f"{count_note(len(df), 'classified results')}"
    )
    opts = base_opts(
        title=heading,
        xlabel=column.replace("_", " "),
        ylabel="Position change (grid − finish; + = gained)",
        width=width,
        height=height,
    )
    pop_invert_flag(opts)
    return apply_interactive(
        df.hvplot.box(
            y="position_change",
            by=column,
            hover_cols=["position_change"],
            **opts,
        )
    )


def create_grid_band_finish_distribution(
    df: pd.DataFrame,
    *,
    invert_yaxis: bool = True,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
):
    """Classified-finish distributions for the five disjoint grid bands."""
    require_columns(df, ["grid_group", "classified_finish_position"])
    require_non_empty(df, "Grid-band finish distribution has no rows.")
    heading = title or (
        "Classified Finish by Starting Grid Band  ·  "
        f"{count_note(len(df), 'classified results')}"
    )
    opts = base_opts(
        title=heading,
        xlabel="Starting grid band",
        ylabel="Classified Finishing Position",
        width=width,
        height=height,
        invert_yaxis=invert_yaxis,
    )
    invert = pop_invert_flag(opts)
    return apply_interactive(
        apply_invert_yaxis(
            df.hvplot.box(
                y="classified_finish_position",
                by="grid_group",
                hover_cols=["classified_finish_position"],
                **opts,
            ),
            invert,
        )
    )
