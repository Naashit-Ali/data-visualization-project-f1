"""Prepare analytical tables for visualization experiments.

These helpers filter, sample, order, and label data before plotting. They do
not build Panel widgets, dashboard layout, or final chart functions (Phase 6+).

The stored analytical CSVs are never downsampled on disk. Sampling is only for
rendering a scatter that would otherwise be too dense.
"""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

import pandas as pd

ERA_ORDER: tuple[str, ...] = (
    "1950s",
    "1960s",
    "1970s",
    "1980s",
    "1990s",
    "2000s",
    "2010s",
    "2020s",
)
GRID_GROUP_ORDER: tuple[str, ...] = (
    "front_row",
    "top_5",
    "top_10",
    "midfield",
    "back_of_grid",
)
PIT_COUNT_ORDER: tuple[str, ...] = (
    "no_stop",
    "one_stop",
    "two_stop",
    "three_stop",
    "four_plus_stop",
)
PIT_TIMING_ORDER: tuple[str, ...] = (
    "early",
    "middle",
    "late",
    "no_stop",
)
DURATION_CATEGORY_ORDER: tuple[str, ...] = (
    "normal_service",
    "unusually_long",
    "likely_race_interruption",
)

# P1 is better than P20. Interactive position charts should invert the Y-axis
# so first place appears at the top of the plot.
POSITION_INVERT_YAXIS = True

DEFAULT_SCATTER_MAX_POINTS = 8_000
DEFAULT_TRAJECTORY_MAX_DRIVERS = 8
DEFAULT_COMPARISON_MAX_SERIES = 6
# Highlighted / compared series in Phase 6 plot functions.
MAX_SELECTED_ENTITIES = 6

CIRCUIT_COMPARISON_METRICS: tuple[str, ...] = (
    "median_first_pit_lap",
    "average_pit_stops_per_driver",
    "median_pit_stops_per_driver",
    "median_pit_duration",
    "average_position_change_around_pit",
)
HISTORICAL_DRIVER_METRICS: tuple[str, ...] = (
    "average_grid",
    "average_classified_finish",
    "wins",
    "podiums",
    "dnf_rate",
    "race_entries",
)
HISTORICAL_CONSTRUCTOR_METRICS: tuple[str, ...] = (
    "average_grid",
    "average_classified_finish",
    "wins",
    "podiums",
    "dnf_rate",
    "race_count",
)
ERA_SUMMARY_METRICS: tuple[str, ...] = (
    "dnf_rate",
    "average_grid",
    "average_classified_finish",
)
TRAJECTORY_Y_OPTIONS: tuple[str, ...] = (
    "position",
    "position_change_from_grid",
)
GROUP_BY_ALIASES = {
    "grid_band": "grid_group",
    "grid_group": "grid_group",
    "era": "era",
}

GRID_FINISH_HOVER = (
    "driver_name",
    "constructor_name",
    "race_name",
    "race_year",
    "original_grid",
    "classified_finish_position",
    "position_change",
)
TRAJECTORY_HOVER = (
    "driver_name",
    "constructor_name",
    "lap",
    "position",
    "grid",
    "position_change_from_grid",
)
PIT_TIMELINE_HOVER = (
    "driver_name",
    "constructor_name",
    "lap",
    "pit_stop_seq",
    "pit_duration_seconds",
    "pit_duration_category",
)
CIRCUIT_HOVER = (
    "circuit_name",
    "country_normalized",
    "race_count",
    "driver_race_count",
    "average_pit_stops_per_driver",
    "median_first_pit_lap",
    "sample_size_note",
)
PIT_DURATION_HOVER = (
    "driver_name",
    "constructor_name",
    "race_name",
    "race_year",
    "lap",
    "pit_duration_category",
    "analysis_pit_duration_seconds",
)


class VisualizationInputError(ValueError):
    """Invalid arguments or columns for a visualization prototype."""


