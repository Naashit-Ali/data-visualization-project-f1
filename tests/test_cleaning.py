"""Phase 3 cleaning, grain, and flag tests."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src.config import (
    ALL_TABLES,
    MODERN_YEAR_MAX,
    MODERN_YEAR_MIN,
    ORIGINAL_DATASET_DIR,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
)
from src.data.cleaning import run_cleaning_pipeline
from src.data.loader import load_processed_table, raw_csv_path
from src.data.validation import (
    duplicate_key_count,
    has_integrity_failures,
    orphan_ids,
    validate_all,
)


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _raw_snapshots() -> dict:
    snapshots = {}
    for table in ALL_TABLES:
        for folder, label in ((ORIGINAL_DATASET_DIR, "original"), (RAW_DATA_DIR, "raw")):
            path = folder / f"{table}.csv"
            snapshots[f"{label}:{table}"] = (path.stat().st_size, _file_digest(path))
    return snapshots


def test_validation_finds_no_integrity_errors(raw_tables):
    report = validate_all(raw_tables)
    assert has_integrity_failures(report) is False


def test_foreign_keys_have_no_orphans(raw_tables):
    results = raw_tables["results"]
    assert orphan_ids(results, "raceId", raw_tables["races"], "raceId").empty
    assert orphan_ids(results, "driverId", raw_tables["drivers"], "driverId").empty
    assert orphan_ids(results, "constructorId", raw_tables["constructors"], "constructorId").empty
    assert orphan_ids(results, "statusId", raw_tables["status"], "statusId").empty
    assert orphan_ids(raw_tables["pit_stops"], "raceId", raw_tables["races"], "raceId").empty
    assert orphan_ids(raw_tables["lap_times"], "driverId", raw_tables["drivers"], "driverId").empty


def test_cleaning_preserves_source_row_counts(raw_tables, cleaned_tables):
    assert len(cleaned_tables["races_clean"]) == len(raw_tables["races"])
    assert len(cleaned_tables["results_clean"]) == len(raw_tables["results"])
    assert len(cleaned_tables["lap_times_clean"]) == len(raw_tables["lap_times"])
    assert len(cleaned_tables["pit_stops_clean"]) == len(raw_tables["pit_stops"])
    assert len(cleaned_tables["drivers_clean"]) == len(raw_tables["drivers"])
    assert len(cleaned_tables["circuits_clean"]) == len(raw_tables["circuits"])
    assert len(cleaned_tables["qualifying_clean"]) == len(raw_tables["qualifying"])


def test_processed_grains(cleaned_tables):
    races = cleaned_tables["races_clean"]
    results = cleaned_tables["results_clean"]
    laps = cleaned_tables["lap_times_clean"]
    pits = cleaned_tables["pit_stops_clean"]
    grid = cleaned_tables["grid_finish_analysis"]

    assert duplicate_key_count(races, ["raceId"]) == 0
    assert duplicate_key_count(results, ["resultId"]) == 0
    assert duplicate_key_count(laps, ["raceId", "driverId", "lap"]) == 0
    assert duplicate_key_count(pits, ["raceId", "driverId", "stop"]) == 0
    assert duplicate_key_count(grid, ["raceId", "driverId"]) == 0
    # Historical shared drives remain in the main results table.
    assert duplicate_key_count(results, ["raceId", "driverId"]) > 0


def test_race_dates_parse(cleaned_tables):
    races = cleaned_tables["races_clean"]
    assert races["race_date"].notna().all()
    assert (races["race_year"] == races["race_date"].dt.year).all()
    assert races["race_year"].min() == 1950
    assert races["race_year"].max() == 2024


def test_modern_and_historical_windows(cleaned_tables):
    races = cleaned_tables["races_clean"]
    modern = races["is_modern_strategy_window"]
    assert races.loc[modern, "race_year"].min() == MODERN_YEAR_MIN
    assert races.loc[modern, "race_year"].max() == MODERN_YEAR_MAX
    assert races["is_historical_window"].all()
    assert modern.sum() == (races["race_year"].between(2011, 2024)).sum()


def test_grid_zero_classification_modern_examples(cleaned_tables):
    results = cleaned_tables["results_clean"]
    sainz = results[
        (results["race_year"] == 2015)
        & (results["race_name"] == "Monaco Grand Prix")
        & (results["original_grid"] == 0)
        & (results["classified_finish_position"] == 10)
    ]
    assert len(sainz) == 1
    assert sainz["grid_start_type"].iloc[0] == "pit_lane_or_zero_start"
    assert not sainz["is_valid_for_grid_finish_analysis"].iloc[0]

    dnq = results[
        (results["race_year"] == 2011)
        & (results["race_name"] == "Australian Grand Prix")
        & (results["original_grid"] == 0)
        & (results["finish_status_category"] == "did_not_qualify")
    ]
    assert len(dnq) >= 1
    assert (dnq["grid_start_type"] == "non_starter_or_unclassified").all()

    normal = results[(results["original_grid"] >= 1) & results["is_classified_finish"]]
    assert (normal["grid_start_type"] == "normal_grid").all()


def test_position_not_replaced_by_position_order(cleaned_tables, raw_tables):
    cleaned = cleaned_tables["results_clean"]
    raw = raw_tables["results"]
    merged = cleaned[["resultId", "classified_finish_position", "positionOrder"]].merge(
        raw[["resultId", "position", "positionOrder"]],
        on="resultId",
        suffixes=("_clean", "_raw"),
    )
    classified_raw = merged["position"].notna()
    assert (
        merged.loc[classified_raw, "classified_finish_position"]
        == merged.loc[classified_raw, "position"]
    ).all()
    # positionOrder remains a separate ranking field.
    assert merged["positionOrder_clean"].equals(merged["positionOrder_raw"])


def test_shared_drives_are_preserved_but_excluded_from_grid_finish(cleaned_tables):
    results = cleaned_tables["results_clean"]
    shared = results[results["is_shared_drive"]]
    assert not shared.empty
    assert shared["race_year"].max() <= 1978
    assert not shared["is_valid_for_grid_finish_analysis"].any()
    grid = cleaned_tables["grid_finish_analysis"]
    assert duplicate_key_count(grid, ["raceId", "driverId"]) == 0
    assert grid["original_grid"].ge(1).all()
    assert grid["classified_finish_position"].notna().all()


def test_pit_duration_flags_do_not_drop_long_stops(cleaned_tables):
    pits = cleaned_tables["pit_stops_clean"]
    long = pits[pits["pit_duration_seconds"] > 180]
    assert not long.empty
    assert (long["pit_duration_category"] == "likely_race_interruption").all()
    assert long["analysis_pit_duration_seconds"].isna().all()
    assert long["is_valid_for_pit_duration_analysis"].eq(False).all()
    # Long stops remain usable for counting / timing.
    assert long["pit_stop_count"].ge(1).all()

    normal = pits[pits["pit_duration_category"] == "normal_service"]
    assert normal["is_valid_for_pit_duration_analysis"].all()
    assert (normal["analysis_pit_duration_seconds"] == normal["pit_duration_seconds"]).all()
    assert (normal["pit_duration_seconds"] <= 60).all()


def test_monaco_2024_stop_numbers_are_not_used_as_counts(cleaned_tables):
    pits = cleaned_tables["pit_stops_clean"]
    monaco = pits[(pits["race_year"] == 2024) & (pits["race_name"] == "Monaco Grand Prix")]
    stroll = monaco[monaco["stop"].isin([42, 48])]
    assert not stroll.empty
    assert stroll["is_anomalous_stop_number"].all()
    # Robust count is the number of pit-stop rows, not max(stop).
    by_driver = monaco.groupby("driverId").agg(
        n_rows=("stop", "size"),
        count_field=("pit_stop_count", "max"),
        max_stop=("stop", "max"),
    )
    assert (by_driver["n_rows"] == by_driver["count_field"]).all()
    assert (by_driver["max_stop"] >= by_driver["n_rows"]).all()
    assert by_driver["max_stop"].max() >= 70


def test_country_normalization_preserves_original(cleaned_tables):
    circuits = cleaned_tables["circuits_clean"]
    usa = circuits[circuits["country"].isin(["USA", "United States"])]
    assert (usa["country_normalized"] == "United States").all()
    uk = circuits[circuits["country"] == "UK"]
    assert (uk["country_normalized"] == "United Kingdom").all()
    korea = circuits[circuits["country"] == "Korea"]
    assert (korea["country_normalized"] == "South Korea").all()
    assert "USA" in set(circuits["country"])


def test_belgian_2021_has_laps_but_no_pits(cleaned_tables):
    races = cleaned_tables["races_clean"]
    belgian = races[(races["race_year"] == 2021) & (races["race_name"] == "Belgian Grand Prix")]
    assert len(belgian) == 1
    assert bool(belgian["has_lap_times"].iloc[0]) is True
    assert bool(belgian["has_pit_stops"].iloc[0]) is False
    race_id = belgian["raceId"].iloc[0]
    pits = cleaned_tables["pit_stops_clean"]
    laps = cleaned_tables["lap_times_clean"]
    assert pits[pits["raceId"] == race_id].empty
    assert not laps[laps["raceId"] == race_id].empty


def test_missing_finish_is_not_filled_with_zero(cleaned_tables):
    results = cleaned_tables["results_clean"]
    missing = results[~results["is_classified_finish"]]
    assert missing["classified_finish_position"].isna().all()
    assert not missing["classified_finish_position"].eq(0).any()


def test_pipeline_writes_processed_files_without_changing_raw(raw_tables):
    before = _raw_snapshots()
    run_cleaning_pipeline(raw_tables)
    after = _raw_snapshots()
    assert before == after
    expected = [
        "races_clean.csv",
        "results_clean.csv",
        "lap_times_clean.csv",
        "pit_stops_clean.csv",
        "drivers_clean.csv",
        "constructors_clean.csv",
        "circuits_clean.csv",
        "status_clean.csv",
        "seasons_clean.csv",
        "qualifying_clean.csv",
        "grid_finish_analysis.csv",
    ]
    for name in expected:
        path = PROCESSED_DATA_DIR / name
        assert path.exists(), name
        assert path.stat().st_size > 0
    # Reload grain for one analysis table.
    grid = load_processed_table("grid_finish_analysis")
    assert duplicate_key_count(grid, ["raceId", "driverId"]) == 0
    assert raw_csv_path("results").exists()
