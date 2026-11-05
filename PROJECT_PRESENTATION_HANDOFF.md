# F1 Race Strategy Explorer — Presentation Handoff

**Audience:** Another AI (or a teammate) generating a university Data Visualization Methods presentation and defense.

**Status of the project:** Phases 1–7 complete. Interactive Panel dashboard available locally. Phase 8 (final slides / demo video / project report polish) has not been started.

**How to use this file:** Treat it as the factual source of truth. Do **not** invent statistics, charts, or causal conclusions. Every number below was checked against `data/processed/DATA_DICTIONARY.md`, `data/processed/VISUALIZATION_DECISIONS.md`, `README.md`, the Phase 6/7 visualization and dashboard code, and recomputation on the analytical CSVs. Exploratory observations are labelled as such. They are descriptive patterns, not laws of Formula 1.

**Launch the dashboard (for screenshots / live demo):**

```bash
source .venv/bin/activate
panel serve dashboard.py --show
```

Alternative: `python -m src.dashboard.app`

---

## 1. Project overview

**Title:** F1 Race Strategy Explorer

**One sentence:** An interactive Python / PyViz dashboard for exploring Formula 1 historical race outcomes (1950–2024) and modern pit-and-progression strategy (2011–2024) through five linked research questions.

**Overview.** This is a university Data Visualization Methods project. It is not a prediction engine, a ranking of “best” drivers, or a tyre-strategy simulator. The product is a Panel application that lets a user filter eras, races, circuits, drivers, and constructors, then inspect linked views of starting grid versus classified finish, lap-by-lap position, pit timing and duration, circuit-level pit patterns, and a small number of historical careers. The raw Kaggle / Ergast CSVs stay untouched. Cleaning, features, visualization functions, and dashboard state are separate layers so the analysis can be tested and defended.

**Main idea.** Formula 1 history is too large and too heterogeneous for a single static chart. The dashboard is an *analytical exploration tool*: the user chooses a window or a race, the application filters a copy of a prepared table, and a reusable HoloViews / hvPlot / GeoViews function draws the chart. Visualization functions do not own widgets. Widgets do not load CSVs.

**Why Formula 1 suits interactive visualization.** The sport has a long classified-result history, a modern window with lap and pit telemetry, geographic circuit locations, and many entities (861 drivers, 212 constructors). Static slides cannot show one race at a time, highlight six drivers against a grey field, or keep sample size visible while comparing 35 circuits. Interactivity is how the user stays inside a valid grain (one race, six series, classified-only RQ1) instead of drowning in 320k lap rows or 861 career lines.

The dashboard combines six investigation modes:

1. Historical classified grid-to-finish performance (1950–2024)
2. Starting-grid band analysis
3. One-race position progression (2011–2024)
4. Pit-stop timing, count, and duration
5. Circuit comparison (point map + ordered dots)
6. Selected driver / constructor historical exploration

---

## 2. Project motivation

Static charts fail this dataset in specific ways:

- A single grid-versus-finish scatter of 15,671 classified results overplots the midfield. The user needs era filters, hover, and zoom.
- Lap position only makes sense **one Grand Prix at a time**. Mixing races on one lap axis is meaningless.
- Plotting all 320,274 modern lap rows is the wrong chart even if it renders.
- 861 drivers cannot share one colour legend. A career explorer must cap selections.
- Circuit medians are fragile when `n = 1`. A map that hides Mugello without saying so is misleading; a map that shows it with sample size in hover is honest.
- Championship points are not comparable across scoring systems. A “greatest driver” points ranking would be methodologically wrong.

Interactivity is useful because the user can:

- restrict RQ1 to a decade and see the association tighten
- pick a representative modern race and follow four drivers
- keep that same race when moving from trajectory to pit timeline
- leave low-sample circuits visible, then optionally hide them
- compare at most six careers on DNF rate rather than raw points

**Two analysis windows (do not mix them).**

| Window | Years | Used for | Why this window |
| --- | --- | --- | --- |
| Historical | 1950–2024 | RQ1, RQ5 | Classified results and season summaries exist for the full championship history. |
| Modern strategy | 2011–2024 | RQ2, RQ3, RQ4 | Pit-stop rows begin in 2011. Lap positions exist from 1996, but strategy views stay in 2011–2024 so pit and trajectory data remain comparable. |

Sunday Grands Prix only. Sprint races are excluded. Starting position is `results.grid`, not qualifying position. Tyre compounds and weather are **out of scope** — the source files do not contain them, and no external dataset was added.

---

## 3. Dataset

| Field | Value |
| --- | --- |
| Kaggle name | Formula 1 World Championship (1950–2020) |
| Kaggle author | Rohan Rao |
| URL | https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/data |
| Original database | Ergast Formula 1 API / database |
| **Observed local coverage** | Seasons **1950–2024**, 75 seasons, 1,125 Grands Prix |

The Kaggle *title* still says 1950–2020. This project copy extends through **2024**. Always cite the observed coverage.

**Local copies.** `dataset/` is the immutable download. `data/raw/` is the canonical copy used by code. Both are never overwritten. Ergast missing values are the literal `\N`; loaders convert that sentinel to pandas NA.

### Files

| File | Purpose | Grain | Important coverage |
| --- | --- | --- | --- |
| `races.csv` | Calendar of Grands Prix | one race (`raceId`) | 1950–2024, 1,125 races |
| `results.csv` | Official race results | one result record (`resultId`) | 1950–2024, 26,759 rows; **not** unique on `(raceId, driverId)` because of shared drives |
| `drivers.csv` | Driver identities | one driver | 861 drivers |
| `constructors.csv` | Team identities | one constructor | 212 constructors |
| `circuits.csv` | Venue identity and a single lat/lng point | one circuit | 77 circuits (not track outlines) |
| `status.csv` | Finish-status labels | one `statusId` | 139 statuses |
| `lap_times.csv` | Lap-by-lap race position and time | driver × lap × race | 1996–2024, 589,081 rows |
| `pit_stops.csv` | Individual pit-stop records | one pit stop | 2011–2024, 11,371 rows |
| `qualifying.csv` | Qualifying session times | driver × race | 10,494 rows; **supporting only**, not the start-position field |
| `seasons.csv` | Season list | one year | 75 seasons |

**Present but not used as core dashboard datasets:**

- `driver_standings`, `constructor_standings` — championship tables; they encode era-specific points systems and are not needed once results exist.
- `constructor_results` — constructor points per race; same scoring-era problem.
- `sprint_results` — Saturday sprint events. The unit of analysis is the Sunday Grand Prix.

