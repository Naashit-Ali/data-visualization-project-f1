"""RQ5 — Driver / constructor historical explorer and era summary.

Raw season points are not accepted as a comparison metric. Field-size context
belongs on the era table, not in a 'greatest' ranking.
"""

from __future__ import annotations

from typing import Optional

import hvplot.pandas  # noqa: F401
import pandas as pd

from src.visualizations.prep import (
    ERA_SUMMARY_METRICS,
    HISTORICAL_CONSTRUCTOR_METRICS,
    HISTORICAL_DRIVER_METRICS,
    MAX_SELECTED_ENTITIES,
    require_columns,
    require_non_empty,
    validate_metric,
)
from src.visualizations.style import (
    HIGHLIGHT_PALETTE,
    PLOT_HEIGHT,
    PLOT_WIDTH,
    PLOT_WIDTH_WIDE,
    apply_invert_yaxis,
    base_opts,
    pop_invert_flag,
)

_ENTITY = {
    "driver": {
        "id": "driverId",
        "name": "driver_name",
        "entries": "race_entries",
        "metrics": HISTORICAL_DRIVER_METRICS,
        "label": "drivers",
    },
    "constructor": {
        "id": "constructorId",
        "name": "constructor_name",
        "entries": "race_count",
        "metrics": HISTORICAL_CONSTRUCTOR_METRICS,
        "label": "constructors",
    },
}

# Position-like metrics: invert so a better (lower) number sits higher.
_INVERT_METRICS = {"average_classified_finish", "average_grid"}


def create_historical_explorer(
    season_df: pd.DataFrame,
    *,
    entity_type: str = "driver",
    metric: str = "average_classified_finish",
    title: Optional[str] = None,
    width: int = PLOT_WIDTH_WIDE,
    height: int = PLOT_HEIGHT,
):
    """Time series for a small prepared selection of drivers or constructors.

    ``season_df`` must already be filtered (``prepare_driver_timeline`` /
    ``prepare_constructor_timeline``). More than six distinct entities is an
    error — this function will not draw a spaghetti plot.
    """
    if entity_type not in _ENTITY:
        from src.visualizations.prep import VisualizationInputError

        raise VisualizationInputError(
            f"entity_type must be 'driver' or 'constructor'; got {entity_type!r}."
        )
    spec = _ENTITY[entity_type]
    metric = validate_metric(metric, spec["metrics"], label=f"{entity_type} metric")
    require_columns(season_df, [spec["name"], "race_year", metric])
    require_non_empty(season_df, "Historical explorer has no season rows.")
    n_entities = int(season_df[spec["name"]].nunique())
    if n_entities > MAX_SELECTED_ENTITIES:
        from src.visualizations.prep import VisualizationInputError

        raise VisualizationInputError(
            f"At most {MAX_SELECTED_ENTITIES} {spec['label']} can be plotted; "
            f"got {n_entities}."
        )
    invert = metric in _INVERT_METRICS
    hover = [
        c
        for c in (spec["name"], "race_year", metric, spec["entries"], "dnf_count", "result_records", "classified_finishes")
        if c in season_df.columns
    ]
    ylabel = metric.replace("_", " ")
    if invert:
        ylabel = f"{ylabel} (lower is better; inverted)"
    heading = title or (
        f"{entity_type.capitalize()} comparison — {metric.replace('_', ' ')}"
    )
    import holoviews as hv

    opts = base_opts(
        title=heading,
        xlabel="Year",
        ylabel=ylabel,
        width=width,
        height=height,
        invert_yaxis=invert,
        legend="right",
    )
    invert_axis = pop_invert_flag(opts)
    return apply_invert_yaxis(
        season_df.hvplot.line(
            x="race_year",
            y=metric,
            by=spec["name"],
            color=hv.Cycle(list(HIGHLIGHT_PALETTE)),
            hover_cols=hover,
            line_width=2.5,
            **opts,
        ),
        invert_axis,
    )


def create_era_summary(
    era_table: pd.DataFrame,
    *,
    metrics: Optional[tuple[str, ...]] = None,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH,
    height: int = 260,
):
    """Decade heatmap plus denominator table.

    DNF rate in ``prepare_era_metric_table`` is entries-weighted
    (``dnf_count / result_records``). Average classified finish is not
    comparable across decades with different field sizes without that context.
    """
    chosen = tuple(metrics) if metrics is not None else ERA_SUMMARY_METRICS
    for metric in chosen:
        validate_metric(metric, ERA_SUMMARY_METRICS, label="era metric")
    require_columns(era_table, ["era", *chosen])
    require_non_empty(era_table, "Era summary has no rows.")
    heading = title or (
        "Era summary (entries-weighted)  ·  "
        "field size differs by decade — not a skill ranking"
    )
    opts = base_opts(
        title=heading,
        xlabel="Metric",
        ylabel="Era",
        width=width,
        height=height,
        legend=False,
        colorbar=True,
    )
    pop_invert_flag(opts)
    heat = era_table.set_index("era")[list(chosen)].hvplot.heatmap(
        cmap="YlOrRd",
        **opts,
    )
    table_cols = [
        c
        for c in (
            "era",
            "n_seasons",
            "result_records",
            "classified_finishes",
            "dnf_count",
            *chosen,
        )
        if c in era_table.columns
    ]
    table = era_table[table_cols].hvplot.table(
        title="Denominators (result records / classified finishes)",
        width=width,
        height=240,
    )
    return heat + table


def create_driver_constructor_explorer(*args, **kwargs):
    """Alias matching the Phase 6 conceptual API name."""
    return create_historical_explorer(*args, **kwargs)
