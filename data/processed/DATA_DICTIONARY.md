# Data dictionary — processed datasets

Development status: **Phase 4 — Feature engineering and analytical tables**

Source: Kaggle Formula 1 World Championship dataset (Ergast), seasons **1950–2024**.
Raw files live in `dataset/` (download) and `data/raw/` (canonical copy). Those files are never modified.
Processed files in this folder are derived by `src/data/cleaning.py` and
`src/data/transformation.py`. Files named `*_clean.csv` are cleaning outputs and
are not overwritten by feature engineering. Analytical tables are separate
files, except `grid_finish_analysis.csv`, which is rebuilt with RQ1 features.

Ergast missing values (`\N`) are converted to pandas NA at load time. Missing finish, race time, fastest lap, and Q2/Q3 are **not** filled with zero.

---

## Analytical windows

| Window | Years | Used for |
|---|---|---|
| Historical | 1950–2024 | RQ1 grid vs classified finish, RQ5 driver/constructor history |
| Modern strategy | 2011–2024 | RQ2 race progression, RQ3 pit-stop strategy, RQ4 circuit strategy |

Do not mix historical results into modern pit-strategy charts. Pit-stop rows exist only from 2011. Lap-position rows exist from 1996, but strategy views stay in 2011–2024.

---

## Processed datasets

### `races_clean.csv`

- **Source:** `races.csv` + circuit labels + coverage flags
- **Coverage:** 1950–2024
- **Grain:** one row per race (`raceId` unique)
- **Rows:** 1,125 (same as raw)
- **Important columns:** `raceId`, `race_year`, `race_date`, `race_name`, `circuitId`, `circuit_name`, `country`, `country_normalized`, `latitude`, `longitude`, `is_historical_window`, `is_modern_strategy_window`, `has_lap_times`, `has_pit_stops`, `has_lap_times_without_pit_stops`
- **Notes:** Original weekend schedule columns are retained. The 2021 Belgian Grand Prix has lap times and no pit stops (`has_lap_times_without_pit_stops = True`). That is a real rain-shortened race, not missing data.

### `results_clean.csv`

- **Source:** `results.csv` + race window/coverage flags
- **Coverage:** 1950–2024
- **Grain:** one row per result record (`resultId` unique). **Not** unique on `(raceId, driverId)` because of historical shared drives.
- **Rows:** 26,759 (same as raw)
- **Important columns:** `grid` / `original_grid`, `grid_start_type`, `position`, `classified_finish_position`, `positionOrder`, `positionText`, `finish_status_category`, `is_classified_finish`, `is_dnf`, `is_dsq`, `is_did_not_start`, `is_shared_drive`, `is_valid_for_grid_finish_analysis`, `has_finish_position`, `has_fastest_lap`, `points`, `statusId`, `race_year`

### `grid_finish_analysis.csv`

- **Source:** filtered `results_clean`, then Phase 4 features
- **Coverage:** 1950–2024
- **Grain:** one row per driver-race with a normal grid slot and a classified finish (`raceId`, `driverId` unique)
- **Rows:** 15,671
- **Rule:** `is_classified_finish` AND `original_grid >= 1` AND NOT `is_shared_drive`
- **Use for:** RQ1 scatter. Pit-lane starts, DNFs, and shared drives remain in `results_clean`.
- **Added features:** `position_change`, `gained_positions`, `lost_positions`, `unchanged_position`, `grid_group`, `finish_group`, `era`, `driver_name`, `constructor_name`, circuit fields

### `lap_times_clean.csv`

- **Source:** `lap_times.csv`
- **Coverage:** 1996–2024
- **Grain:** one row per race / driver / lap
- **Rows:** 589,081 (same as raw)
- **Important columns:** `raceId`, `driverId`, `lap`, `position`, `time`, `milliseconds`, `lap_time_seconds`, `race_year`, `is_modern_strategy_window`

### `pit_stops_clean.csv`

- **Source:** `pit_stops.csv`
- **Coverage:** 2011–2024
- **Grain:** one row per pit-stop record (`raceId`, `driverId`, `stop` unique)
- **Rows:** 11,371 (same as raw)
- **Important columns:** `stop` (original), `pit_stop_seq`, `pit_stop_count`, `is_anomalous_stop_number`, `lap`, `duration`, `milliseconds`, `pit_duration_seconds`, `pit_duration_category`, `is_abnormal_pit_duration`, `is_valid_for_pit_duration_analysis`, `analysis_pit_duration_seconds`