Starting position always comes from `results.grid`, not from qualifying.

---

## 4. Dataset statistics (verified)

| Entity | Count |
| --- | ---: |
| Seasons | 75 (1950–2024) |
| Races | 1,125 |
| Drivers | 861 |
| Constructors | 212 |
| Circuits (all history) | 77 |
| Result records | 26,759 |
| Lap-time records | 589,081 |
| Pit-stop records | 11,371 |
| Qualifying records | 10,494 |

**Modern strategy window (2011–2024):**

- 286 calendar Grands Prix
- 286 have lap times
- 285 have pit-stop rows
- 1 has laps but no pits: **2021 Belgian Grand Prix** (`raceId` 1063), a one-lap rain-shortened race. No pit stops were fabricated.

Cleaning **deleted zero rows** from the raw core tables. Filters create analytical tables; they do not edit raw files.

---

## 5. Data preparation

```text
Kaggle / Ergast download          dataset/          (immutable)
        ↓ copy
Canonical raw CSVs                data/raw/         (immutable)
        ↓ load (\N → NA)
Validation                        src/data/validation.py
        ↓
Cleaning (flags, types, no silent deletion)
                                  *_clean.csv
        ↓
Feature engineering               analytical CSVs
        ↓
Visualization prep                src/visualizations/prep.py
        ↓  (filter / copy / cap; no file I/O)
Phase 6 create_* functions        HoloViews / Bokeh / GeoViews
        ↓
Panel dashboard                   widget → ExplorerState → prep copy → chart
```

**Cleaning principles**

- `\N` becomes proper missing values at load. Missing finish, race time, fastest lap, and Q2/Q3 are **not** filled with zero.
- Types are normalized (dates, nullable integers, durations in seconds from `milliseconds`).
- Country labels keep the original string plus `country_normalized` for USA/United States, UK, and Korea only.
- Position and grid fields are flagged, not “fixed.”
- Shared-drive records stay in `results_clean`.
- Pit-stop rows stay even when duration is interruption-length.
- Ambiguous records are preserved with flags (`grid_start_type`, `is_shared_drive`, `pit_duration_category`).
- Raw and `dataset/` files are never written. Processed `*_clean.csv` files are cleaning outputs; analytical tables are separate files (except `grid_finish_analysis.csv`, which is the RQ1 analysis table rebuilt with features).

Run `python main.py` to validate raw files and rebuild processed tables. The dashboard itself only **reads** existing analytical CSVs.

---

## 6. Important data-quality issues

### Grid = 0

`original_grid` is an unmodified copy of `results.grid`.

| `grid_start_type` | Rule |
| --- | --- |
| `normal_grid` | `grid >= 1` |
| `pit_lane_or_zero_start` | `grid == 0` and the driver started (`laps > 0` or classified finish) |
| `non_starter_or_unclassified` | `grid == 0` and the driver did not start |

In 2011–2024, 85 rows have `grid = 0` (72 started, of which 60 classified — typical modern pit-lane starts; 13 did not start). **RQ1 does not treat grid = 0 as a normal x-axis starting position.** Those rows stay in `results_clean` and are excluded from `grid_finish_analysis`.

### Shared drives

85 driver-race pairs, 176 result rows, years **1950–1978** only. These are real shared-drive / multiple-entry records, not duplicate errors. They remain in `results_clean` with `is_shared_drive = True`. They are **excluded** from `grid_finish_analysis` so that table can have unique `(raceId, driverId)` grain.

### Position vs `positionOrder`

- **Classified finish** = `results.position` (nullable). This is the official classified finishing position.
- **`positionOrder`** still ranks retirements. It is **never** used as classified finish.

### PositionText

| `positionText` | Category |
| --- | --- |
| numeric | `classified` |
| R | retired (`is_dnf`) |
| F | did not qualify |
| W | withdrew |
| N | not classified |
| D | disqualified (`is_dsq`) |
| E | excluded (`is_dsq`) |

Two 2005 Australian GP rows have missing `position` but numeric `positionText` (`11` / `14`). Those numeric texts were recovered as classified finish. `is_did_not_start` is `laps == 0` and not classified.

### Pit durations

Observed distribution is bimodal: typical service about 13–46 seconds (95th percentile 45.9s), a thin 1–3 minute tail, then a separate cluster of 5–51 minute stops. The files have **no official red-flag field**.

| `pit_duration_category` | Rule | Rows |
| --- | --- | ---: |
| `normal_service` | duration ≤ 60s | 10,854 |
| `unusually_long` | 60s < duration ≤ 180s | 39 |
| `likely_race_interruption` | duration > 180s | 478 |

`analysis_pit_duration_seconds` equals duration only for `normal_service`; otherwise it is missing. Long stops still count as pit stops and keep their pit lap. Only duration statistics use the analysis field.

### Pit-stop count ≠ `max(stop)`

2024 Monaco contains original `stop` values 15, 42, 48, 51, 52, 57, 70 while the corresponding durations are normal (~24s). Similar numbering issues appear in the 2014 British GP and 2019 Singapore GP. **`pit_stop_count` is the number of pit-stop rows** for `(raceId, driverId)`. `pit_stop_seq` is 1…n by lap. `is_anomalous_stop_number` marks 10 rows where original `stop` ≠ sequence.

---

## 7. Research questions

Dashboard wording (approved Phase 7 copy):

### RQ1 — Grid → finish

> How strongly is starting position associated with classified finishing position, and where do large position gains occur?

| | |
| --- | --- |
| Data | `grid_finish_analysis` (15,671 classified driver-races, grid ≥ 1, no shared drives) |
| Period | 1950–2024 |
| Approach | Scatter of grid vs classified finish; box plots of `position_change` by grid band or decade; finish-position boxes by starting band |
| Visualizations | Grid vs Finish scatter; Position-change distribution; Grid-band finish distribution |
| Interactions | Era selector (All eras / 1950s–2020s); grouping radio (grid band vs decade); hover; zoom/pan/reset; optional invert already on by default |
| What the user can investigate | Whether classified finish tracks grid; where large gains occur (especially back of grid); how the association looks by decade |

RQ1 is **classified-only**. Retirements are absent from these charts.

### RQ2 — Race progression

> Within a selected race, how do drivers’ positions change throughout the race?

