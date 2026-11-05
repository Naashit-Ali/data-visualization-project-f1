"""Pit-stop strategy helpers over Phase 4 analytical tables.

Tyre compounds are not inferred.
"""

from __future__ import annotations

import pandas as pd


def summarise_pit_strategy(
    pit_strategy_summary: pd.DataFrame,
    race_id: int,
) -> pd.DataFrame:
    """Return driver-race pit profiles for one Grand Prix."""
    return pit_strategy_summary.loc[pit_strategy_summary["raceId"] == race_id].copy()