### `drivers_clean.csv`

- **Grain:** one row per driver (`driverId`)
- **Rows:** 861
- **Added:** `dob` as datetime, `display_name`, `has_permanent_number`, `has_driver_code`
- Missing permanent numbers/codes stay missing (historical drivers).

### `constructors_clean.csv`

- **Grain:** one row per constructor (`constructorId`)
- **Rows:** 212
- Types only; no rows removed.

### `circuits_clean.csv`

- **Grain:** one row per circuit (`circuitId`)
- **Rows:** 77
- **Added:** `country_normalized` (original `country` preserved)
- Coordinates are a single lat/lng point, not a track outline.

### `status_clean.csv`

- **Grain:** one row per `statusId`
- **Rows:** 139

### `seasons_clean.csv`

- **Grain:** one row per year
- **Rows:** 75
- Window flags only.

### `qualifying_clean.csv`

- **Supporting only.** Not the starting-position field.
- **Grain:** one row per driver-race
- **Rows:** 10,494
- Q2/Q3 missingness is session elimination, not imputed.

Sprint results, standings, and constructor results are **not** processed for the core dashboard.

---

## Cleaning decisions

### Missing values

- `\N` → NA at load.
- Classified finish is **not** filled with 0.
- Race time, fastest lap, and qualifying session times are **not** filled with 0.
- Semantic missingness is stored as flags (`has_finish_position`, `has_fastest_lap`, `has_q2`, `has_q3`, `race_has_pit_stop_data`).

### Type conversions

- Race dates and driver dates of birth → datetime.
- `classified_finish_position` → nullable integer.
- Pit and lap durations → seconds from `milliseconds` (the numeric source of truth; `duration` strings can be `mm:ss.sss` or `ss.sss`).

### Grid = 0

`original_grid` is an unmodified copy of `results.grid`.

| `grid_start_type` | Rule |
|---|---|
| `normal_grid` | `grid >= 1` |
| `pit_lane_or_zero_start` | `grid == 0` and the driver started (`laps > 0` or classified finish) |
| `non_starter_or_unclassified` | `grid == 0` and the driver did not start |

In **2011–2024**, 85 rows have `grid = 0`:

- 72 started (60 classified) — typical modern pit-lane starts
- 13 did not start (DNQ / withdrew / injury, `laps = 0`)

`grid = 0` is **not** treated as a normal x-axis value in RQ1.

### Finish position

- **Classified finish:** `results.position`, with numeric `positionText` used only for two 2005 Australian GP rows where `position` is missing but `positionText` is `11` / `14`.
- **`positionOrder` is never used as classified finish.** It still ranks DNFs and is kept as a separate field.
- `finish_status_category` comes from Ergast `positionText`:

| positionText | category |
|---|---|
| numeric | `classified` |
| R | `retired` (`is_dnf`) |
| F | `did_not_qualify` |
| W | `withdrew` |
| N | `not_classified` |
| D | `disqualified` (`is_dsq`) |
| E | `excluded` (`is_dsq`) |

`is_did_not_start` is `laps == 0` and not classified.

### Shared drives

- 85 driver-race pairs, 176 rows, years **1950–1978** only, unique `resultId`s.
- They are real shared-drive / multiple-entry records, not duplicate errors.
- All rows stay in `results_clean` with `is_shared_drive = True`.
- They are excluded from `grid_finish_analysis` so that table can have unique `(raceId, driverId)` grain.

### Pit duration

Observed distribution is bimodal: typical service ~13–46 seconds (95th percentile 45.9s), a thin 1–3 minute tail, then a separate cluster of 5–51 minute stops (red-flag / interruption style). The dataset has **no official red-flag field**.

| `pit_duration_category` | Rule | Rows |
|---|---|---|
| `normal_service` | duration ≤ 60s | 10,854 |
| `unusually_long` | 60s < duration ≤ 180s | 39 |
| `likely_race_interruption` | duration > 180s | 478 |

- `is_abnormal_pit_duration` = duration > 60s
- `is_valid_for_pit_duration_analysis` = `normal_service` only
- `analysis_pit_duration_seconds` = duration if valid, else missing