| | |
| --- | --- |
| Data | `race_progression` filtered to one `raceId` (~1,000 rows, not 320k) |
| Period | 2011–2024, one Grand Prix at a time |
| Approach | Line trajectories; highlight ≤ 6 drivers; remaining field grey; recorded laps only |
| Visualizations | Race position trajectory; optional pit overlay; toggle to places-from-grid |
| Interactions | Shared race selector; MultiChoice drivers (max 6); Y-mode radio; pit-overlay checkbox |
| What the user can investigate | Who gained or lost places on recorded laps; how a short race (2021 Belgium) looks; where pit marks sit on the trajectory |

Missing laps are **not interpolated**.

### RQ3 — Pit strategy

> When do pit stops occur, how frequently are they made, and how are pit-stop patterns associated with classified finishing position?

| | |
| --- | --- |
| Data | `pit_stop_analysis` (timeline, duration); `pit_strategy_summary` (timing and count vs finish) |
| Period | Timeline: the **same selected race** as RQ2. Timing / count / duration: modern window 2011–2024 |
| Approach | One-race marks; modern-window distributions; associational language only |
| Visualizations | Pit timeline; pit overlay (on RQ2); first-pit timing by stop-count category; pit count vs classified finish; normal-service duration histogram |
| Interactions | Shared race selector; hover (lap, duration category, constructor) |
| What the user can investigate | Who stopped when in one race; whether one-stop and two-stop first pits differ in race fraction; how stop-count distributions sit against classified finish **without** claiming causation |

### RQ4 — Circuit differences

> How do pit timing and stop-frequency patterns differ across circuits?

| | |
| --- | --- |
| Data | `circuit_strategy_summary` (35 modern circuits) |
| Period | 2011–2024 |
| Approach | Point map + ordered comparison. Not a ranking. |
| Visualizations | GeoViews point map; circuit comparison dot plot |
| Interactions | Metric selector; optional “5 or more races” checkbox (off by default); hover sample size; map zoom |
| What the user can investigate | Where modern races are; which circuits have later/earlier median first pits, given `n`; what happens if n = 1 circuits stay visible |

### RQ5 — Drivers / constructors

> How do selected drivers or constructors differ in historical performance and reliability across eras?

| | |
| --- | --- |
| Data | `driver_season_summary` (3,211); `constructor_season_summary` (1,111) |
| Period | 1950–2024 |
| Approach | At most six selected series; era table with denominators; no raw-points ranking |
| Visualizations | Historical line explorer; era summary heatmap + denominator table |
| Interactions | Entity type (driver / constructor); MultiChoice (max 6); metric selector |
| What the user can investigate | How a few careers differ on grid, classified finish, wins, podiums, DNF rate, and entries — not “who is the greatest” |

---

## 8. Analytical tables and feature engineering

| Analytical table | Rows | Grain | Window | Purpose |
| --- | ---: | --- | --- | --- |
| `grid_finish_analysis.csv` | 15,671 | classified driver-race, unique `(raceId, driverId)` | 1950–2024 | RQ1 |
| `race_progression.csv` | 320,274 | driver × lap × race | 2011–2024 | RQ2 |
| `driver_race_summary.csv` | 5,980 | driver × race | 2011–2024 | linking, defaults, trajectory summaries |
| `pit_stop_analysis.csv` | 11,371 | one pit-stop | 2011–2024 | RQ3 timeline / duration / overlay |
| `pit_strategy_summary.csv` | 5,980 | driver × race pit profile (includes `no_stop`) | 2011–2024 | RQ3 timing and count vs finish |
| `circuit_strategy_summary.csv` | 35 | one circuit | 2011–2024 | RQ4 |
| `driver_season_summary.csv` | 3,211 | driver × season | 1950–2024 | RQ5 |
| `constructor_season_summary.csv` | 1,111 | constructor × season | 1950–2024 | RQ5 |

`grid_finish_analysis` exclusions from 26,759 results: 10,951 not classified; 60 classified with `grid = 0`; 77 classified shared-drive rows with `grid ≥ 1`.

### Important derived variables

| Variable | Definition / interpretation |
| --- | --- |
| `position_change` | `original_grid − classified_finish_position`. Positive = gained places. RQ1 only, classified grain. |
| `gained_positions` / `lost_positions` / `unchanged_position` | Flags derived from `position_change`. |
| `grid_group` (grid band) | Disjoint: Front row 1–2; Top 5 = 3–5; Top 10 = 6–10; Midfield 11–15; Back of grid 16+. **Not nested.** |
| `finish_group` | Position bands `P1`, `P2`, `P3`, `P4-P10`, `P11+`. Not historical points thresholds. |
| `era` | Calendar decade (`1950s` … `2020s`). Not a regulation-era classification. |
| `position_change_from_grid` | Lap-level `grid − position`. Positive = running ahead of grid. |
| `pit_stop_count` | Number of pit-stop **rows**, not `max(stop)`. |
| `pit_lap_fraction` | Pit lap / race length (`race_lap_count` = max recorded lap in that race). |
| `first_pit_lap_fraction` | First pit lap / race length. Timing bands: early `< 1/3`, middle, late `≥ 2/3`, or `no_stop`. These are timing descriptors, **not** “aggressive / undercut” labels. |
| `analysis_pit_duration_seconds` | Duration if `normal_service` (≤ 60s), else missing. |
| `position_change_around_pit` | `position_before_pit − position_after_pit` when both laps exist. Positive = gained places around the stop. |
| `dnf_rate` | Driver-season: `dnf_count / result_records` (entries-weighted; shared-drive seasons cannot exceed 1). Constructor: uses `driver_race_entries`. |
| `race_entries` | Distinct Grands Prix a driver started that season. Constructor equivalent is `race_count`. |
| `total_points` | Historical scoring total for that season. **Stored but not used as a cross-era comparison metric.** |

Feature engineering does **not** infer tyres, weather, fuel, ERS, DRS, or strategy intent.

---

## 9. Visualization design

**Philosophy.** Interactive, not decorative. Multiple perspectives on the same question. Hover for identity and sample size. Filter before plot. Cap series at six. Invert position axes so P1 is at the top. Prefer association language. Prefer box plots over violins (SciPy is not installed). Prefer point maps over fake track outlines.

**Rejected approaches (and why)**

