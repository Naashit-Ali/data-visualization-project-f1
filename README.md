# Formula 1 Race Strategy Explorer

Development status: **Phase 7 complete — Dashboard available locally**

Interactive dashboard: **available locally** (not deployed)

---

## Overview

This university **Data Visualization Methods** project is an interactive analytical dashboard for exploring Formula 1 race outcomes and strategy.

It is **not** a collection of static charts. The intended product is a Python / PyViz dashboard that lets a user filter seasons, races, circuits, drivers, and constructors, then investigate linked views of:

- starting grid versus classified finishing position
- lap-by-lap race-position progression
- pit-stop timing, frequency, and duration
- circuit-level differences
- driver and constructor patterns

The project uses the PyViz stack (Panel, HoloViews, hvPlot, Bokeh, GeoViews) for the final application.

---

## Research questions

1. **RQ1 — Starting position.** How does starting grid position relate to classified finishing position across races, drivers, constructors, seasons, and circuits?
2. **RQ2 — Race progression.** How does a driver's race position change throughout a race?
3. **RQ3 — Pit-stop strategy.** How do pit-stop frequency and timing vary, and how are they associated with race-position changes?
4. **RQ4 — Circuit differences.** How do race performance and pit-stop patterns differ between circuits?
5. **RQ5 — Driver / constructor patterns.** How do race performance and strategic patterns differ between drivers and constructors across seasons?

Tyre-compound / stint analysis is **out of scope**. The source dataset does not contain reliable tyre information, and no external tyre dataset will be added.

Sprint races are **excluded** from the main dashboard. Sunday Grand Prix races are the unit of analysis.

---

## Dataset

- **Kaggle:** [Formula 1 World Championship (1950–2020) by Rohan Rao](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/data)
- **Original source:** Ergast Formula 1 API / database
- **Local coverage in this copy:** seasons **1950–2024**, 1,125 Grands Prix
- **Immutable originals:** `dataset/`
- **Canonical raw copy used by code:** `data/raw/`
- **Processed outputs:** `data/processed/` (see `data/processed/DATA_DICTIONARY.md`)

Ergast missing values are stored as the literal `\N`. Loaders convert that sentinel to pandas NA. Original files are never overwritten.

### Files used

**Core:** `races`, `results`, `drivers`, `constructors`, `circuits`, `status`, `lap_times`, `pit_stops`

**Supporting:** `seasons`, `qualifying`

**Present but not used in the core dashboard:** `driver_standings`, `constructor_standings`, `constructor_results`, `sprint_results`

Starting position comes from `results.grid`, not from qualifying position.

---

## Analysis windows

These windows were approved after Phase 1 inspection. Do not mix them.

| Window | Years | Used for |
|---|---|---|
| Historical | 1950–2024 | RQ1, RQ5 |
| Modern strategy | 2011–2024 | RQ2, RQ3, RQ4 |

Pit-stop data begins in 2011. Lap-position data is available from 1996, but strategy views stay in the 2011–2024 window so pit and trajectory data remain comparable.

---

## Data preparation (Phase 3)

Cleaning adds flags and types. It does **not** delete unusual historical records.

- `results.grid` is the starting position. `grid = 0` is flagged (`normal_grid` / `pit_lane_or_zero_start` / `non_starter_or_unclassified`), not treated as a normal grid slot.
- Classified finish is `results.position` (`classified_finish_position`). `positionOrder` is not used as finish position.
- Shared drives (1950–1978) stay in `results_clean` and are excluded from `grid_finish_analysis`.
- Pit-stop **count** is the number of pit-stop rows, not `max(stop)` (2024 Monaco numbering is unreliable).
- Pit durations longer than 60s are flagged; stops longer than 180s are labelled `likely_race_interruption` for duration statistics only. The rows remain for pit-count and pit-lap analysis.
- Country labels keep the original value plus `country_normalized` for USA/United States, UK, and Korea.

Run `python main.py` to validate raw files, refresh cleaned tables, and rebuild analytical tables.

---

## Feature engineering (Phase 4)

Analytical tables in `data/processed/` (see the data dictionary for full definitions):

| File | Grain | Window |
|---|---|---|
| `grid_finish_analysis.csv` | classified driver-race with grid ≥ 1 | 1950–2024 |
| `race_progression.csv` | driver × lap × race | 2011–2024 |
| `driver_race_summary.csv` | driver × race | 2011–2024 |
| `pit_stop_analysis.csv` | one pit stop | 2011–2024 |
| `pit_strategy_summary.csv` | driver × race pit profile | 2011–2024 |
| `circuit_strategy_summary.csv` | one circuit | 2011–2024 |
| `driver_season_summary.csv` | driver × season | 1950–2024 |
| `constructor_season_summary.csv` | constructor × season | 1950–2024 |

`position_change = grid - classified finish` (positive = gained places). Finish groups are position bands (`P1` … `P11+`), not historical points thresholds. Pit count is the number of pit-stop rows. Tyre compounds are not inferred.

---

## Exploratory visualization (Phase 5)

Phase 5 prototypes charts against the analytical tables. It does **not** build the
Panel dashboard, widgets, linked filters, or deployment.

- Notebook: `notebooks/04_visualization_experiments.ipynb`
- Decision log: `data/processed/VISUALIZATION_DECISIONS.md`
- Plot input helpers: `src/visualizations/prep.py` (filter / sample / cap series)
- Chart builders: `src/visualizations/` (`create_*` functions; no dashboard state)

