"""Raw-data presence, grain, and referential-integrity checks.

Unusual but historically valid values (grid=0, shared drives, long pit stops)
are reported as information, not pipeline failures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

import pandas as pd

from src.config import (
    ALL_TABLES,
    HISTORICAL_YEAR_MAX,
    HISTORICAL_YEAR_MIN,
    RAW_DATA_DIR,
)
from src.data.loader import raw_csv_path

EXPECTED_COLUMNS: Dict[str, tuple[str, ...]] = {
    "circuits": ("circuitId", "circuitRef", "name", "location", "country", "lat", "lng", "alt", "url"),
    "constructors": ("constructorId", "constructorRef", "name", "nationality", "url"),
    "constructor_results": ("constructorResultsId", "raceId", "constructorId", "points", "status"),
    "constructor_standings": (
        "constructorStandingsId",
        "raceId",
        "constructorId",
        "points",
        "position",
        "positionText",
        "wins",
    ),
    "drivers": ("driverId", "driverRef", "number", "code", "forename", "surname", "dob", "nationality", "url"),
    "driver_standings": (
        "driverStandingsId",
        "raceId",
        "driverId",
        "points",
        "position",
        "positionText",
        "wins",
    ),
    "lap_times": ("raceId", "driverId", "lap", "position", "time", "milliseconds"),
    "pit_stops": ("raceId", "driverId", "stop", "lap", "time", "duration", "milliseconds"),
    "qualifying": ("qualifyId", "raceId", "driverId", "constructorId", "number", "position", "q1", "q2", "q3"),
    "races": (
        "raceId",
        "year",
        "round",
        "circuitId",
        "name",
        "date",
        "time",
        "url",
        "fp1_date",
        "fp1_time",
        "fp2_date",
        "fp2_time",
        "fp3_date",
        "fp3_time",
        "quali_date",
        "quali_time",
        "sprint_date",
        "sprint_time",
    ),
    "results": (
        "resultId",
        "raceId",
        "driverId",
        "constructorId",
        "number",
        "grid",
        "position",
        "positionText",
        "positionOrder",
        "points",
        "laps",
        "time",
        "milliseconds",
        "fastestLap",
        "rank",
        "fastestLapTime",
        "fastestLapSpeed",
        "statusId",
    ),
    "seasons": ("year", "url"),
    "sprint_results": (
        "resultId",
        "raceId",
        "driverId",
        "constructorId",
        "number",
        "grid",
        "position",
        "positionText",
        "positionOrder",
        "points",
        "laps",
        "time",
        "milliseconds",
        "fastestLap",
        "fastestLapTime",
        "statusId",
    ),
    "status": ("statusId", "status"),
}


@dataclass
class CheckResult:
    """One validation check. ``passed`` is False only for integrity errors."""

    name: str
    passed: bool
    n_issues: int
    message: str
    severity: str = "error"
    examples: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "passed": self.passed,
            "severity": self.severity,
            "n_issues": self.n_issues,
            "message": self.message,
            "examples": self.examples,
        }


def missing_raw_files(
    table_names: Optional[Iterable[str]] = None,
    data_dir: Optional[Path] = None,
) -> List[str]:
    """Return table names whose CSV is missing from ``data/raw/``."""
    names = tuple(table_names) if table_names is not None else ALL_TABLES
    directory = Path(data_dir) if data_dir is not None else RAW_DATA_DIR
    return [name for name in names if not raw_csv_path(name, data_dir=directory).exists()]


def assert_raw_files_present(
    table_names: Optional[Iterable[str]] = None,
    data_dir: Optional[Path] = None,
) -> None:
    """Raise FileNotFoundError if any expected raw CSV is absent."""
    missing = missing_raw_files(table_names=table_names, data_dir=data_dir)
    if missing:
        raise FileNotFoundError(
            "Missing raw dataset files: " + ", ".join(f"{name}.csv" for name in missing)
        )


def duplicate_key_count(df: pd.DataFrame, keys: Sequence[str]) -> int:
    """Number of extra rows beyond one per key combination."""
    return int(df.duplicated(list(keys)).sum())


def orphan_ids(
    child: pd.DataFrame,
    child_col: str,
    parent: pd.DataFrame,
    parent_col: str,
) -> pd.Series:
    """Child key values that do not exist in the parent table."""
    parent_ids = set(parent[parent_col].dropna().unique())
    values = child[child_col].dropna()
    return values[~values.isin(parent_ids)]


def _fk_check(
    child: pd.DataFrame,
    child_col: str,
    parent: pd.DataFrame,
    parent_col: str,
    name: str,
) -> CheckResult:
    missing = orphan_ids(child, child_col, parent, parent_col)
    n = int(missing.nunique()) if len(missing) else 0
    examples = [v.item() if hasattr(v, "item") else v for v in missing.unique()[:8]]
    return CheckResult(
        name=name,
        passed=n == 0,
        n_issues=n,
        message=(
            f"{n} distinct {child_col} value(s) missing from parent."
            if n
            else f"All {child_col} values exist in parent."
        ),
        severity="error",
        examples=examples,
    )


def _unique_check(df: pd.DataFrame, keys: Sequence[str], name: str) -> CheckResult:
    n = duplicate_key_count(df, keys)
    return CheckResult(
        name=name,
        passed=n == 0,
        n_issues=n,
        message=(
            f"{n} extra row(s) duplicate key {list(keys)}."
            if n
            else f"Key {list(keys)} is unique."
        ),
        severity="error",
    )


def _info(name: str, n: int, message: str, examples: Optional[list] = None) -> CheckResult:
    return CheckResult(
        name=name,
        passed=True,
        n_issues=n,
        message=message,
        severity="info",
        examples=examples or [],
    )


def validate_races(races: pd.DataFrame, circuits: pd.DataFrame, seasons: pd.DataFrame) -> List[CheckResult]:
    dates = pd.to_datetime(races["date"], errors="coerce")
    bad_dates = int(dates.isna().sum())
    year_mismatch = int((races["year"] != dates.dt.year).fillna(True).sum()) if bad_dates < len(races) else bad_dates
    year_out = int(
        (~races["year"].between(HISTORICAL_YEAR_MIN, HISTORICAL_YEAR_MAX)).sum()
    )
    checks = [
        _unique_check(races, ["raceId"], "races.raceId unique"),
        _unique_check(races, ["year", "round"], "races.year+round unique"),
        _fk_check(races, "circuitId", circuits, "circuitId", "races.circuitId → circuits"),
        _fk_check(races, "year", seasons, "year", "races.year → seasons"),
        CheckResult(
            name="races.date parseable",
            passed=bad_dates == 0,
            n_issues=bad_dates,
            message="All race dates parse" if bad_dates == 0 else f"{bad_dates} unparseable dates.",
        ),
        CheckResult(
            name="races.year matches date year",
            passed=year_mismatch == 0,
            n_issues=year_mismatch,
            message="year matches parsed date" if year_mismatch == 0 else f"{year_mismatch} year/date mismatches.",
        ),
        CheckResult(
            name="races.year in 1950–2024",
            passed=year_out == 0,
            n_issues=year_out,
            message="All years inside the historical window." if year_out == 0 else f"{year_out} years outside window.",
        ),
    ]
    return checks


def validate_results(
    results: pd.DataFrame,
    races: pd.DataFrame,
    drivers: pd.DataFrame,
    constructors: pd.DataFrame,
    status: pd.DataFrame,
) -> List[CheckResult]:
    shared_extra = duplicate_key_count(results, ["raceId", "driverId"])
    shared_pairs = int(
        results.groupby(["raceId", "driverId"]).size().gt(1).sum()
    )
    grid_zero = int((results["grid"] == 0).sum())
    pos_missing = int(results["position"].isna().sum())
    checks = [
        _unique_check(results, ["resultId"], "results.resultId unique"),
        _fk_check(results, "raceId", races, "raceId", "results.raceId → races"),
        _fk_check(results, "driverId", drivers, "driverId", "results.driverId → drivers"),
        _fk_check(results, "constructorId", constructors, "constructorId", "results.constructorId → constructors"),
        _fk_check(results, "statusId", status, "statusId", "results.statusId → status"),
        _info(
            "results shared-drive (raceId, driverId) extra rows",
            shared_extra,
            f"{shared_pairs} driver-race pairs have multiple result rows "
            f"({shared_extra} extra rows). Historical shared drives; not an integrity error.",
        ),
        _info(
            "results.grid == 0",
            grid_zero,
            f"{grid_zero} rows have grid=0 (pit-lane start, DNQ, DNS, or withdrawal). Flagged in cleaning.",
        ),
        _info(
            "results.position missing",
            pos_missing,
            f"{pos_missing} rows have no classified finishing position (DNF/DNS/DSQ/etc.).",
        ),
    ]
    return checks


def validate_lap_times(lap_times: pd.DataFrame, races: pd.DataFrame, drivers: pd.DataFrame) -> List[CheckResult]:
    nonpositive_lap = int((lap_times["lap"] < 1).sum())
    nonpositive_pos = int((lap_times["position"] < 1).sum())
    checks = [
        _unique_check(lap_times, ["raceId", "driverId", "lap"], "lap_times grain"),
        _fk_check(lap_times, "raceId", races, "raceId", "lap_times.raceId → races"),
        _fk_check(lap_times, "driverId", drivers, "driverId", "lap_times.driverId → drivers"),
        CheckResult(
            name="lap_times.lap positive",
            passed=nonpositive_lap == 0,
            n_issues=nonpositive_lap,
            message="All lap numbers are >= 1." if nonpositive_lap == 0 else f"{nonpositive_lap} non-positive laps.",
        ),
        CheckResult(
            name="lap_times.position positive",
            passed=nonpositive_pos == 0,
            n_issues=nonpositive_pos,
            message="All in-race positions are >= 1." if nonpositive_pos == 0 else f"{nonpositive_pos} non-positive positions.",
        ),
    ]
    return checks


def validate_pit_stops(pit_stops: pd.DataFrame, races: pd.DataFrame, drivers: pd.DataFrame) -> List[CheckResult]:
    nonpositive_stop = int((pit_stops["stop"] < 1).sum())
    nonpositive_lap = int((pit_stops["lap"] < 1).sum())
    long_duration = int((pit_stops["milliseconds"] > 180_000).sum())
    checks = [
        _unique_check(pit_stops, ["raceId", "driverId", "stop"], "pit_stops grain (race, driver, stop)"),
        _unique_check(pit_stops, ["raceId", "driverId", "lap"], "pit_stops one stop per lap"),
        _fk_check(pit_stops, "raceId", races, "raceId", "pit_stops.raceId → races"),
        _fk_check(pit_stops, "driverId", drivers, "driverId", "pit_stops.driverId → drivers"),
        CheckResult(
            name="pit_stops.stop positive",
            passed=nonpositive_stop == 0,
            n_issues=nonpositive_stop,
            message="All stop numbers are >= 1." if nonpositive_stop == 0 else f"{nonpositive_stop} non-positive stop numbers.",
        ),
        CheckResult(
            name="pit_stops.lap positive",
            passed=nonpositive_lap == 0,
            n_issues=nonpositive_lap,
            message="All pit laps are >= 1." if nonpositive_lap == 0 else f"{nonpositive_lap} non-positive pit laps.",
        ),
        _info(
            "pit_stops duration > 180s",
            long_duration,
            f"{long_duration} stops last more than 3 minutes. Likely race interruptions; flagged in cleaning.",
        ),
    ]
    return checks


def validate_qualifying(
    qualifying: pd.DataFrame,
    races: pd.DataFrame,
    drivers: pd.DataFrame,
    constructors: pd.DataFrame,
) -> List[CheckResult]:
    return [
        _unique_check(qualifying, ["qualifyId"], "qualifying.qualifyId unique"),
        _unique_check(qualifying, ["raceId", "driverId"], "qualifying grain"),
        _fk_check(qualifying, "raceId", races, "raceId", "qualifying.raceId → races"),
        _fk_check(qualifying, "driverId", drivers, "driverId", "qualifying.driverId → drivers"),
        _fk_check(qualifying, "constructorId", constructors, "constructorId", "qualifying.constructorId → constructors"),
    ]


def validate_circuits(circuits: pd.DataFrame) -> List[CheckResult]:
    bad_lat = int((~circuits["lat"].between(-90, 90)).sum())
    bad_lng = int((~circuits["lng"].between(-180, 180)).sum())
    return [
        _unique_check(circuits, ["circuitId"], "circuits.circuitId unique"),
        CheckResult(
            name="circuits.lat in [-90, 90]",
            passed=bad_lat == 0,
            n_issues=bad_lat,
            message="All latitudes are plausible." if bad_lat == 0 else f"{bad_lat} latitudes outside [-90, 90].",
        ),
        CheckResult(
            name="circuits.lng in [-180, 180]",
            passed=bad_lng == 0,
            n_issues=bad_lng,
            message="All longitudes are plausible." if bad_lng == 0 else f"{bad_lng} longitudes outside [-180, 180].",
        ),
        _info(
            "circuits country labels",
            int(circuits["country"].nunique()),
            "Original country labels include USA/United States, UK, and Korea; normalized separately.",
        ),
    ]


def validate_all(tables: Dict[str, pd.DataFrame]) -> Dict[str, List[CheckResult]]:
    """Run table validations. Does not raise on informational findings."""
    return {
        "races": validate_races(tables["races"], tables["circuits"], tables["seasons"]),
        "results": validate_results(
            tables["results"],
            tables["races"],
            tables["drivers"],
            tables["constructors"],
            tables["status"],
        ),
        "lap_times": validate_lap_times(tables["lap_times"], tables["races"], tables["drivers"]),
        "pit_stops": validate_pit_stops(tables["pit_stops"], tables["races"], tables["drivers"]),
        "qualifying": validate_qualifying(
            tables["qualifying"],
            tables["races"],
            tables["drivers"],
            tables["constructors"],
        ),
        "circuits": validate_circuits(tables["circuits"]),
    }


def format_validation_report(report: Dict[str, List[CheckResult]]) -> str:
    lines = ["Validation report"]
    for table, checks in report.items():
        lines.append(f"\n[{table}]")
        for check in checks:
            mark = "OK" if check.passed else "FAIL"
            lines.append(f"  {mark:4s} {check.severity:5s} {check.name}: {check.message}")
    return "\n".join(lines)


def has_integrity_failures(report: Dict[str, List[CheckResult]]) -> bool:
    return any(
        (not check.passed and check.severity == "error")
        for checks in report.values()
        for check in checks
    )