| Rejected idea | Why |
| --- | --- |
| 861-driver spaghetti / huge name heatmap | Unreadable. `prep` raises if more than 6 series. |
| 20-colour default trajectory | Spaghetti. Highlight-on-grey is the default. |
| Unfiltered 320k-lap chart | Wrong grain. Filter `raceId` first (~1,000 rows). |
| Cross-era raw points ranking | Scoring systems changed (max season points 57 vs 530). |
| Combined raw pit-duration plot | 5–51 minute interruption stops crush the ~23s normal mass. |
| Parallel coordinates | Abstract; not needed once selected timelines exist. |
| Silent drop of `n = 1` circuits | Hides Mugello 2020 without explanation. |
| Mean-only bar charts of finish by grid band | Hide overlap. Boxes keep the distribution. |
| Constructor colour on the full RQ1 scatter | 162 constructors cannot be a legend. |
| Decorative animation | Adds no analytical value. |
| Tyre / weather widgets | No source data. |

---

## 10. Final visualization inventory

| # | Name | RQ | Chart type | Input table | Key encodings | Interaction | Purpose |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Grid vs Finish Explorer | RQ1 | Scatter + `grid = finish` diagonal | `grid_finish_analysis` | X = `original_grid`; Y = `classified_finish_position` (inverted); optional colour = `position_change` | Hover (driver, constructor, race, year, change); era filter; zoom | Association of start and classified finish |
| 2 | Position Change Distribution | RQ1 | Box (whisker) | same | Y = `position_change`; group = grid band or decade | Hover; grouping radio | Shape of gains/losses |
| 3 | Grid-Band Finish Distribution | RQ1 | Box, inverted Y | same | Y = classified finish; X = five disjoint grid bands | Hover | Overlap of finish positions by start band |
| 4 | Race Position Trajectory | RQ2 | Multi-line | one race of `race_progression` | X = lap; Y = position (inverted) or places from grid; colour = ≤6 highlights; grey = field | Race + driver selectors; Y toggle; hover | How positions change on recorded laps |
| 5 | Pit-Stop Timeline | RQ3 | Scatter / marks | one race of `pit_stop_analysis` | X = pit lap; Y = driver; colour = duration category; **constant size** | Shared race; hover | Who stopped when |
| 6 | Pit Overlay on Trajectory | RQ2/RQ3 | Overlay marks | `prepare_pit_overlay` on `raceId+driverId+lap` | Marks on the trajectory at pit laps | Checkbox | Position context of stops; grain-safe join |
| 7 | Pit Timing Distribution | RQ3 | Box | classified `pit_strategy_summary` | Y = first-pit lap fraction; X = stop-count category | Hover | When first stops occur by strategy category |
| 8 | Pit Count vs Classified Finish | RQ3 | Box | classified driver-races | Y = classified finish (inverted); X = pit-count category | Hover n | **Associational** stop-frequency vs result |
| 9 | Pit Duration Distribution | RQ3 | Histogram + excluded-count caption | `analysis_pit_duration_seconds` | Normal service only | Hover; caption shows 478+39 excluded | Typical service time |
| 10 | Circuit Map | RQ4 | GeoViews points + tiles | `circuit_strategy_summary` | Colour = `median_first_pit_lap`; size = `race_count` | Hover (circuit, country, n, stops, median first pit); zoom; optional min n | Geography as location, not cause |
| 11 | Circuit Comparison | RQ4 | Ordered dot plot | same | Y ordered by selected metric; hover sample size | Metric selector; min-n checkbox | Comparison, **not a ranking** |
| 12 | Historical Driver/Constructor Explorer | RQ5 | Multi-line (≤6) | prepared season table | Metric on Y; invert if position-like | Entity type, picker, metric | Selected careers over years |
| 13 | Era Summary | RQ5 | Heatmap + denominator table | `prepare_era_metric_table` | Decade × metric; hover n / result_records | None beyond hover | Field-size and reliability context |

---

## 11. RQ1 details

**Scatter.** X = starting grid (`original_grid` ≥ 1). Y = classified finishing position, **inverted by default** so P1 is at the top. A dashed diagonal marks `grid = finish`. Hover: driver, constructor, race name, year, grid, finish, `position_change`. Optional colour by gain/loss uses a diverging scale, not a rainbow. Era filter defaults to **All eras**.

**Five disjoint grid bands**

| Label | Grid |
| --- | --- |
| Front Row | 1–2 |
| Top 5 | 3–5 |
| Top 10 | 6–10 |
| Midfield | 11–15 |
| Back of Grid | 16+ |

**Exploratory observations (classified results only; recomputed on `grid_finish_analysis`, n = 15,671).** These are descriptive. They do **not** include unclassified or retired outcomes as successful finishes.

| Observation | Verified value |
| --- | --- |
| Overall Pearson correlation of grid and classified finish | ≈ **0.65** |
| Same correlation in the 2010s (n = 3,516) | ≈ **0.77** |
| Classified results that finish in the same position they started | ≈ **12%** |
| Classified results that finish within 3 positions of grid | ≈ **53%** |
| Pole (grid = 1) classified wins | ≈ **56%** (859 pole classified results) |
| Front-row classified results that are wins | ≈ **44%** (1,711 front-row classified results) |
| Back-of-grid classified median `position_change` | **+8** (4,434 rows) |
| Classified wins from grid 16+ | **8** |

Possible (not proven) reading: classified finish is associated with grid, more tightly in the 2010s; large gains are more typical from the back among those who *are* classified. That is not evidence that grid “determines” the race, and it says nothing about retirements.

---

## 12. RQ2 details

- One race at a time. `assert_single_race` is enforced.
- Grain: driver × lap. Default race: **2024 Abu Dhabi Grand Prix** (`raceId` 1144).
- Default highlights: four classified finishers of that race (Norris, Sainz, Leclerc, Hamilton). Changing race resets highlights to that race’s top classified finishers (max 4 by default, hard cap 6).
- Y inverted for race position. Toggle: “Places from grid.”
- Highlight-on-grey; `MultiChoice` `max_items = 6`; extras ignored with a message.
- Recorded laps only. No interpolation. Short races such as the **2021 Belgian Grand Prix** have almost no trajectory.

**Coverage caveat:** 172 modern driver-races have **no lap rows**. `last_recorded_lap_position` is the last timing lap, not always the official classified finish (retirements, red flags).

**Exploratory observations** (modern driver-races with recorded laps):

| Observation | Verified value |
| --- | --- |
| Median peak gain (`max_position_gained`) | ≈ **3** positions |
| 95th percentile peak gain | ≈ **10** positions |

These are not universal F1 laws. They describe the modern timing table.

---

## 13. RQ3 details

**Pit timeline.** One selected race. X = pit lap; Y = driver; colour = `pit_duration_category`; marker size is constant so a red-flag hold does not dominate. Hover: driver, constructor, lap, stop sequence, duration, category.

