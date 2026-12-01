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
    PLOT_WIDTH_WIDE,
    apply_interactive,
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

_ERA_METRIC_LABELS = {
    "dnf_rate": "DNF rate",
    "average_grid": "Avg. grid",
    "average_classified_finish": "Avg. classified finish",
}
_ERA_TABLE_LABELS = {
    "era": "era",
    "n_seasons": "seasons",
    "result_records": "results",
    "classified_finishes": "classified",
    "dnf_count": "DNFs",
    "dnf_rate": "DNF rate",
    "average_grid": "avg grid",
    "average_classified_finish": "avg finish",
}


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
    lines = apply_invert_yaxis(
        season_df.hvplot.line(
            x="race_year",
            y=metric,
            by=spec["name"],
            color=hv.Cycle(list(HIGHLIGHT_PALETTE)),
            hover=False,
            line_width=2.5,
            **opts,
        ),
        invert_axis,
    )
    points = apply_invert_yaxis(
        season_df.hvplot.scatter(
            x="race_year",
            y=metric,
            by=spec["name"],
            color=hv.Cycle(list(HIGHLIGHT_PALETTE)),
            size=8,
            hover_cols=hover,
            legend=False,
        ),
        invert_axis,
    )
    return apply_interactive(lines * points).opts(
        show_grid=True,
        gridstyle={
            "grid_line_color": "#d6d3d1",
            "grid_line_alpha": 0.85,
            "grid_line_width": 1,
        },
    )


def create_era_summary(
    era_table: pd.DataFrame,
    *,
    metrics: Optional[tuple[str, ...]] = None,
    title: Optional[str] = None,
    width: int = PLOT_WIDTH_WIDE,
    height: int = 380,
):
    """Decade heatmap plus denominator table.

    DNF rate in ``prepare_era_metric_table`` is entries-weighted
    (``dnf_count / result_records``). Average classified finish is not
    comparable across decades with different field sizes without that context.
    Colour is scaled **within each metric** so DNF rate (0–1) is not plotted
    on the same scale as average finish (~6–13).
    """
    chosen = tuple(metrics) if metrics is not None else ERA_SUMMARY_METRICS
    for metric in chosen:
        validate_metric(metric, ERA_SUMMARY_METRICS, label="era metric")
    require_columns(era_table, ["era", *chosen])
    require_non_empty(era_table, "Era summary has no rows.")
    heading = title or (
        "Era summary (colour scaled within each metric)  ·  "
        "field size differs by decade — not a skill ranking"
    )
    extra = [
        c
        for c in ("n_seasons", "result_records", "classified_finishes", "dnf_count")
        if c in era_table.columns
    ]
    long = era_table.melt(
        id_vars=["era", *extra],
        value_vars=list(chosen),
        var_name="metric",
        value_name="value",
    )
    labels = [_ERA_METRIC_LABELS.get(m, m.replace("_", " ")) for m in chosen]
    long["metric_label"] = pd.Categorical(
        long["metric"].map(lambda m: _ERA_METRIC_LABELS.get(m, m.replace("_", " "))),
        categories=labels,
        ordered=True,
    )
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["color_value"] = long.groupby("metric", observed=False)["value"].transform(
        _within_metric_scale
    )
    heat = long.hvplot.heatmap(
        x="metric_label",
        y="era",
        C="color_value",
        hover_cols=["value", "result_records", "classified_finishes", "n_seasons"],
        clim=(0, 1),
        cmap="YlOrRd",
        colorbar=True,
        clabel="Low → high within metric",
        width=width,
        height=height,
        title=heading,
        xlabel="",
        ylabel="Era",
        tools=["hover"],
        rot=0,
    ).opts(
        invert_yaxis=True,
        toolbar="right",
        fontsize={
            "title": "13pt",
            "labels": "11pt",
            "xticks": "10pt",
            "yticks": "10pt",
        },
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
    shown = era_table[table_cols].copy()
    if "dnf_rate" in shown.columns:
        shown["dnf_rate"] = pd.to_numeric(shown["dnf_rate"], errors="coerce").round(3)
    for col in ("average_grid", "average_classified_finish"):
        if col in shown.columns:
            shown[col] = pd.to_numeric(shown[col], errors="coerce").round(2)
    shown = shown.rename(
        columns={c: _ERA_TABLE_LABELS.get(c, c.replace("_", " ")) for c in shown.columns}
    )
    table = shown.hvplot.table(
        title="Denominators (result records / classified finishes)",
        width=max(width, 980),
        height=max(300, 56 + 30 * len(shown)),
    )
    return (heat + table).cols(1)


def _within_metric_scale(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    low, high = values.min(), values.max()
    if pd.isna(low) or pd.isna(high) or high == low:
        return pd.Series(0.5, index=series.index)
    return (values - low) / (high - low)


def create_driver_constructor_explorer(*args, **kwargs):
    """Alias matching the Phase 6 conceptual API name."""
    return create_historical_explorer(*args, **kwargs)
