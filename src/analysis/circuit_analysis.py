"""Circuit-level helpers over Phase 4 analytical tables."""

from __future__ import annotations

import pandas as pd


def summarise_circuits(circuit_strategy_summary: pd.DataFrame) -> pd.DataFrame:
    """Return the modern circuit comparison table (already one row per circuit)."""
    return circuit_strategy_summary.copy()