**Pit overlay.** Joins on `raceId + driverId + lap`. Tests assert the overlay does not multiply rows and stays one-race grain.

**Pit timing.** First-pit lap as a fraction of race length, boxed by `pit_count_category`, classified driver-races.

**Pit count vs classified finish.** Associational only. Title and notes say a two-stop race is **not** shown as causing a better result. `no_stop` classified finishes are rare (**23 of 405** `no_stop` driver-races).

**Duration.** Histogram of `analysis_pit_duration_seconds`. Caption reports excluded unusually long / interruption stops.

**Exploratory observations (descriptive, not causal):**

| Observation | Verified value |
| --- | --- |
| Normal-service median duration | ≈ **23.4** seconds (10,854 stops) |
| Median `position_change_around_pit` | **−3** positions (lost places around the stop, when before/after laps exist) |
| One-stop classified first-pit fraction (median) | ≈ **0.42** (~40% of race distance; n = 1,572) |
| Two-stop classified first-pit fraction (median) | **0.25** (~25% of race distance; n = 2,058) |

Possible (not proven) reading: one-stop first pits tend to occur later than two-stop first pits. Weather, safety cars, and retirements are not in the model.

---

## 14. RQ4 details

**Map.** GeoViews points (not outlines). Colour = `median_first_pit_lap`. Size = `race_count` (sample size, not “importance”). Hover: circuit, country, race count, driver-race count, average stops per driver, median first-pit lap, sample-size note. Tiles need network access; Carto tiles may show an API-key watermark. Points still render.

**Comparison.** Ordered dot plot of a selected metric. Wording: “Circuit Comparison” / “Ordered by selected metric.” Not a ranking.

Approved metrics: `median_first_pit_lap`, `average_pit_stops_per_driver`, `median_pit_stops_per_driver`, `median_pit_duration`, `average_position_change_around_pit`.

**35** modern circuits. `n = 1` (Mugello) stays visible unless the user checks “5 or more races.” Algarve has 2 races and a median first-pit lap of 2.0 — documented as fragile.

**Exploratory observations (2011–2024 medians of first-pit lap):**

| Circuit | Race count | Median first-pit lap |
| --- | ---: | ---: |
| Circuit de Monaco | 13 | 25 |
| Red Bull Ring (Austria) | 13 | 24 |
| Autódromo Hermanos Rodríguez (Mexico) | 9 | 23 |
| Sepang International Circuit | 7 | 9 |
| Autodromo Internazionale del Mugello | 1 | 7 |

These are timing differences given sample size. Geography does not cause strategy. Mugello is a single-race point.

---

## 15. RQ5 details

**Metrics (drivers):** average grid, average classified finish, wins, podiums, DNF rate, race entries.  
**Metrics (constructors):** same, with `race_count` instead of `race_entries`.  
**Not a metric:** `total_points`.

Maximum **6** entities. Position-like metrics invert Y. Default demo selection: Hamilton, Alonso, Verstappen (`driverId` 1, 4, 830); metric `dnf_rate`. That is a demonstration, not a ranking.

Era summary is entries-weighted and includes denominators. Average classified finish can look “worse” in later decades because **fields grew**, not because drivers deteriorated.

**Exploratory observations:**

| Observation | Verified value |
| --- | --- |
| Entries-weighted DNF rate, 1950s | ≈ **0.45** |
| Entries-weighted DNF rate, 2020s | ≈ **0.12** |
| Driver-seasons with fewer than 3 race entries | ≈ **37%** (1,205 of 3,211) |
| Maximum season `total_points` | 1950s ≈ **57**; 2020s = **530** |

Points are not comparable across scoring eras. Short seasons make unweighted career averages noisy — hence the six-entity cap and hover of entry counts.

---

## 16. Dashboard

**Stack:** Panel (app) + HoloViews / hvPlot (charts) + Bokeh (browser) + GeoViews (map).

**Navigation tabs:** Overview | RQ1 — Grid → Finish | RQ2 — Race Progression | RQ3 — Pit Strategy | RQ4 — Circuits | RQ5 — Drivers / Constructors

**Layout pattern (each RQ tab):** heading and question → active-filter line → controls → main chart(s) → analytical notes.

**Main controls**

| Control | Where | Default |
| --- | --- | --- |
| Era | RQ1 | All eras |
| Position-change grouping | RQ1 | Starting grid band |
| Reset era | RQ1 | — |
| Grand Prix | RQ2 and RQ3 (shared) | 2024 — Abu Dhabi Grand Prix |
| Reset to default race | RQ2 | — |
| Highlighted drivers (max 6) | RQ2 | 4 classified finishers of the default race |
| Trajectory display | RQ2 | Race position |
| Pit-stop markers on trajectory | RQ2 | On |
| Circuit comparison metric | RQ4 | `median_first_pit_lap` |
| Only circuits with 5+ races | RQ4 | Off |
| Entity type | RQ5 | Driver |
| Selected entities (max 6) | RQ5 | Hamilton, Alonso, Verstappen |
| Historical metric | RQ5 | `dnf_rate` |

**Linking**

- One `race_id` drives RQ2 trajectory, RQ2 pit overlay, and RQ3 timeline.
- Changing race resets highlights (not the intersection of old names with the new grid).
- Highlighted drivers colour the trajectory; they do **not** subset the modern-window pit-count vs finish chart.
- RQ1 era does not filter RQ4/RQ5.
- RQ5 entity type swaps metric lists.

**Error handling (user-facing Alerts, not tracebacks)**

- No selected RQ5 entities
- More than 6 drivers/entities (truncated + message)
- Race with no pit stops
- Circuit filter producing no rows
- Invalid metric for entity type (`total_points` raises `VisualizationInputError`)
- Empty filtered datasets
- Generic fallback Alert for unexpected exceptions

**Data loading.** Analytical CSVs load once (`lru_cache`). View builders receive DataFrames and must not call loaders. Tests monkeypatch loaders to prove that. Shared frames are not mutated; prep works on copies.

---

## 17. Technical architecture

```text
dataset/           original Kaggle download (do not edit)
data/raw/          canonical raw copy (do not edit)
data/processed/    *_clean.csv + analytical CSVs + dictionaries
notebooks/         01 inspection, 02 cleaning, 03 features, 04 viz experiments
src/config.py      paths and window constants
src/data/          load, validate, clean, transform
src/analysis/      thin helpers over analytical tables (race / driver / strategy / circuit)
src/visualizations/ Phase 6 create_* (no Panel widgets)
src/dashboard/     Panel app: data, filters, components, layout, app
tests/             pytest
assets/            reserved for images/styles
dashboard.py       panel serve entry
main.py            CLI: validate + rebuild processed tables
```