Long stops are **kept**. They still count as pit stops and keep their pit lap. Only duration statistics should use `analysis_pit_duration_seconds`.

### Pit-stop counting (including 2024 Monaco)

Do **not** use `max(stop)` as the number of stops.

2024 Monaco contains original `stop` values 15, 42, 48, 51, 52, 57, 70 while the corresponding durations are normal (~24s). The same class of numbering issue appears in 2014 British GP (stops 2 and 3 with no 1) and 2019 Singapore GP (a single stop numbered 2).

**Definition:** `pit_stop_count` = number of pit-stop **rows** for that `(raceId, driverId)`.  
`pit_stop_seq` = 1…n ordered by lap.  
`is_anomalous_stop_number` = original `stop` ≠ `pit_stop_seq` (10 rows).

### Country normalization

Original `country` is preserved. `country_normalized` maps only clear equivalences:

| Original | Normalized |
|---|---|
| USA | United States |
| United States | United States |
| UK | United Kingdom |
| Korea | South Korea |

All other labels are unchanged (including UAE, Monaco, etc.).

---

## Row counts before / after

| Table | Raw rows | Processed rows | Rows deleted |
|---|---:|---:|---:|
| races | 1,125 | 1,125 | 0 |
| results | 26,759 | 26,759 | 0 |
| lap_times | 589,081 | 589,081 | 0 |
| pit_stops | 11,371 | 11,371 | 0 |
| drivers | 861 | 861 | 0 |
| constructors | 212 | 212 | 0 |
| circuits | 77 | 77 | 0 |
| qualifying | 10,494 | 10,494 | 0 |
| grid_finish_analysis | — | 15,671 | filter only (not a raw table) |

`grid_finish_analysis` exclusions from 26,759 results:

- 10,951 not classified
- 60 classified but `grid = 0`
- 77 classified shared-drive rows with `grid >= 1`

---

## Modern strategy coverage (2011–2024)

- 286 calendar races
- 286 have lap times
- 285 have pit-stop rows
- 1 has laps but no pits: **2021 Belgian Grand Prix** (raceId 1063, one-lap rain-shortened race). No pit stops were fabricated.

---

## Limitations

- No tyre compound or stint data. None will be inferred.
- No weather, fuel, ERS, or DRS data.
- Lap-position coverage begins in **1996**.
- Pit-stop coverage begins in **2011**.
- Circuit geography is a point coordinate, not a track outline.
- Starting position is `results.grid`, not qualifying position.
- Sprint results are excluded from the core dashboard.
- Long pit durations are labelled `likely_race_interruption` from duration evidence only; the files do not contain an official red-flag indicator.
- Shared drives make `results_clean` the wrong grain for “one row per driver-race” charts; use `grid_finish_analysis` or an explicit unique-grain rule.

---

## Analytical tables (Phase 4)

Feature engineering lives in `src/data/transformation.py`. It does not infer tyres, weather, fuel, ERS, DRS, or strategy intent.

### Feature definitions

**`position_change` (RQ1, driver-race)**  
`original_grid - classified_finish_position`  
Positive = gained places; negative = lost places; zero = finished where they started.

**`position_change_from_grid` (RQ2, lap-level)**  
`grid - position` on that lap. Positive = running ahead of grid.

**`era`**  
Calendar decade from year: `f"{year // 10 * 10}s"` → `1950s` … `2020s`. Not a regulation-era classification. Do not treat 1950 points as comparable to 2024 points.

**`grid_group`** (disjoint bands, original numeric grid kept)

| Label | Grid |
|---|---|
| `front_row` | 1–2 |
| `top_5` | 3–5 |
| `top_10` | 6–10 |
| `midfield` | 11–15 |
| `back_of_grid` | 16+ |

**`finish_group`** (position bands, not points systems)

`P1`, `P2`, `P3`, `P4-P10`, `P11+`

**Pit-stop count**  
Number of pit-stop **rows** per driver-race, not `max(stop)`.

**`pit_lap_fraction`**  
`pit lap / race_lap_count`, where `race_lap_count` is the maximum recorded lap in `lap_times` for that race. Missing if race length is unknown.

**Position around a pit**

