"""Tests for lightweight analysis helpers over Phase 4 tables."""

from src.analysis.circuit_analysis import summarise_circuits
from src.analysis.driver_analysis import summarise_driver_performance
from src.analysis.race_analysis import summarise_race
from src.analysis.strategy_analysis import summarise_pit_strategy


def test_analysis_helpers_filter_without_changing_grain(analytical_tables):
    driver_race = analytical_tables["driver_race_summary"]
    race_id = int(driver_race["raceId"].iloc[0])
    race_rows = summarise_race(driver_race, race_id)
    assert race_rows["raceId"].eq(race_id).all()
    assert len(race_rows) == (driver_race["raceId"] == race_id).sum()

    pits = summarise_pit_strategy(analytical_tables["pit_strategy_summary"], race_id)
    assert pits["raceId"].eq(race_id).all()

    hamilton = summarise_driver_performance(
        analytical_tables["driver_season_summary"], driver_id=1
    )
    assert hamilton["driverId"].eq(1).all()
    assert hamilton["race_year"].is_monotonic_increasing

    circuits = summarise_circuits(analytical_tables["circuit_strategy_summary"])
    assert len(circuits) == len(analytical_tables["circuit_strategy_summary"])
    assert circuits["circuitId"].is_unique
