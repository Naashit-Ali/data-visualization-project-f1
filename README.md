# Formula 1 Race Strategy Explorer

University **Data Visualization Methods** project.

An interactive Python dashboard for exploring Formula 1 **historical race outcomes (1950–2024)** and **modern pit-and-progression strategy (2011–2024)**.

**Status:** Phases 1–7 complete. Dashboard runs locally. Presentation / final report (Phase 8) is not started.

```bash
source .venv/bin/activate
panel serve dashboard.py --show
```

Then open [http://localhost:5006/dashboard](http://localhost:5006/dashboard).

---

## What this project is

A **PyViz analytical explorer**. A user filters eras, races, circuits, drivers, and constructors, then inspects linked charts of:

1. starting grid versus classified finishing position
2. lap-by-lap race-position change in one Grand Prix
3. pit-stop timing, count, and duration
4. circuit-level pit patterns (with sample size)
5. a small number of driver or constructor careers, plus era denominators

The work is **descriptive visualization**. Charts show associations, distributions, and sample size. They do not forecast races, rank “best” drivers, or claim that grid, pits, or geography *cause* results.

### What this project is not

- a machine-learning model or predictor
- a tyre-strategy simulator (the source files have no reliable tyre compounds)
- a weather-strategy study (no weather table)
- a championship-points ranking across eras (scoring systems changed)
- a sprint-race analysis (Sunday Grands Prix only)

---

## Research questions

| ID | Question | Window |
|---|---|---|
| **RQ1** | How strongly is starting position associated with classified finishing position, and where do large position gains occur? | 1950–2024 |
| **RQ2** | Within a selected race, how do drivers’ positions change throughout the race? | 2011–2024 |
| **RQ3** | When do pit stops occur, how frequently are they made, and how are pit-stop patterns associated with classified finishing position? | 2011–2024 |
| **RQ4** | How do pit timing and stop-frequency patterns differ across circuits? | 2011–2024 |
| **RQ5** | How do selected drivers or constructors differ in historical performance and reliability across eras? | 1950–2024 |

---

## Dataset

| Item | Detail |
|---|---|
| **Kaggle** | [Formula 1 World Championship (1950–2020) by Rohan Rao](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/data) |
| **Original database** | Ergast Formula 1 API / database |
| **Coverage in this copy** | Seasons **1950–2024**, 1,125 Grands Prix, 861 drivers, 212 constructors, 77 circuits |
| **Canonical files used by code** | `data/raw/` |
| **Processed outputs** | `data/processed/` |
| **Missing-value sentinel** | Ergast `\N` is converted to pandas NA on load. Original CSVs are never overwritten. |

Starting position is `results.grid`, **not** qualifying position. Sprint races are excluded.

### Files used

**Core:** `races`, `results`, `drivers`, `constructors`, `circuits`, `status`, `lap_times`, `pit_stops`

**Supporting:** `seasons`, `qualifying`

**Present, not used in the dashboard:** `driver_standings`, `constructor_standings`, `constructor_results`, `sprint_results`

`data/raw/` is the copy the pipeline reads. An extra `dataset/` folder, if present, is only the original download. It is **not** required to serve the dashboard.

### Why two analysis windows

| Window | Years | Used for | Why |
|---|---|---|---|
| Historical | 1950–2024 | RQ1, RQ5 | Classified grid/finish and career series exist for the full championship era |
| Modern strategy | 2011–2024 | RQ2, RQ3, RQ4 | Pit-stop rows begin in 2011. Lap times exist from 1996, but strategy views stay in 2011–2024 so pits and trajectories remain comparable |

Do not mix 1950s classified results onto a modern pit map.

---

## Approach (methods)

The project is a **layered visualization pipeline**, not a single notebook of charts.

```text
Kaggle / Ergast CSVs
        ↓
data/raw/          (untouched originals used by code)
        ↓
validate           (keys, types, windows, missingness)
        ↓
clean              (flags and types; unusual rows kept)
        ↓
feature tables     (one grain per research question)
        ↓
prep + create_*    (HoloViews / hvPlot / GeoViews; no Panel widgets)
        ↓
Panel dashboard    (widgets → state → filtered copies → charts)
```

### Method choices

| Choice | What we did | Why |
|---|---|---|
| **Descriptive, not inferential** | No regression “effects”, no p-values as the story | The course product is visual analysis with honest denominators |
| **Associational language** | “associated with”, never “causes” | Grid, pits, and circuits are confounded by safety cars, weather, reliability, field size |
| **Grain-first tables** | Each CSV has one explicit grain (result, lap, pit, circuit, season) | Shared drives and multi-stop races break “one driver, one race” |
| **Filter before plot** | One `raceId` before ~320k laps | Plotting the full lap file is the wrong chart even if it renders |
| **Invert position axes** | P1 at the **top** | Matches how a timing screen is read |
| **Small categorical colour** | At most 6 highlighted series | 861 drivers cannot share a legend |
| **Sample size as size / hover** | Circuit marker size = `race_count` | n = 1 (Mugello) stays visible; it is not “importance” |
| **No silent drops** | Flags instead of deleting odd records | `grid = 0`, long pits, shared drives are historically real |
| **Reusable chart functions** | Phase 6 `create_*` stay Panel-independent | Same plots in the notebook and the dashboard; easier to test |

Column definitions: `data/processed/DATA_DICTIONARY.md`.  
Keep / reject encodings: `data/processed/VISUALIZATION_DECISIONS.md`.

---

## Libraries (and the job of each)

Python **3.9**, packages pinned in `requirements.txt`.

### Data and tests

| Library | Version | Role |
|---|---|---|
| **pandas** | 2.3.3 | Load CSVs, joins, group-bys, analytical tables |
| **numpy** | 2.0.2 | Numeric flags, marker sizes, weighted means |
| **pytest** | 8.4.2 | Grain, windows, caps, dashboard construction |

### Exploration

| Library | Version | Role |
|---|---|---|
| **Jupyter / Notebook** | 1.1.1 / 7.5.7 | Phases 1 and 5 inspection (`notebooks/`) |
| **Matplotlib** | 3.9.4 | Static EDA (including violins). Interactive charts do **not** use SciPy KDE |

SciPy is **not** installed. hvPlot violin needs it, so interactive distributions are **box plots**.

### Interactive visualization (PyViz)

| Library | Version | Role |
|---|---|---|
| **Panel** | 1.4.5 | Dashboard layout, tabs, widgets, `pn.depends` |
| **param** | 2.2.1 | `ExplorerState` (shared filter state) |
| **HoloViews** | 1.20.2 | Plot objects, overlays, layouts |
| **hvPlot** | 0.11.3 | pandas → scatter, line, box, heatmap, table |
| **Bokeh** | 3.4.3 | Browser rendering: hover, pan, zoom, toolbar |
| **GeoViews** | 1.12.0 | Circuit **point** map (not track outlines) |
| **Cartopy / Shapely / pyproj** | 0.23.0 / 2.0.7 / 3.6.1 | GeoViews coordinate support |
| **colorcet** | 3.1.0 | Colour maps used through HoloViews |

There is **no React, D3, or Plotly** app. The served product is Panel + Bokeh.

---

## From start to finish (what each phase did)

### Phase 1 — Dataset inspection

Inspected every CSV: grain, keys, `\N` missingness, year coverage, sprint vs Sunday races.

**Approved decisions that still bind later phases:**

- historical window 1950–2024 for RQ1 / RQ5
- modern window 2011–2024 for RQ2–RQ4
- Sunday Grands Prix only
- start = `results.grid`, not qualifying
- no tyre or weather join
- no causal claims

Notebook: `notebooks/01_data_exploration.ipynb`.

### Phase 2 — Environment and structure

Created `.venv`, pinned `requirements.txt`, and a `src/` package so paths resolve from the repository root (`src/config.py`). No machine-specific absolute paths.

Layout:

```text
data/raw/          canonical Ergast CSVs (do not edit)
data/processed/    cleaned + analytical tables
notebooks/         inspection and visualization experiments
src/               load, clean, validate, transform, visualise, dashboard
tests/             pytest
dashboard.py       Panel serve entry
main.py            validate → clean → rebuild analytical tables
```

### Phase 3 — Cleaning

Cleaning **adds types and flags**. It does not delete unusual historical rows.

| Rule | Implementation |
|---|---|
| Missing values | `\N` → pandas NA; never filled with 0 |
| Starting grid | `results.grid`; `grid = 0` flagged (`pit_lane_or_zero_start` / `non_starter_or_unclassified`), not treated as a normal slot |
| Classified finish | `results.position` as `classified_finish_position`. `positionOrder` is **not** the finish used in RQ1 |
| Shared drives (1950–1978) | Kept in `results_clean`; excluded from `grid_finish_analysis` |
| Pit count | **Row count**, not `max(stop)` (2024 Monaco stop numbers are unreliable) |
| Pit duration | `normal_service` ≤ 60s; `unusually_long` 60–180s; `likely_race_interruption` > 180s. Long rows stay for count/lap views; they are dropped only from the normal-service duration histogram |
| Countries | Original label kept; `country_normalized` only for USA / United States, UK, United Kingdom, Korea / South Korea |

Code: `src/data/cleaning.py`, `src/data/validation.py`. Notebook: `notebooks/02_data_cleaning.ipynb`.

### Phase 4 — Feature engineering

Built **eight analytical tables**, each with one grain and one window.

| File | Grain | Window | Serves |
|---|---|---|---|
| `grid_finish_analysis.csv` | classified driver-race, grid ≥ 1, not shared drive (15,671 rows) | 1950–2024 | RQ1 |
| `race_progression.csv` | driver × lap × race | 2011–2024 | RQ2 |
| `driver_race_summary.csv` | driver × race | 2011–2024 | defaults, highlights |
| `pit_stop_analysis.csv` | one pit-stop row | 2011–2024 | RQ3 |
| `pit_strategy_summary.csv` | driver × race pit profile | 2011–2024 | RQ3 |
| `circuit_strategy_summary.csv` | one circuit (35 modern venues) | 2011–2024 | RQ4 |
| `driver_season_summary.csv` | driver × season | 1950–2024 | RQ5 |
| `constructor_season_summary.csv` | constructor × season | 1950–2024 | RQ5 |

**Derived fields used in charts:**

- `position_change = grid − classified finish` (positive = gained places)
- `grid_group`: front row (1–2), 3–5, 6–10, 11–15, 16+
- `finish_group`: P1, P2, P3, P4–P10, P11+ (position bands, **not** historic points thresholds)
- `era`: 1950s … 2020s
- pit timing as a fraction of race length (early / middle / late) when `race_lap_count` is valid
- entries-weighted DNF rate: `dnf_count / result_records`

Tyre compounds are **not** inferred from pit laps.

Code: `src/data/transformation.py`. Notebook: `notebooks/03_feature_engineering.ipynb`.

Rebuild everything from raw:

```bash
python main.py
```

### Phase 5 — Exploratory visualization

Prototyped encodings against the analytical tables. Marked each candidate **KEEP / MODIFY / REJECT**. Did **not** build the dashboard yet.

**Kept for later phases:**

1. Grid vs finish scatter
2. Position-change and grid-band box plots
3. One-race inverted-Y trajectory, highlight-on-grey
4. Pit timeline + optional overlay on the trajectory
5. Pit timing, count vs finish, split duration
6. Circuit point map + ordered comparison
7. Selected driver/constructor series + era table

**Rejected:** all-driver spaghetti, cross-era raw points ranking, plotting all 320k laps, silent drop of n = 1 circuits, parallel coordinates, combined raw pit-duration scatter.

Notebook: `notebooks/04_visualization_experiments.ipynb`.  
Log: `data/processed/VISUALIZATION_DECISIONS.md`.

### Phase 6 — Reusable visualization functions

HoloViews / hvPlot / GeoViews builders that take a **prepared DataFrame** and explicit parameters. They do **not** import Panel widgets.

| Function | Chart | Encoding |
|---|---|---|
| `create_grid_finish_plot` | scatter | x = grid, y = classified finish (P1 on top); optional colour by place change; true integer positions (stacked pairs share a pixel; alpha shows density) |
| `create_position_change_distribution` | box | `position_change` by grid band or era |
| `create_grid_band_finish_distribution` | box | finish by starting group; inverted Y |
| `create_race_trajectory` | line + points | one race; grey field + ≤6 highlights; Y = position or places from grid; optional pit marks |
| `create_pit_timeline` | marks | driver × lap for one race |
| `create_pit_timing_distribution` | box | first-pit fraction by stop-count category |
| `create_pit_count_vs_finish` | box | classified finish by `pit_count_category` (associational) |
| `create_pit_duration_distribution` | histogram | normal-service seconds only |
| `create_circuit_map` | GeoViews points | colour = median first-pit lap; size = race count; OSM tiles |
| `create_circuit_comparison` | ordered dots | analytical sort, not a ranking |
| `create_historical_explorer` | line + scatter | ≤6 series; `total_points` rejected |
| `create_era_summary` | heatmap + table | colour scaled **within each metric**; denominators beside DNF / finish |

Input filters, caps, and hover columns live in `src/visualizations/prep.py`. Shared fonts, tools, and palettes live in `src/visualizations/style.py`.

**Interactivity on every core view:** hover, pan, wheel zoom, box zoom, reset. Hover on overlay lines is disabled where it would steal the scatter tooltip (RQ1 diagonal; grey field on RQ2).

### Phase 7 — Dashboard

Panel application around the Phase 6 functions.

```text
widget  →  ExplorerState  →  filter a copy  →  prep  →  create_*  →  HoloViews pane
```

| Module | Role |
|---|---|
| `dashboard.py` | Serve entry (`panel serve dashboard.py --show`) |
| `src/dashboard/app.py` | Wire state to views (`create_app`, `create_explorer`) |
| `src/dashboard/data.py` | Load analytical CSVs **once** (`lru_cache`); default race and highlights |
| `src/dashboard/filters.py` | `ExplorerState` + widgets (no plot construction) |
| `src/dashboard/components.py` | View builders; catch empty filters as messages, not tracebacks |
| `src/dashboard/layout.py` | Tabs, overview copy, filter banners, notes |
| `src/dashboard/styles.py` | Light academic CSS (cream page, dark text, red accent) |

**Tabs:** Overview · RQ1 Grid → Finish · RQ2 Race Progression · RQ3 Pit Strategy · RQ4 Circuits · RQ5 Drivers / Constructors

**Linking**

- One `race_id` drives RQ2 trajectory, pit overlay, and RQ3 timeline.
- Changing race resets highlights to that race’s classified finishers (max 6).
- RQ1 era does not leak into modern RQ4/RQ5 windows.
- RQ5 entity type swaps the metric list (`race_entries` vs `race_count`).

**Defaults**

- RQ1: all eras
- RQ2/RQ3: 2024 Abu Dhabi Grand Prix; four classified-finish highlights
- RQ4: all 35 circuits (n = 1 visible); colour = median first-pit lap
- RQ5: Alonso / Hamilton / Verstappen; metric = DNF rate (a **demonstration**, not a ranking)

**UI**

- Forced light theme so macOS dark mode does not grey out markdown
- Centered page, filter banner, notes under charts
- Charts keep most of the height; no decorative KPI theatre

---

## Visual encoding (how to read the charts)

| View | Position | Colour | Size | Caution |
|---|---|---|---|---|
| RQ1 scatter | Grid → finish; P1 at top; dashed `grid = finish` | Green = gained places, red = lost (RdYlGn) | Fixed; alpha 0.45 | Classified finishes only; same integer pairs stack |
| RQ1 boxes | Finish or place-change by band | Neutral | — | Overlap matters more than means |
| RQ2 trajectory | Lap → position (P1 at top) | ≤6 highlights; field grey | — | Missing laps are **not** interpolated |
| RQ3 timeline | Driver × pit lap | Constructor / category | Constant (not raw interruption duration) | Count = number of pit rows |
| RQ3 count vs finish | Finish by stop category | — | — | Association, not “two stops cause a better result” |
| RQ4 map | Longitude, latitude | Median first-pit lap (Viridis) | √ race count | Location is not a cause; OSM basemap, not Carto |
| RQ4 comparison | Metric → circuit | Race count | Marker ~ n | Sort is analytical, not “best circuit” |
| RQ5 lines | Year → selected metric | One colour per name (≤6) | — | `total_points` is blocked |
| RQ5 heatmap | Era × metric | **Within-metric** min–max | — | Average finish rises as fields grew; use the denominator table |

---

## Testing

```bash
source .venv/bin/activate
pytest
```

| File | Checks |
|---|---|
| `tests/test_data.py` | Raw files, columns, `\N` → NA, expected row counts |
| `tests/test_cleaning.py` | Windows, flags, no silent drops |
| `tests/test_transformations.py` | Analytical grains and derived fields |
| `tests/test_analysis.py` | Analysis helpers |
| `tests/test_visualization_prep.py` | Caps, filters, rejected metrics |
| `tests/test_visualizations.py` | `create_*` objects, invert-Y, 6-series cap |
| `tests/test_dashboard.py` | Defaults, race linking, empty selection, no CSV reload inside builders |

`python main.py` and some pytest fixtures **rewrite processed CSVs** from `data/raw/`. They do not touch `data/raw/`.

If `dataset/` was removed, `test_original_dataset_folder_still_exists` fails. The dashboard does not need that folder.

---

## Running the project

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py          # validate, clean, rebuild analytical tables
pytest
panel serve dashboard.py --show
```

Alternative app entry (same UI):

```bash
python -m src.dashboard.app
```

Jupyter (Phase 5/6 experiments):

```bash
source .venv/bin/activate
jupyter notebook notebooks/04_visualization_experiments.ipynb
```

Serve from the **repository root** so `import src` works. After code changes, stop the server (Ctrl+C) and start it again; a running `panel serve` does not always reload Python modules.

---

## Project structure

```text
f1-project/
├── dashboard.py                 Panel serve entry
├── main.py                      validate → clean → feature tables
├── requirements.txt
├── README.md
├── data/
│   ├── raw/                     Ergast CSVs used by code (do not edit)
│   └── processed/               *_clean.csv + analytical tables
│       ├── DATA_DICTIONARY.md
│       └── VISUALIZATION_DECISIONS.md
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_feature_engineering.ipynb
│   └── 04_visualization_experiments.ipynb
├── src/
│   ├── config.py                paths and window constants
│   ├── data/                    load, validate, clean, transform
│   ├── analysis/                helpers used by features
│   ├── visualizations/          Phase 6 create_* (no Panel widgets)
│   └── dashboard/               Phase 7 Panel app
├── tests/
└── assets/
```

---

## Limitations (keep these in the defense)

- **RQ1 is classified-only.** Retirements are not on that scatter.
- **Lap and pit views are 2011–2024** and one race at a time.
- **Missing laps are not interpolated** (for example the 2021 Belgian Grand Prix is almost empty).
- **Pit count is the number of pit-stop rows**, not the printed stop number.
- Stops longer than 180s are treated as **likely race interruptions** in the duration histogram only.
- **`no_stop` classified finishes are rare** (23 of 405 in the modern window).
- Circuit n = 1 stays visible; medians with n = 2 (Algarve) are fragile — hover the sample-size note.
- **Raw championship points are not compared across eras** (season maximums range from 57 to 530).
- Average classified finish **worsens as fields grow**; that is a denominator issue, not a skill ranking.
- Map tiles need a network. The basemap is **OpenStreetMap** (Carto’s free tiles watermark “API key required”).
- Relationships are **associational**. No tyre or weather claims.

---

## Explicit non-claims

Do not read the dashboard as evidence that:

- pit-stop count **causes** finishing position
- starting grid **alone determines** the result
- a circuit **causes** a strategy
- one driver or constructor is historically **best**
- 1950s points and 2020s points are the same quantity

---

## Further documentation

| File | Use |
|---|---|
| `data/processed/DATA_DICTIONARY.md` | Grain, columns, windows, row counts |
| `data/processed/VISUALIZATION_DECISIONS.md` | KEEP / REJECT encodings and dashboard architecture |
| `PROJECT_GUIDE.md` | Oral-defense walkthrough |
| `PROJECT_PRESENTATION_HANDOFF.md` | Presentation notes |

---

## Status

| Phase | What | Status |
|---|---|---|
| 1 | Dataset inspection | Complete |
| 2 | Environment and structure | Complete |
| 3 | Cleaning and validation | Complete |
| 4 | Feature engineering | Complete |
| 5 | Exploratory visualization | Complete |
| 6 | Reusable chart functions | Complete |
| 7 | Panel dashboard (linked views, light UI) | **Complete** |
| 8 | Slides / video / final report | Not started |
