"""Load and catalogue processed tables for the dashboard.

CSVs are read once. View builders receive DataFrames and must not reload files.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable, Optional

import pandas as pd

from src.config import ANALYSIS_READY_TABLES
from src.visualizations.prep import MAX_SELECTED_ENTITIES, list_races

ALL_ERAS_LABEL = "All eras"

DEFAULT_RACE_YEAR = 2024
DEFAULT_RACE_NAME = "Abu Dhabi Grand Prix"
DEFAULT_HIGHLIGHT_N = 4
DEFAULT_ERA = ALL_ERAS_LABEL
DEFAULT_GROUP_BY = "grid_band"
DEFAULT_Y_MODE = "position"
DEFAULT_SHOW_PIT_OVERLAY = True
DEFAULT_CIRCUIT_METRIC = "median_first_pit_lap"
DEFAULT_MIN_RACE_COUNT = 0
DEFAULT_ENTITY_TYPE = "driver"
DEFAULT_HISTORICAL_METRIC = "dnf_rate"
# Hamilton, Alonso, Verstappen — a demo selection, not a ranking.
DEFAULT_DRIVER_IDS = (1, 4, 830)
# Ferrari, Mercedes, Red Bull — a demo selection, not a ranking.
DEFAULT_CONSTRUCTOR_IDS = (6, 131, 9)

GRID_BAND_NOTES = (
    "Front row: grid 1–2. Top 5: 3–5. Top 10: 6–10. "
    "Midfield: 11–15. Back of grid: 16+."
)


@lru_cache(maxsize=1)
def load_dashboard_tables() -> dict[str, pd.DataFrame]:
    """Load analytical CSVs once. Views must not call this on every widget event."""
    from src.data.loader import load_processed_table

    return {name: load_processed_table(name) for name in ANALYSIS_READY_TABLES}


def clear_dashboard_table_cache() -> None:
    load_dashboard_tables.cache_clear()


def resolve_default_race_id(driver_race: pd.DataFrame) -> int:
    """Prefer 2024 Abu Dhabi; otherwise the latest modern race with recorded laps."""
    match = driver_race.loc[
        (driver_race["race_year"] == DEFAULT_RACE_YEAR)
        & (driver_race["race_name"] == DEFAULT_RACE_NAME)
    ]
    if not match.empty:
        return int(match["raceId"].iloc[0])
    modern = driver_race.loc[driver_race["n_laps_recorded"] > 1]
    if modern.empty:
        modern = driver_race
    latest = modern.sort_values(["race_year", "raceId"]).iloc[-1]
    return int(latest["raceId"])


def default_highlight_ids(
    driver_race: pd.DataFrame,
    race_id: int,
    n: int = DEFAULT_HIGHLIGHT_N,
) -> list[int]:
    """Classified finishers first, then remaining drivers, capped at ``n`` (≤ 6)."""
    n = min(int(n), MAX_SELECTED_ENTITIES)
    rows = driver_race.loc[driver_race["raceId"] == int(race_id)].copy()
    if rows.empty:
        return []
    rows["classified_finish_position"] = pd.to_numeric(
        rows["classified_finish_position"], errors="coerce"
    )
    rows = rows.sort_values(
        ["classified_finish_position", "driver_name"], na_position="last"
    )
    return [int(i) for i in rows["driverId"].head(n).tolist()]


def race_label(year: int, name: str) -> str:
    return f"{int(year)} — {name}"


def race_option_map(driver_race: pd.DataFrame) -> dict[str, int]:
    races = list_races(driver_race)
    return {
        race_label(row.race_year, row.race_name): int(row.raceId)
        for row in races.itertuples(index=False)
    }


def race_label_for_id(driver_race: pd.DataFrame, race_id: int) -> str:
    rows = driver_race.loc[driver_race["raceId"] == int(race_id)]
    if rows.empty:
        return f"Race {race_id}"
    row = rows.iloc[0]
    return race_label(row["race_year"], row["race_name"])


def drivers_in_race(driver_race: pd.DataFrame, race_id: int) -> dict[str, int]:
    rows = driver_race.loc[driver_race["raceId"] == int(race_id)].sort_values(
        ["classified_finish_position", "driver_name"], na_position="last"
    )
    mapping: dict[str, int] = {}
    for row in rows.itertuples(index=False):
        mapping[str(row.driver_name)] = int(row.driverId)
    return mapping


def driver_names_for_ids(
    driver_race: pd.DataFrame, race_id: int, driver_ids: Iterable[int]
) -> list[str]:
    mapping = {v: k for k, v in drivers_in_race(driver_race, race_id).items()}
    return [mapping[int(i)] for i in driver_ids if int(i) in mapping]


def entity_option_map(
    season: pd.DataFrame,
    *,
    id_col: str,
    name_col: str,
    weight_col: Optional[str] = None,
) -> dict[str, int]:
    """Name → id, frequent entities first so selectors stay usable."""
    frame = season[[id_col, name_col]].drop_duplicates()
    if weight_col and weight_col in season.columns:
        weights = season.groupby(id_col)[weight_col].sum()
        frame = frame.assign(_w=frame[id_col].map(weights)).sort_values(
            ["_w", name_col], ascending=[False, True]
        )
    else:
        frame = frame.sort_values(name_col)
    return {str(row[name_col]): int(row[id_col]) for _, row in frame.iterrows()}


def enforce_selection_cap(
    ids: Optional[Iterable[int]],
    *,
    max_n: int = MAX_SELECTED_ENTITIES,
    label: str = "drivers",
) -> tuple[list[int], str]:
    """Keep the first ``max_n`` unique ids. Report if extras were dropped."""
    seen: list[int] = []
    for raw in ids or []:
        value = int(raw)
        if value not in seen:
            seen.append(value)
    if len(seen) > max_n:
        kept = seen[:max_n]
        return (
            kept,
            f"At most {max_n} {label} can be selected. Extra selections were ignored.",
        )
    return seen, ""