**Exploratory status:** candidate encodings were built, inspected, and marked
KEEP / MODIFY / REJECT. Observations below are **preliminary**, not project findings.

**Preliminary candidates for Phase 6 (7 components):**

1. Grid vs Finish Explorer
2. Race Position Trajectory (inverted Y, one race)
3. Pit-Stop Timeline
4. Pit Timing / Strategy Distribution
5. Circuit point map (GeoViews)
6. Circuit comparison dot plot
7. Driver / Constructor historical explorer (selected series)

**Limitations discovered while prototyping** (still true in later phases):

- RQ1 uses classified finishes only — retirements are not in that scatter.
- Do not plot all ~320k lap rows; filter to one race first (~1,000 rows).
- `no_stop` driver-races are almost never classified (23 of 405).
- Circuit samples include n = 1 (Mugello); Algarve’s median first-pit lap is fragile.
- Raw points are not comparable across scoring eras; average classified finish
  shifts with field size.
- hvPlot violin needs SciPy (not installed); box plots and Matplotlib violins were used.

---

## Visualization prototypes (Phase 6)

Reusable HoloViews / hvPlot / GeoViews functions now exist. They accept prepared
DataFrames and explicit parameters. They do **not** create the Panel dashboard,
global widgets, or linked filters.

| Component | Function | Grain |
|---|---|---|
| Grid vs finish | `create_grid_finish_plot` | classified driver-race |
| Position-change / grid-band boxes | `create_position_change_distribution`, `create_grid_band_finish_distribution` | classified driver-race |
| Race trajectory | `create_race_trajectory` | one race, driver × lap |
| Pit timeline | `create_pit_timeline` | one race, one pit-stop |
| Pit strategy distributions | `create_pit_timing_distribution`, `create_pit_count_vs_finish`, `create_pit_duration_distribution` | driver-race / pit-stop |
| Circuit map / comparison | `create_circuit_map`, `create_circuit_comparison` | one circuit |
| Historical explorer / era | `create_historical_explorer`, `create_era_summary` | driver/constructor × season |

Notebook `04_visualization_experiments.ipynb` calls these functions.

---

## Dashboard (Phase 7)

Panel application around the Phase 6 visualization functions. Widgets update
shared state; state filters copies of the analytical tables; Phase 6 `create_*`
functions draw the charts. Visualization modules do not import Panel widgets.

### Launch

```bash
source .venv/bin/activate
panel serve dashboard.py --show
```

Alternative:

```bash
python -m src.dashboard.app
```

`dashboard.py` is the serve entry at the repository root so the `src` package
imports cleanly. `src/dashboard/app.py` holds the application code.

### Sections

| Tab | Question |
|---|---|
| Overview | Coverage, how to use, limitations |
| RQ1 — Grid → Finish | Classified finish vs starting grid (inverted Y) |
| RQ2 — Race Progression | One-race trajectory, highlight-on-grey (max 6) |
| RQ3 — Pit Strategy | Timeline, timing, count vs finish, duration (same race as RQ2) |
| RQ4 — Circuits | Point map + comparison (not a ranking) |
| RQ5 — Drivers / Constructors | Selected series (max 6) + era denominators |

### Defaults

- RQ1: all eras
- RQ2/RQ3: 2024 Abu Dhabi Grand Prix; four classified-finish highlights
- RQ4: all circuits (n = 1 visible); colour = median first pit lap
- RQ5: Hamilton / Alonso / Verstappen; metric = DNF rate (a demo selection, not a ranking)

### Key limitations

- RQ1 is classified-only
- Lap and pit views are 2011–2024, one race at a time
- Missing laps are not interpolated
- Pit count is row count; interruption stops are excluded from duration averages
- Relationships are associational, not causal
- Raw points are not compared across eras
- No tyre or weather claims

---

## Technology

- Python 3.9
- Pandas, NumPy
- Jupyter / Notebook (exploration)
- Panel, HoloViews, hvPlot, Bokeh, GeoViews
- Matplotlib (exploratory plots)
- pytest

See `requirements.txt` for pinned versions.

---

## Current project status

| Phase | Status |
|---|---|
| 1 Dataset inspection | Complete |
| 2 Environment and project structure | Complete |
| 3 Data cleaning | Complete |
| 4 Feature engineering | Complete |
| 5 Exploratory analysis | Complete |
| 6 Visualization prototypes | Complete |
| 7 Dashboard architecture | **Complete** |
| 8 Interactivity and linked views | Not started |
| 9 Testing and optimization | Not started |
| 10 Documentation and presentation | Not started |

Exploratory visualization notes are in `data/processed/VISUALIZATION_DECISIONS.md`. They are not final analytical findings.

---

## Running the project

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
pytest
```

On this machine the existing `.venv` is reused.

Jupyter:

```bash
source .venv/bin/activate
jupyter notebook notebooks/04_visualization_experiments.ipynb
```

Dashboard:

```bash
source .venv/bin/activate
panel serve dashboard.py --show
```

---

## Project structure

```text
data/raw/          canonical copy of the Kaggle/Ergast CSVs (do not edit)
data/processed/    derived analytical tables (created from Phase 3 onward)
dataset/           original download; kept untouched
notebooks/         inspection and later EDA notebooks
src/               Python package (load, clean, analyse, visualise, dashboard)
tests/             pytest checks
assets/            images and styles for later dashboard work
```

Paths are resolved from the repository root in `src/config.py`. Do not hardcode machine-specific absolute paths.