- `position_before_pit`: position on lap `pit_lap - 1`, if that lap exists
- `position_at_pit`: position on the pit lap, if that lap exists
- `position_after_pit`: position on lap `pit_lap + 1`, if that lap exists
- `position_change_around_pit` = `position_before_pit - position_after_pit` (positive = gained places). Missing unless both before and after exist.

**`pit_count_category`**  
`no_stop`, `one_stop`, `two_stop`, `three_stop`, `four_plus_stop`

**`first_pit_timing_band`** from `first_pit_lap / race_lap_count`:

- `no_stop` if zero pits
- `early` if fraction < 1/3
- `middle` if 1/3 ≤ fraction < 2/3
- `late` if fraction ≥ 2/3

These are timing descriptors, not “aggressive/undercut” labels.

**Duration metrics** use `analysis_pit_duration_seconds` only (normal service ≤ 60s). Interruption-length stops are excluded from averages.

**DNF vs non-finish**  
`is_dnf` = Ergast `positionText` retired. `is_non_finish` = not classified (includes DNQ, DNS, DSQ, excluded, retired). Driver-season `dnf_rate` = `dnf_count / result_records` so shared-drive seasons cannot exceed 1.

### `race_progression.csv`

- **Purpose:** RQ2 trajectory chart
- **Window:** 2011–2024
- **Grain:** one driver × lap × race
- **Rows:** 320,274
- **Important columns:** `lap`, `position`, `grid`, `position_change_from_grid`, `driver_name`, `constructor_name`, `circuit_name`, `classified_finish_position`, `status_label`

### `driver_race_summary.csv`

- **Purpose:** modern driver-race overview for linked views
- **Window:** 2011–2024
- **Grain:** one driver × race
- **Rows:** 5,980
- **Trajectory fields:** `first_lap_position`, `last_recorded_lap_position`, `last_recorded_lap`, `max_position_gained`, `max_position_lost`, `average_position`, `median_position`, `position_std`, `n_laps_recorded`
- **Note:** `last_recorded_lap_position` is the last lap in the timing data. It is not always the official classified finish (retirements, red flags). 172 modern driver-races have no lap rows.

### `pit_stop_analysis.csv`

- **Purpose:** RQ3 pit-stop timeline
- **Window:** 2011–2024
- **Grain:** one pit-stop record
- **Rows:** 11,371 (same as cleaned pit stops; join did not multiply rows)
- **Important columns:** `pit_stop_seq`, `pit_stop_count`, `pit_lap_fraction`, `pit_duration_seconds`, `analysis_pit_duration_seconds`, `position_before_pit`, `position_at_pit`, `position_after_pit`, `position_change_around_pit`

### `pit_strategy_summary.csv`

- **Purpose:** RQ3 driver-race strategy profile
- **Window:** 2011–2024
- **Grain:** one driver × race (includes `no_stop`)
- **Rows:** 5,980
- **Important columns:** `pit_stop_count`, `pit_count_category`, `pit_stop_laps`, `first_pit_lap`, `last_pit_lap`, `first_pit_timing_band`, `total_normal_service_time`

### `circuit_strategy_summary.csv`

- **Purpose:** RQ4 circuit comparison
- **Window:** 2011–2024
- **Grain:** one circuit
- **Rows:** 35
- **Sample-size fields:** `race_count`, `driver_race_count`, `pit_stop_count`, `valid_pit_duration_count`, `n_pits_with_around_change`
- Circuits are not ranked best/worst. Metrics are missing when the sample size is zero.

### `driver_season_summary.csv`

- **Purpose:** RQ5 driver patterns
- **Window:** 1950–2024
- **Grain:** one driver × season
- **Rows:** 3,211
- **Important columns:** `race_entries`, `result_records`, `wins`, `podiums`, `average_grid`, `average_classified_finish`, `total_points`, `dnf_count`, `dnf_rate`, `era`
- `total_points` is the historical scoring total for that season. It is not comparable across eras as championship value.

### `constructor_season_summary.csv`

- **Purpose:** RQ5 constructor patterns
- **Window:** 1950–2024
- **Grain:** one constructor × season
- **Rows:** 1,111
- **Denominators:** `race_count` = distinct Grands Prix; `driver_race_entries` = result rows (usually two drivers). `dnf_rate` uses `driver_race_entries`.