**Separation (important for the presentation)**

| Layer | Responsibility | Must not do |
| --- | --- | --- |
| Data | Load, clean, feature-engineer, write processed CSVs | Invent tyres/weather; edit `dataset/` or `data/raw/` |
| Analysis | Small query helpers | Own charts or widgets |
| Visualization | `create_*` from prepared frames | Import Panel widgets; load CSVs; keep global filter state |
| Dashboard | Widgets → `ExplorerState` → filter copy → `create_*` → layout | Rewrite Phase 6 functions to depend on widgets |

Flow:

```text
Panel widget → ExplorerState → filtered/prepared DataFrame
      → Phase 6 visualization function → HoloViews/Bokeh → Panel layout
```

---

## 18. Technology stack

| Technology | Purpose |
| --- | --- |
| Python 3.9 | Core implementation |
| Pandas | Data preparation and analysis |
| NumPy | Numerical operations |
| Panel | Dashboard framework |
| HoloViews | Interactive visualization abstraction |
| hvPlot | High-level plotting API |
| Bokeh | Interactive browser rendering |
| GeoViews | Circuit point map |
| Matplotlib | Exploratory / notebook plots (Phase 5) |
| PyTest | Automated tests |
| Jupyter | Exploration notebooks |

The visualization stack satisfies the course requirement for a **PyViz.org-listed** library (Panel, HoloViews, hvPlot, Bokeh, GeoViews). SciPy was **not** added; interactive distributions use box plots.

---

## 19. Testing

Historical phase totals (as recorded during the project) and the **current verified suite**:

| Phase | Tests |
| --- | ---: |
| 2 Environment / structure | 7 |
| 3 Cleaning | 22 |
| 4 Feature engineering | 32 |
| 5 Visualization prep / experiments | 42 |
| 6 Visualization prototypes | 53 |
| **7 Dashboard (current `pytest -q`)** | **66 passed** |

Current files: `test_data` 5, `test_cleaning` 15, `test_transformations` 11, `test_analysis` 1, `test_visualization_prep` 10, `test_visualizations` 11, `test_dashboard` 13.

**Categories**

- Data cleaning: `\N`, grid flags, shared drives, duration categories, no zero-fill of finish
- Transformation: grains, windows, `position_change`, pit row-count, circuit n
- Visualization input validation: required columns, empty frames, metric lists
- Single-race guards for trajectory, timeline, overlay
- Six-driver / six-entity cap
- Overlay grain integrity (no duplicated `raceId+driverId+lap`; overlay length = pit rows)
- Circuit validation and min-n empty Alert
- Historical entity cap; rejection of `total_points`
- Dashboard defaults, race linking, MultiChoice race-change highlights, entity-type defaults
- Component smoke tests; components do not load CSVs; filtering does not mutate source frames

**Note for defense:** existing Phase 3/4 pipeline tests rewrite processed CSVs when `pytest` runs. `dataset/` and `data/raw/` stay untouched. Dashboard code does not write CSVs.

---

## 20. Performance

**Phase 6 — measured Bokeh render times (prototyping, after data are already in memory):**

| View | Approximate render time |
| --- | ---: |
| Grid–finish | 0.13s |
| Position / grid-band boxes | 0.04–0.05s |
| One-race trajectory | 0.24s |
| Trajectory + pit overlay | 0.25s |
| Pit timeline | 0.02s |
| Pit timing / count / duration | 0.03–0.07s |
| Circuit map | 0.17s |
| Circuit comparison | 0.02s |
| Historical / era | 0.04s |

Stored CSVs are not downsampled. The 320k-row table is never plotted whole.

**Phase 7 — dashboard measurements (builder functions + first load, not browser paint):**

| Step | Time |
| --- | --- |
| `create_explorer` first load (read all analytical CSVs, including 320k laps) | ≈ 8.4s |
| RQ1 / RQ2 / RQ3 / RQ4 / RQ5 builders after tables are in memory | ≈ 2–21 ms each |

Tables load once. `pn.depends` is per section so an RQ1 era change does not rebuild RQ5. Trajectory and pit timeline always filter to one `raceId` first. Dynamic tabs delay drawing a section until it is opened (first RQ1 scatter takes a few seconds in the browser).

---

## 21. Key analytical findings

All items below are **observed patterns** from the prepared tables. They are not causal conclusions.

### RQ1 — Observed patterns

- Grid and classified finish move together (r ≈ 0.65 overall; r ≈ 0.77 in the 2010s).
- Only about 12% of classified results finish exactly where they started; about 53% finish within three places.
- Pole converts to a classified win about 56% of the time; the front row about 44%.
- Among classified back-of-grid starts, the median change is +8 places; only eight classified wins came from grid 16+.

**Not claimed:** starting grid determines the result; retirements are included; 2010s cars “cause” a tighter correlation.

### RQ2 — Observed patterns

- In modern races with lap data, typical peak gain is about 3 places; large gains (~10) sit in the tail.
- 172 modern driver-races have no lap tape; 2021 Belgium is a real one-lap race, not a missing-data bug.

**Not claimed:** these magnitudes hold for every era or every circuit.

### RQ3 — Observed patterns

- Normal service is tightly clustered (median ≈ 23.4s); 478 stops look like interruptions by duration only.
- Around a pit, the median recorded position change is −3.
- Classified one-stop first pits sit near 40% of race distance; two-stop first pits near 25%.
- Almost no `no_stop` driver-races are classified (23/405).

**Not claimed:** two stops cause better finishes; long stops are officially red flags; around-pit losses are “bad strategy.”

### RQ4 — Observed patterns

- Monaco, Mexico, and Austria show later median first-pit laps than Sepang or Mugello in this window.
- Sample size matters: Mugello is n = 1; Algarve n = 2.

**Not claimed:** a circuit causes a strategy; later first pits are “better.”

### RQ5 — Observed patterns

- Entries-weighted DNF rate falls from about 0.45 (1950s) to about 0.12 (2020s).
- About 37% of driver-seasons have fewer than three entries.
- Maximum season points are not on the same scale across decades (57 vs 530).

**Not claimed:** later drivers are “better”; DNF decline is purely a reliability story without regulation or field-size context. The era table exists so those denominators stay visible.

