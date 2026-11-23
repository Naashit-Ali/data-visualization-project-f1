"""RQ4 — Circuit point map and ordered comparison.

The dataset has latitude/longitude only. This is a point map, not track outlines.
Geographic position is not treated as a cause of strategy.
"""

from __future__ import annotations

from typing import Optional

import hvplot.pandas  # noqa: F401
import numpy as np
import pandas as pd

from src.visualizations.prep import (
    CIRCUIT_COMPARISON_METRICS,
    CIRCUIT_HOVER,
    require_columns,
    require_non_empty,
    sample_size_note,
    validate_metric,
)
from src.visualizations.style import (
    CIRCUIT_SIZE_MIN,
    MAP_HEIGHT,
    MAP_WIDTH,
    PLOT_HEIGHT_TALL,
    PLOT_WIDTH,
    apply_interactive,
    base_opts,
    pop_invert_flag,
)


def _with_sample_size(df: pd.DataFrame, min_race_count: Optional[int]) -> pd.DataFrame:
    require_columns(df, ["circuit_name", "latitude", "longitude", "race_count"])
    out = df.copy()
    if min_race_count is not None:
        out = out.loc[out["race_count"] >= int(min_race_count)].copy()
    require_non_empty(out, "Circuit view has no rows after the sample-size filter.")
    if "sample_size_note" not in out.columns:
        out["sample_size_note"] = out["race_count"].map(sample_size_note)
    # Keep n=1 visible: floor the pixel size, then scale gently with race_count.
    out["marker_size"] = CIRCUIT_SIZE_MIN + 4.0 * np.sqrt(out["race_count"].clip(lower=1))
    return out.reset_index(drop=True)


def create_circuit_map(
    df: pd.DataFrame,
    *,
    min_race_count: Optional[int] = None,
    title: Optional[str] = None,
    width: int = MAP_WIDTH,
    height: int = MAP_HEIGHT,
):
    """GeoViews point map. Colour = median first pit lap; size = race count.

    ``min_race_count`` defaults to ``None`` (all circuits, including n = 1).
    """
    mapped = _with_sample_size(df, min_race_count)
    require_columns(mapped, ["median_first_pit_lap", "average_pit_stops_per_driver"])
    if not mapped["latitude"].between(-90, 90).all():
        raise ValueError("Circuit latitudes must lie in [-90, 90].")
    if not mapped["longitude"].between(-180, 180).all():
        raise ValueError("Circuit longitudes must lie in [-180, 180].")
    hover = list(
        dict.fromkeys(
            [c for c in CIRCUIT_HOVER if c in mapped.columns]
            + ["marker_size", "median_first_pit_lap"]
        )
    )
    heading = title or (
        "Modern Grand Prix Circuits  ·  "
        "colour = median first pit lap; size = race count  ·  "
        "location is not a cause of strategy"
    )
    import geoviews as gv
    import geoviews.tile_sources as gvts

    points = gv.Points(
        mapped,
        kdims=["longitude", "latitude"],
        vdims=hover,
    ).opts(
        size="marker_size",
        color="median_first_pit_lap",
        cmap="Viridis",
        colorbar=True,
        tools=["hover", "wheel_zoom", "pan", "reset"],
        width=width,
        height=height,
        title=heading,
        hover_tooltips=[
            ("Circuit", "@circuit_name"),
            ("Country", "@country_normalized"),
            ("Races", "@race_count"),
            ("Driver-races", "@driver_race_count"),
            ("Avg stops", "@average_pit_stops_per_driver"),
            ("Median first pit lap", "@median_first_pit_lap"),
        ],
    )
    # OSM tiles are public. CartoLight now watermarks "API KEY REQUIRED".
    tiles = gvts.OSM().opts(default_tools=[], tools=["wheel_zoom", "pan", "reset"])
    return apply_interactive(tiles * points)


def create_circuit_comparison(
    df: pd.DataFrame,
    *,
    metric: str = "median_first_pit_lap",
    min_race_count: Optional[int] = None,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT_TALL,
):
    """Dot plot of circuits ordered by a selected analytical metric.

    Ordering is an analytical sort, not a ranking of 'best' circuits.
    """
    metric = validate_metric(metric, CIRCUIT_COMPARISON_METRICS, label="circuit metric")
    mapped = _with_sample_size(df, min_race_count)
    require_columns(mapped, [metric])
    ordered = mapped.sort_values(metric, ascending=True, na_position="last")
    hover = [c for c in CIRCUIT_HOVER if c in ordered.columns]
    heading = title or f"Circuit Comparison by Selected Metric ({metric})"
    opts = base_opts(
        title=heading,
        xlabel=metric.replace("_", " "),
        ylabel="Circuit",
        width=width,
        height=height,
        legend=False,
        colorbar=True,
    )
    pop_invert_flag(opts)
    return apply_interactive(
        ordered.hvplot.scatter(
            x=metric,
            y="circuit_name",
            s="marker_size",
            c="race_count",
            cmap="Blues",
            hover_cols=hover,
            **opts,
        )
    )


def circuit_map(*args, **kwargs):
    """Alias kept for the Phase 2 stub name."""
    return create_circuit_map(*args, **kwargs)
