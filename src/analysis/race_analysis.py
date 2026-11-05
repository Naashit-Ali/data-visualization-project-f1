"""Race-level helpers over Phase 4 analytical tables."""

from __future__ import annotations

import pandas as pd


def summarise_race(driver_race_summary: pd.DataFrame, race_id: int) -> pd.DataFrame:
    """Return the driver-race summary rows for one Grand Prix."""
    return driver_race_summary.loc[driver_race_summary["raceId"] == race_id].copy()


def race_progression_for_race(race_progression: pd.DataFrame, race_id: int) -> pd.DataFrame:
    """Return lap trajectories for one Grand Prix."""
    return race_progression.loc[race_progression["raceId"] == race_id].copy()