---

## 22. Limitations

| Limitation | Why it matters |
| --- | --- |
| RQ1 is classified-only | Retirements never appear as “failed finishes” on the scatter. Association is among finishers. |
| Missing lap data | 172 modern driver-races have no lap rows; last recorded lap ≠ always classified finish. |
| 2021 Belgian GP | One-lap rain race: laps exist, pits do not. Trajectory is almost empty. |
| No tyre compound / stint data | Cannot discuss undercut, tyre age, or compound strategy. None is inferred. |
| No weather data | Cannot attribute pit timing to rain or safety cars from this dataset. |
| No regulation-intent data | `era` is a calendar decade, not a rules package. |
| No causal inference | Pit count vs finish, grid vs finish, and circuit timing are associations. |
| Sparse `no_stop` classified results | 23 classified `no_stop` rows; do not generalize from them. |
| Interruption-like pit durations | Labelled from duration only; no official red-flag flag. |
| Low-n circuits | Mugello n = 1; Algarve n = 2. Medians are fragile. |
| Field-size effects | Later average classified finishes can worsen because more cars classify. |
| Historical scoring changes | Raw points must not be used to rank across eras. |
| Shared drives excluded from RQ1 | Unique driver-race grain; 1950–1978 shared entries stay in `results_clean` only. |
| Map tiles need network | GeoViews tiles may show a Carto API-key watermark; points still plot. |
| Sprint races excluded | Sunday GP is the unit of analysis. |
| Qualifying is not grid | `results.grid` includes penalties and pit-lane starts. |

---

## 23. Course rubric mapping

| Requirement | How this project satisfies it |
| --- | --- |
| Data preparation | Documented pipeline: `\N` handling, typed columns, flags instead of silent deletion, analytical grains, immutable raw files, data dictionary |
| Multiple meaningful visualizations | 13 implemented views across five research questions (scatter, boxes, trajectories, marks, histogram, GeoViews map, ordered dots, lines, era heatmap) |
| Interactivity | Hover, zoom/pan/reset, era filter, race select, driver/entity MultiChoice, metric radios, overlay toggle, min-n checkbox |
| Filtering / search / selection | Searchable race list (286 GPs); capped driver and entity selectors; era and metric filters |
| Linked views | Shared `race_id` for RQ2 trajectory, overlay, and RQ3 timeline; race change resets highlights |
| Different perspectives | Historical vs modern windows; one-race vs modern-window pit distributions; map vs ordered comparison; driver vs constructor |
| PyViz library | Panel + HoloViews + hvPlot + Bokeh + GeoViews |
| Analytical capability | Five explicit RQs; associational framing; sample-size encodings; rejected misleading charts |
| Design quality | Academic layout; charts dominate; no decorative cards; P1-on-top; controlled colour; notes under each section |
| Technical implementation | Layered `src/` package; reusable `create_*` APIs; 66 pytest tests; load-once dashboard |
| Data source documentation | Kaggle / Ergast citation, observed 1950–2024 coverage, file roles, unused tables explained |
| Limitations / ethics of claims | Overview page and every RQ tab state what the chart is *not* claiming |

---

## 24. Presentation slide plan (12–16 slides)

Claude may merge slides, but should not add new statistics or a “who is the best driver” slide.

| Slide | Title | Purpose | Key content | Visual | Speaker emphasis |
| ---: | --- | --- | --- | --- | --- |
| 1 | Title | Orient the room | F1 Race Strategy Explorer; interactive PyViz dashboard; 1950–2024 history + 2011–2024 strategy; university Data Visualization Methods | Clean title; optional dashboard header screenshot | This is exploration, not a ranking product |
| 2 | Problem / motivation | Why not a PDF of charts | Too many grains and entities; static plots hide sample size and mix windows | Before/after: spaghetti vs highlight-on-grey (concept) | Interactivity enforces valid grain |
| 3 | Dataset | Source and scale | Kaggle / Ergast / Rohan Rao; **observed 1950–2024**; 1,125 races, 861 drivers, 26,759 results, 589k laps, 11,371 pits | Small stat grid | Title says 2020; our copy is 2024 |
| 4 | Data preparation | Trust the pipeline | `\N` → NA; no zero-fill; flags for grid=0, shared drives, pit duration; raw files untouched | Pipeline diagram from §5 | We cleaned without deleting history |
| 5 | Research questions | Map the talk | RQ1–RQ5 one line each; two windows | Five numbered questions | Say “associated,” not “causes” |
| 6 | Analytical architecture | Layers | Data → analysis → `create_*` → Panel state; 8 analytical tables | Architecture diagram from §17 | Viz functions do not own widgets |
| 7 | RQ1 | Grid → finish | Inverted scatter; five bands; classified-only | Screenshot: RQ1 scatter (n = 15,671) | r ≈ 0.65 / 0.77; 8 wins from 16+; retirements absent |
| 8 | RQ2 | Race progression | One race; 6-cap; no interpolation | Screenshot: 2024 Abu Dhabi trajectory | Why not 320k rows; 2021 Belgium caveat |
| 9 | RQ3 | Pit strategy | Timeline + timing + count vs finish + duration | Screenshot: pit timeline + duration caption | Row-count not `max(stop)`; associational |
| 10 | RQ4 | Circuits | Map colour = median first pit; size = n; comparison ≠ ranking | Screenshot: circuit map | Mugello n = 1 stays visible |
| 11 | RQ5 | Careers | Six lines; DNF rate; no points ranking | Screenshot: three-driver DNF lines + era table | 0.45 → 0.12; 57 vs 530 points |
| 12 | Interactive dashboard | Show the product | Tabs, shared race, defaults, Alerts | Screenshot: tab bar + active filters | Widget → state → filter → `create_*` |
| 13 | Key findings | Recap observations only | One bullet per RQ from §21 | Optional small multiples | Label “observed,” not “proved” |
| 14 | Limitations | Academic honesty | Classified-only, no tyres/weather, no causality, field size, tiles | Bullet list | This is a strength, not an apology |
| 15 | Stack and tests | Course fit | PyViz table; 66 tests; performance | Tech table | PyViz.org requirement met |
| 16 | Conclusion / demo | Close | What the tool lets a user *do*; live demo next | Dashboard Overview | Invite questions |

---

## 25. Potential defense questions

**Why this dataset?** It is a documented public Ergast-derived Kaggle dump with results back to 1950 and lap/pit tables for the modern era. That split matches two different visualization grains.

