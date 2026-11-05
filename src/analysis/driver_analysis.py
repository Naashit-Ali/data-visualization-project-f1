"""Driver and constructor helpers over Phase 4 analytical tables."""

from __future__ import annotations

import pandas as pd


def summarise_driver_performance(
    driver_season_summary: pd.DataFrame,
    driver_id: int,
) -> pd.DataFrame:
    """Return season rows for one driver, ordered by year."""
    out = driver_season_summary.loc[driver_season_summary["driverId"] == driver_id].copy()
    return out.sort_values("race_year")


def summarise_constructor_performance(
    constructor_season_summary: pd.DataFrame,
    constructor_id: int,
) -> pd.DataFrame:
    """Return season rows for one constructor, ordered by year."""
    out = constructor_season_summary.loc[
        constructor_season_summary["constructorId"] == constructor_id
    ].copy()
    return out.sort_values("race_year")