def require_columns(df: pd.DataFrame, columns: Sequence[str]) -> None:
    missing = [name for name in columns if name not in df.columns]
    if missing:
        raise VisualizationInputError(f"Missing required columns: {missing}")


def require_non_empty(df: pd.DataFrame, message: str = "No rows to plot.") -> None:
    if df is None or df.empty:
        raise VisualizationInputError(message)


def validate_selected_ids(
    ids: Optional[Iterable[int]] = None,
    *,
    max_n: int = MAX_SELECTED_ENTITIES,
    label: str = "drivers",
) -> list[int]:
    """Return unique integer ids. Raise if the selection exceeds ``max_n``."""
    if ids is None:
        raw_ids: list = []
    elif isinstance(ids, pd.Series):
        raw_ids = ids.tolist()
    else:
        raw_ids = list(ids)
    seen: list[int] = []
    for raw in raw_ids:
        value = int(raw)
        if value not in seen:
            seen.append(value)
    if len(seen) > max_n:
        raise VisualizationInputError(
            f"At most {max_n} {label} can be selected; got {len(seen)}. "
            "Narrow the selection instead of colouring the whole field."
        )
    return seen


def validate_metric(
    metric: str,
    allowed: Sequence[str],
    *,
    label: str = "metric",
) -> str:
    if metric not in allowed:
        raise VisualizationInputError(
            f"Unknown {label} {metric!r}. Allowed: {list(allowed)}"
        )
    return metric


def resolve_group_by(group_by: str) -> str:
    """Map ``grid_band`` / ``era`` aliases onto analytical column names."""
    if group_by not in GROUP_BY_ALIASES:
        raise VisualizationInputError(
            f"Unsupported group_by={group_by!r}. Use 'grid_band' or 'era'."
        )
    return GROUP_BY_ALIASES[group_by]


def ordered_categorical(series: pd.Series, order: Sequence[str]) -> pd.Series:
    """Return an ordered categorical, keeping values outside ``order`` as NA."""
    return pd.Categorical(series, categories=list(order), ordered=True)


def apply_ordered_category(df: pd.DataFrame, column: str, order: Sequence[str]) -> pd.DataFrame:
    out = df.copy()
    out[column] = ordered_categorical(out[column], order)
    return out


def filter_years(
    df: pd.DataFrame,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    year_col: str = "race_year",
) -> pd.DataFrame:
    """Inclusive year filter. ``None`` bounds are left open."""
    out = df
    if year_min is not None:
        out = out.loc[out[year_col] >= year_min]
    if year_max is not None:
        out = out.loc[out[year_col] <= year_max]
    return out.copy()


def filter_era(df: pd.DataFrame, era: Optional[str] = None) -> pd.DataFrame:
    if era is None:
        return df.copy()
    return df.loc[df["era"] == era].copy()


def sample_rows(
    df: pd.DataFrame,
    max_points: Optional[int] = DEFAULT_SCATTER_MAX_POINTS,
    random_state: int = 42,
) -> pd.DataFrame:
    """Return at most ``max_points`` rows. Does not modify the source table."""
    if max_points is None or len(df) <= max_points:
        return df.copy()
    return df.sample(n=int(max_points), random_state=random_state).copy()


def inverted_position_ylim(
    positions: pd.Series,
    pad: float = 0.5,
) -> tuple[float, float]:
    """Return ``(y0, y1)`` so a higher place-number sits lower on the chart.

    Pass the tuple to matplotlib ``ylim`` or hvPlot ``ylim``. Equivalent to
    ``invert_yaxis=True`` when the axis starts at the usual (min, max) limits.
    """
    numeric = pd.to_numeric(positions, errors="coerce").dropna()
    if numeric.empty:
        return (20.5, 0.5)
    y_best = float(numeric.min()) - pad
    y_worst = float(numeric.max()) + pad
    return (y_worst, y_best)