**Why Formula 1?** Many entities, two natural time windows, geographic circuits, and a real risk of misleading charts (points, spaghetti, causal pit stories). Good course material.

**Why two time ranges?** Pit stops begin in 2011. Laps begin in 1996. Strategy views stay 2011–2024 so pit and trajectory stay comparable. History (RQ1, RQ5) uses the full classified record.

**Why is RQ1 classified-only?** `results.position` is the classified finish. `positionOrder` ranks DNFs. Mixing them would put retirements on the same Y-axis as P1. The scatter would lie.

**Why exclude grid = 0?** Zero is not a starting slot. It mixes pit-lane starts and non-starters. RQ1 x-axis is `original_grid ≥ 1`.

**Why no tyre strategy?** The files have no compound or stint table. Inferring tyres from pit laps would be fiction. The project explicitly forbids it.

**Why row count instead of `max(stop)`?** 2024 Monaco (and a few other races) has stop numbers like 51 and 70 with normal ~24s durations. Row count is the number of actual stops.

**Why exclude long pits from duration stats?** The duration distribution is bimodal. A 40-minute interruption is not a 23-second service. Rows stay for count and lap; `analysis_pit_duration_seconds` is missing for those rows.

**Why invert the RQ1 Y-axis?** In F1, P1 is “up.” An inverted axis matches a timing screen and still keeps the `grid = finish` diagonal.

**Why only six drivers?** Twenty categorical colours become spaghetti. 861 lines are unreadable. Six is the approved highlight cap; the rest of the field stays grey.

**Why not plot all 320k laps?** Wrong grain. A trajectory is one race. Prep filters `raceId` first (~1,000 rows).

**Why not total points across eras?** Maximum season points move from about 57 (1950s) to 530 (2020s). That is a scoring-system change, not a performance scale.

**Why avoid causal claims?** The tables have no weather, tyres, safety-car flag, or regulation intent. Stop count vs finish is confounded. The dashboard language is associational on purpose.

**Why Panel?** Course-aligned PyViz dashboard framework. Widgets stay outside visualization functions, which keeps tests possible.

**Why GeoViews?** Circuits have lat/lng points, not shapefiles. A point map with size = sample size is the honest geographic view.

**What is the most important limitation?** No tyre or weather data, plus RQ1’s classified-only frame. Together they block “strategy caused the result” stories.

**What would you improve with more time?** Optional official red-flag join if a trusted source existed; tile provider without API-key watermark; writing Phase 3/4 pipeline tests to a temp directory so `pytest` does not rewrite processed CSVs; a recorded demo. Not a points ranking.

---

## 26. Demo flow (about 4 minutes)

Goal: show **interaction**, not a slideshow of charts.

1. **Overview (20s).** Title, 1950–2024 / 2011–2024, five questions, limitations list. Say the tool is not a ranking.
2. **RQ1 (40s).** All eras scatter, n = 15,671, inverted Y, diagonal. Hover one point. Switch era to 2010s. Mention r ≈ 0.65 vs ≈ 0.77 as an observation. Point at back-of-grid notes. Reset era.
3. **RQ2 (50s).** Default 2024 Abu Dhabi; four coloured lines, grey field, P1 at top. Toggle Places from grid, then back. Remove one driver or mention the 6-cap. Leave pit overlay on.
4. **Change race (30s).** Select another modern GP (e.g. 2011 Australian Grand Prix). Confirm highlights reset to that race’s classified finishers and the trajectory redraws.
5. **RQ3 (40s).** Same Grand Prix in the filter line. Pit timeline. Scroll to duration note (normal service vs excluded interruptions). Say count vs finish is associational.
6. **RQ4 (30s).** Map: colour = median first pit, size = n. Hover Monaco vs Sepang. Leave “5 or more races” unchecked; mention Mugello. Optionally switch comparison metric.
7. **RQ5 (30s).** Default three drivers, DNF rate. Switch metric to average classified finish (inverted). Mention points are not offered.
8. **Close (15s).** One finding + one limitation. Offer to open a race the examiner names.

Do **not** claim a constructor “has the best strategy.” Do **not** invent tyre stories.

---

## 27. Instructions for presentation generation

**Instructions for Presentation Generation**

1. Treat **this document** as the factual source of truth. Do not inspect the repo for new “insights” and do not invent them.
2. Do not invent statistics. If a number is not in this file, omit it or label it unknown.
3. Do not invent charts. Prefer **screenshots of the real dashboard** (`panel serve dashboard.py --show`).
4. Do not invent analytical conclusions. Use §21 wording: observed pattern vs not claimed.
5. Do not claim causation (pits, grid, circuits, careers).
6. Keep the presentation academic. No sports-broadcast voice, no “ultimate strategy tool” marketing.
7. Explain each research question **before** the corresponding screenshot.
8. Keep technical detail understandable: say “we filter one race before drawing laps,” not a dump of function names. Architecture slide may name the four layers.
9. Include a methodology / data-preparation slide (`\N`, classified finish, grid=0, pit row count).
10. Include limitations (slide 14). Classified-only RQ1 and no tyre/weather data must appear.
11. Demonstrate interactivity: era change, race change, 6-driver cap, shared race on RQ3, circuit metric, RQ5 metric. Do not only scroll static images.
12. Preserve historical (1950–2024) vs modern (2011–2024). Never put 1950s results on a pit map.
13. Do not add a cross-era points ranking, a tyre-strategy slide, or an 861-driver chart.
14. Default demo race is 2024 Abu Dhabi; default RQ5 names are a demo selection, not a ranking.
15. If you need a visual that was not screenshotted, describe the encoding in text rather than fabricating a plot.
16. Recommended length: 12–16 slides plus a live demo. Speaker notes should quote the defense answers in §25 when relevant.

---

## 28. Source checklist (for the human author)

Verified while writing this handoff:

- [x] README, DATA_DICTIONARY, VISUALIZATION_DECISIONS, dashboard modules, and Phase 6 `create_*` APIs were read
- [x] Current test suite: **66 passed** (`pytest -q`)
- [x] RQ1–RQ5 each have question, data, window, charts, interactions, and observations
- [x] Dashboard architecture, defaults, and linking documented
- [x] Slide plan included
- [x] Defense questions included
- [x] Exploratory statistics recomputed on analytical CSVs (correlation, pole conversion, pit medians, circuit first-pit laps, era DNF rates, points maxima)
- [x] No application logic was modified to produce this file

**End of handoff.** Generate the presentation from this file only. Wait for the student if a number is missing rather than guessing.