def prepare_grid_finish_scatter(
    grid_finish: pd.DataFrame,
    *,
    era: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    grid_group: Optional[str] = None,
    max_points: Optional[int] = DEFAULT_SCATTER_MAX_POINTS,
    random_state: int = 42,
) -> pd.DataFrame:
    """Filter RQ1 rows and optionally sample for a scatter.

    Distributions (violin/box) should use the unsampled filter, not this helper.
    """
    out = filter_years(grid_finish, year_min=year_min, year_max=year_max)
    out = filter_era(out, era)
    if grid_group is not None:
        out = out.loc[out["grid_group"] == grid_group].copy()
    out = apply_ordered_category(out, "grid_group", GRID_GROUP_ORDER)
    out = apply_ordered_category(out, "era", ERA_ORDER)
    return sample_rows(out, max_points=max_points, random_state=random_state)


def prepare_position_change_distribution(
    grid_finish: pd.DataFrame,
    *,
    era: Optional[str] = None,
    year_min: Optional[int] = None,
    year_max: Optional[int] = None,
    group_col: str = "grid_group",
) -> pd.DataFrame:
    """All matching rows — do not sample distribution charts."""
    out = filter_years(grid_finish, year_min=year_min, year_max=year_max)
    out = filter_era(out, era)
    if group_col == "grid_group":
        out = apply_ordered_category(out, "grid_group", GRID_GROUP_ORDER)
    elif group_col == "era":
        out = apply_ordered_category(out, "era", ERA_ORDER)
    return out


def list_races(driver_race_summary: pd.DataFrame) -> pd.DataFrame:
    """Distinct Grands Prix in year/name order for race pickers."""
    cols = ["raceId", "race_year", "race_name", "circuit_name"]
    present = [c for c in cols if c in driver_race_summary.columns]
    races = (
        driver_race_summary[present]
        .drop_duplicates("raceId")
        .sort_values(["race_year", "race_name", "raceId"])
        .reset_index(drop=True)
    )
    return races


def _top_n_driver_ids(
    frame: pd.DataFrame,
    n: int,
    summary: Optional[pd.DataFrame] = None,
) -> list[int]:
    if summary is None:
        ranking = (
            frame.groupby("driverId", as_index=False)
            .agg(
                classified_finish_position=("classified_finish_position", "first"),
                driver_name=("driver_name", "first"),
            )
        )
    else:
        ranking = summary.loc[summary["raceId"] == frame["raceId"].iloc[0], [
            "driverId",
            "classified_finish_position",
            "driver_name",
        ]].copy()
    ranking["classified_finish_position"] = pd.to_numeric(
        ranking["classified_finish_position"], errors="coerce"
    )
    ranking = ranking.sort_values(
        ["classified_finish_position", "driver_name"],
        na_position="last",
    )
    return ranking["driverId"].head(int(n)).tolist()


def prepare_race_trajectory(
    race_progression: pd.DataFrame,
    race_id: int,
    *,
    driver_ids: Optional[Iterable[int]] = None,
    top_n: Optional[int] = None,
    driver_race_summary: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """Lap rows for one race, optionally restricted to a small driver set.

    Do not pass the full 320k-row table to a plot without this filter.
    ``driver_ids`` wins over ``top_n`` when both are provided.
    """
    out = race_progression.loc[race_progression["raceId"] == int(race_id)].copy()
    if out.empty:
        return out
    selected = None
    if driver_ids is not None:
        selected = [int(d) for d in driver_ids]
    elif top_n is not None:
        selected = _top_n_driver_ids(out, top_n, summary=driver_race_summary)
    if selected is not None:
        out = out.loc[out["driverId"].isin(selected)].copy()
    return out.sort_values(["driver_name", "lap"]).reset_index(drop=True)


def prepare_highlighted_trajectory(
    race_progression: pd.DataFrame,
    race_id: int,
    highlight_driver_ids: Sequence[int],
) -> pd.DataFrame:
    """All drivers in one race, with ``is_highlighted`` for grey/color encoding."""
    out = prepare_race_trajectory(race_progression, race_id)
    highlight = {int(d) for d in highlight_driver_ids}
    out["is_highlighted"] = out["driverId"].isin(highlight)
    return out


def prepare_pit_timeline(
    pit_stop_analysis: pd.DataFrame,
    race_id: int,
) -> pd.DataFrame:
    """Pit-stop marks for one Grand Prix (driver × lap)."""
    out = pit_stop_analysis.loc[pit_stop_analysis["raceId"] == int(race_id)].copy()
    return out.sort_values(["classified_finish_position", "driver_name", "lap"]).reset_index(
        drop=True
    )


def prepare_pit_overlay(
    progression_one_race: pd.DataFrame,
    pits_one_race: pd.DataFrame,
) -> pd.DataFrame:
    """Join pit stops onto matching driver-lap trajectory rows for overlay marks."""
    pit_cols = [
        "raceId",
        "driverId",
        "lap",
        "pit_stop_seq",
        "pit_duration_seconds",
        "pit_duration_category",
        "analysis_pit_duration_seconds",
    ]
    available = [c for c in pit_cols if c in pits_one_race.columns]
    merged = progression_one_race.merge(
        pits_one_race[available],
        on=["raceId", "driverId", "lap"],
        how="inner",
    )
    return merged.reset_index(drop=True)


def prepare_pit_timing_distribution(
    pit_strategy_summary: pd.DataFrame,
    *,
    classified_only: bool = True,
) -> pd.DataFrame:
    """Driver-race first-pit timing, with ordered pit-count categories."""
    out = pit_strategy_summary.copy()
    if classified_only:
        out = out.loc[out["is_classified_finish"]].copy()
    out = apply_ordered_category(out, "pit_count_category", PIT_COUNT_ORDER)
    out = apply_ordered_category(out, "first_pit_timing_band", PIT_TIMING_ORDER)
    return out


def prepare_pit_count_vs_result(
    pit_strategy_summary: pd.DataFrame,
    *,
    classified_only: bool = True,
) -> pd.DataFrame:
    """Association table for pit-count category vs finish / position change.

    ``no_stop`` rows are mostly non-classified; the classified-only default
    avoids treating retirements as a 'zero-stop strategy result'.
    """
    return prepare_pit_timing_distribution(
        pit_strategy_summary, classified_only=classified_only
    )


def prepare_pit_duration_views(pit_stop_analysis: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split normal-service durations from abnormal / interruption stops."""
    pits = pit_stop_analysis.copy()
    pits = apply_ordered_category(pits, "pit_duration_category", DURATION_CATEGORY_ORDER)
    normal = pits.loc[pits["is_valid_for_pit_duration_analysis"]].copy()
    abnormal = pits.loc[~pits["is_valid_for_pit_duration_analysis"]].copy()
    return {"normal": normal, "abnormal": abnormal, "all": pits}


def sample_size_note(race_count: int) -> str:
    n = int(race_count)
    if n <= 0:
        return "no races in window"
    if n == 1:
        return "1 race — interpret with caution"
    if n < 5:
        return f"{n} races — small sample"
    return f"{n} races"


def prepare_circuit_map(circuit_strategy_summary: pd.DataFrame) -> pd.DataFrame:
    """All modern circuits, including ``race_count = 1``. Never drop small samples."""
    out = circuit_strategy_summary.copy()
    out["sample_size_note"] = out["race_count"].map(sample_size_note)
    out["marker_size"] = (out["race_count"].clip(lower=1) ** 0.5) * 8
    return out.reset_index(drop=True)


def prepare_circuit_comparison(
    circuit_strategy_summary: pd.DataFrame,
    sort_by: str = "median_first_pit_lap",
    ascending: bool = True,
) -> pd.DataFrame:
    """Sort by an analytical metric, not an evaluative ranking."""
    out = prepare_circuit_map(circuit_strategy_summary)
    if sort_by not in out.columns:
        raise KeyError(f"Unknown circuit metric: {sort_by}")
    return out.sort_values(sort_by, ascending=ascending, na_position="last").reset_index(
        drop=True
    )


def prepare_driver_timeline(
    driver_season_summary: pd.DataFrame,
    driver_ids: Sequence[int],
    *,
    max_series: int = DEFAULT_COMPARISON_MAX_SERIES,
) -> pd.DataFrame:
    """Season rows for a small driver selection. Rejects spaghetti-scale input."""
    ids = [int(d) for d in driver_ids]
    if len(ids) > max_series:
        raise ValueError(
            f"Driver timeline allows at most {max_series} series; got {len(ids)}. "
            "Select a subset instead of plotting every driver."
        )
    out = driver_season_summary.loc[driver_season_summary["driverId"].isin(ids)].copy()
    out = apply_ordered_category(out, "era", ERA_ORDER)
    return out.sort_values(["driver_name", "race_year"]).reset_index(drop=True)


def prepare_constructor_timeline(
    constructor_season_summary: pd.DataFrame,
    constructor_ids: Sequence[int],
    *,
    max_series: int = DEFAULT_COMPARISON_MAX_SERIES,
) -> pd.DataFrame:
    ids = [int(c) for c in constructor_ids]
    if len(ids) > max_series:
        raise ValueError(
            f"Constructor timeline allows at most {max_series} series; got {len(ids)}."
        )
    out = constructor_season_summary.loc[
        constructor_season_summary["constructorId"].isin(ids)
    ].copy()
    out = apply_ordered_category(out, "era", ERA_ORDER)
    return out.sort_values(["constructor_name", "race_year"]).reset_index(drop=True)


def prepare_era_metric_table(
    season_summary: pd.DataFrame,
    *,
    min_result_records: int = 1,
    result_col: str = "result_records",
) -> pd.DataFrame:
    """Era-level aggregates with explicit denominators.

    DNF rate is entries-weighted: ``dnf_count.sum() / result_records.sum()``.
    Average classified finish is weighted by ``classified_finishes``.
    Raw ``total_points`` is returned as a historical total only — not a
    cross-era ranking metric.
    """
    src = season_summary.loc[season_summary[result_col] >= min_result_records].copy()
    if src.empty:
        return src

    def _weighted_mean(frame: pd.DataFrame, value_col: str, weight_col: str):
        values = pd.to_numeric(frame[value_col], errors="coerce")
        weights = pd.to_numeric(frame[weight_col], errors="coerce")
        mask = values.notna() & weights.notna() & (weights > 0)
        if not mask.any():
            return pd.NA
        return float((values[mask] * weights[mask]).sum() / weights[mask].sum())

    rows = []
    for era, frame in src.groupby("era", observed=False):
        result_records = int(frame[result_col].sum())
        classified_finishes = int(frame["classified_finishes"].sum())
        dnf_count = int(frame["dnf_count"].sum())
        rows.append(
            {
                "era": era,
                "n_seasons": int(len(frame)),
                "result_records": result_records,
                "classified_finishes": classified_finishes,
                "dnf_count": dnf_count,
                "wins": int(frame["wins"].sum()),
                "total_points": float(frame["total_points"].sum()),
                "average_classified_finish": _weighted_mean(
                    frame, "average_classified_finish", "classified_finishes"
                ),
                "average_grid": _weighted_mean(frame, "average_grid", result_col),
                "dnf_rate": (dnf_count / result_records) if result_records else pd.NA,
            }
        )
    out = pd.DataFrame(rows)
    out["era"] = ordered_categorical(out["era"], ERA_ORDER)
    return out.sort_values("era").reset_index(drop=True)


def assert_single_race(df: pd.DataFrame) -> int:
    """Guard for trajectory / pit-timeline inputs."""
    if "raceId" not in df.columns or df.empty:
        raise ValueError("Expected a non-empty frame with raceId.")
    races = df["raceId"].nunique()
    if races != 1:
        raise ValueError(f"Expected one raceId; found {races}.")
    return int(df["raceId"].iloc[0])
