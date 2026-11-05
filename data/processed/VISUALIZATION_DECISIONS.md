# Visualization decisions (Phase 5)

Phase 5 exploratory decisions plus **Phase 6 reusable prototypes**. These are
**not** a finished dashboard and **not** causal claims. Plot builders live in
`src/visualizations/`. Input preparation is in `src/visualizations/prep.py`.

Experiments: `notebooks/04_visualization_experiments.ipynb`.

---

## Decision matrix

| RQ | Visualization | Purpose | Interaction | Strength | Weakness | Decision |
| -- | ------------- | ------- | ----------- | -------- | -------- | -------- |
| RQ1 | Grid vs finish scatter | Association between `original_grid` and `classified_finish_position` | Hover (driver, race, year, constructor); era/year filter; pan/zoom | Diagonal clustering is visible; full 15,671 points render quickly with alpha | Dense overplotting in P8–P15; 162 constructors cannot be coloured; classified-only (no DNFs) | **KEEP** |
| RQ1 | Position-change distribution | Shape of `position_change` by grid band | Hover on box; era filter | Five bands stay readable; shows back-grid gains vs front-row stability | hvPlot violin needs SciPy (not installed); constructor split would explode | **KEEP** box; Matplotlib violin for EDA; do not add SciPy unless Phase 6 wants interactive KDE |
| RQ1 | Grid-band finish comparison | Finish-position **distributions** by starting group | Hover; optional invert Y | Communicates overlap, not only averages; pole vs back-grid P1 rates are stark | Mean-only bars would mislead; inverted Y is optional on boxes | **KEEP** as companion to the scatter |
| RQ2 | Race position trajectory | Lap-by-lap position for a selected race | Hover; zoom/pan; race picker (later); invert Y | ~1,000 rows/race is smooth; inverted Y matches “P1 on top” | 20 categorical colours; mixing races on one lap axis is meaningless | **KEEP** (one race, inverted Y) |
| RQ2 | Multi-driver highlight / top N | Compare a few drivers against the field | Selection; legend mute | Grey field + 2–4 highlights answers RQ2; top 8 is a clean alternative | Top 8 hides backmarkers; 20-colour default is spaghetti | **KEEP** highlight default; top 8 as mode |
| RQ2 | Position-change-from-grid trajectory | Places relative to starting slot vs lap | Same as trajectory; zero line | Recovery/decline is clearer than absolute position | Less like a timing screen; still needs one-race filter | **KEEP as toggle** in the trajectory component |
| RQ2 | Driver-race metric scatter (`max_position_gained` vs lost, `position_std`) | Summaries across 5,980 driver-races | Hover | Peak gain/loss is interpretable | 10% last-lap ≠ classified finish; 172 races have no laps; `position_std` is opaque | **MODIFY** into trajectory hover; not a core chart |
| RQ3 | Pit-stop timeline (driver × lap) | Who stopped when in one race | Hover (lap, duration, pit number, constructor); race context | Clearest pit encoding tested; ~20–40 marks/race | Continuous duration colour is weak for normal ~23s stops | **KEEP** |
| RQ3 | Pit markers on trajectory | Position drop at the stop | Overlay toggle | Around-pit change (median −3) becomes visible | Not sufficient alone as “strategy” | **KEEP as overlay**, not standalone |
| RQ3 | Pit timing distribution | When first (and later) stops occur | Filter classified; box by `pit_count_category` | One-stop vs two-stop first-pit fractions differ clearly | 35 overlapping circuit densities would be unreadable | **KEEP** by stop-count category |
| RQ3 | Pit count vs classified finish | Association of stop frequency with result | Hover n; classified-only default | Shows distributional difference (one/two-stop vs four-plus) | Confounded by SC/weather/DNF/circuit; `no_stop` is almost never classified (23/405) | **KEEP** with associational language and n labels |
| RQ3 | Pit duration (normal vs abnormal) | Typical service vs interruptions | Split views; hover race on abnormal | Normal service is tight (median ~23.4s); 478 interruption-length stops exist | Raw duration on one axis crushes the normal mass | **KEEP split**; **REJECT** combined raw scatter as core |
| RQ4 | Circuit point map (GeoViews) | Where modern races are, with a strategy metric | Hover (n, mean/median, country); zoom/pan; tiles | Size=`race_count` is an honest sample encoding; coordinates exist | No track outlines; geography ≠ causality; tiles need network | **KEEP** point map |
| RQ4 | Circuit comparison dot plot | Compare pit timing / stop frequency without a map | Hover sample-size note; sort by metric | 35 rows stay readable; analytical sort ≠ ranking | Median first-pit is fragile when n is tiny (Algarve 2 vs 14) | **KEEP** |
| RQ4 | Drop or hide `race_count = 1` | Reduce noise | Filter | Would hide Mugello 2020 (3.3 stops/driver) | Hiding without explanation is misleading | **REJECT** silent drop; label instead |
| RQ5 | Selected driver season timeline | Career-shaped series for a few drivers | Driver picker; hover entries/wins/DNF | 3–6 lines work; DNF rate is more comparable than points | 861 drivers cannot be shown; short seasons (<3 entries ≈ 37%) | **KEEP** (cap ~6) |
| RQ5 | Selected constructor season timeline | Same for constructors | Constructor picker | Same strengths as drivers | Regulation eras still mixed on one line | **KEEP** (cap ~6) |
| RQ5 | All-driver spaghetti / huge heatmap of names | “See everyone” | None useful | — | Unreadable | **REJECT** (`prep` raises if >6 series) |
| RQ5 | Era heatmap (DNF, grid, finish) | Decade-scale pattern with denominators | Hover n / result_records | Entries-weighted DNF falls ~0.45 → ~0.12 | Average classified finish worsens because **fields grew**, not because drivers worsened | **KEEP** with denominator table |
| RQ5 | Cross-era raw points ranking | “Who was best” | — | Points as historical records can be listed | Scoring systems changed (max season points 57 vs 530) | **REJECT** as a comparison chart |
| — | Full `race_progression` (320k rows) | — | — | One-race filter is enough (~0.1s) | Wrong grain even if render is <1s | **REJECT** |
| — | Parallel coordinates (stub) | Multi-metric driver-season profiles | — | Not needed once selected timelines exist | Abstract for the course story | **REJECT** for Phase 6 core set |

---

## Recommended core components for Phase 6 (7)

1. **Grid vs Finish Explorer** — scatter + grid-band distribution; era/year filter.
2. **Race Position Trajectory** — one race; inverted Y; highlight or top N; optional pit overlay; optional places-from-grid toggle.
3. **Pit-Stop Timeline** — driver × lap for the selected race.
4. **Pit Timing / Strategy Distribution** — first-pit fraction and classified finish by pit-count category (associational copy only).
5. **Circuit Map** — GeoViews points; size = `race_count`; colour = a strategy metric (toggle later).
6. **Circuit Comparison** — metric-ordered dot plot; sample size in hover.
7. **Driver / Constructor Historical Explorer** — selected series + era table; no points ranking.

Phase 6 implemented these as reusable functions. Panel widgets and linked filters
are **Phase 7/8**.

---

## Interactivity (what earned a later widget)

| Keep | Defer / reject |
| --- | --- |
| Hover on every core view | Decorative animation |
| Race selection linking trajectory + pit timeline | Full linked dashboard in this phase |
| Era/year filter on RQ1 | Constructor colour on the unfiltered scatter |
| Driver/constructor multi-select with a cap | Brushing that can empty every view at once |
| Map zoom/pan | Zoom as the only way to read the grid scatter |
| Dynamic titles (race, year, n) | |

---

## Performance

| Input | Approx. Bokeh render | Action |
| --- | --- | --- |
| Grid–finish scatter, 15,671 rows | ~0.1 s | Plot all; sample only if a client lags |
| One race trajectory, ~1,000 rows / ≤24 drivers | ~0.05–0.15 s | Filter by `raceId` first |
| Pit timeline, one race | ~0.02 s | Filter by `raceId` first |
| Circuit map, 35 points | ~0.1 s (with tiles) | Keep all circuits |
| Entire `race_progression` (320,274 rows) | ~0.8 s but **wrong chart** | Never plot unfiltered |

Stored CSVs are not downsampled. `src/visualizations/prep.py` samples only for
optional scatter density.

hvPlot violin (`univariate_kde`) requires SciPy, which is **not** in `requirements.txt`.
Box plots and Matplotlib violins were used instead.

---

## Encoding notes

- **Invert Y** on race position, classified-finish boxes, and average classified
  finish so P1 is at the top.
- **RQ1 scatter Y-axis is now inverted** (Phase 6 change): P1 at the top is clearer
  as an F1 reading; the diagonal is still `grid = finish`. `invert_yaxis=False`
  remains available.
- Categorical colour only for small selections (≤ 6).
- Circuit marker size encodes **sample size**, not “importance”.
- Pit duration colour: prefer category (normal / unusually long / interruption) over a
  continuous scale on normal-service stops.

---

## Phase 5 decisions approved for Phase 6

1. SciPy was **not** added. Interactive charts use box plots.
2. Circuit map colour is **`median_first_pit_lap`**. Hover includes circuit, country,
   race_count, driver_race_count, average_pit_stops_per_driver, median_first_pit_lap.
3. Trajectory default is **highlight-on-grey**, cap 6.
4. Raw points are not a comparison metric.
5. Low-n circuits stay visible; `min_race_count` defaults to off.

---

## Phase 6 prototype catalogue

| Component | Function | Input / grain | Interaction | Limitations | Status |
| --- | --- | --- | --- | --- | --- |
| Grid vs finish scatter | `create_grid_finish_plot` | `grid_finish_analysis` (classified driver-race) | Hover, zoom/pan, optional era via prep, optional colour by change | Classified-only; dense midfield | **Included** |
| Position-change box | `create_position_change_distribution` | same, `group_by` era or grid band | Hover | No violin (no SciPy) | **Included** |
| Grid-band finish box | `create_grid_band_finish_distribution` | same; five disjoint `grid_group`s | Hover; inverted Y | — | **Included** |
| Race trajectory | `create_race_trajectory` | one `raceId` of `race_progression` | Hover; highlight ≤6; Y toggle; optional pit overlay | Must filter race first; no interpolated laps | **Included** |
| Pit timeline | `create_pit_timeline` | one `raceId` of `pit_stop_analysis` | Hover | Size is constant (not raw interruption duration) | **Included** |
| Pit overlay marks | `create_pit_overlay_marks` / optional arg | `prepare_pit_overlay` on raceId×driverId×lap | Hover | Does not join or multiply rows | **Included** |
| Pit timing box | `create_pit_timing_distribution` | classified `pit_strategy_summary` | Hover | `no_stop` has no fraction | **Included** |
| Pit count vs finish | `create_pit_count_vs_finish` | classified driver-races | Hover | Associational title; no trendline | **Included** |
| Pit duration hist | `create_pit_duration_distribution` | `analysis_pit_duration_seconds` | Hover; excluded-count table | Raw duration unused | **Included** |
| Circuit map | `create_circuit_map` | `circuit_strategy_summary` points | Hover, zoom/pan; optional min n | No outlines; tiles need network; no geographic causality | **Included** |
| Circuit comparison | `create_circuit_comparison` | same; controlled metric set | Hover sample size | Analytical sort ≠ ranking | **Included** |
| Historical explorer | `create_historical_explorer` | prepared driver/constructor seasons | Hover; ≤6 series; invert on position metrics | `total_points` rejected | **Included** |
| Era summary | `create_era_summary` | `prepare_era_metric_table` | Heatmap + denominator table | Field size changes by decade | **Included** |
| Parallel coordinates | `parallel_coordinates_plot` | — | — | Rejected in Phase 5 | **Excluded** |

Functions take prepared frames and explicit parameters. They do **not** own Panel
widgets or global filter state.

---

## Phase 7 — Dashboard architecture

Launch: `panel serve dashboard.py --show`  
or `python -m src.dashboard.app`

### Architecture

```
Panel widget → ExplorerState → filter/prep copy → Phase 6 create_* → HoloViews → layout
```

| Module | Role |
| --- | --- |
| `src/dashboard/data.py` | Load analytical CSVs once (`lru_cache`); defaults and catalogues |
| `src/dashboard/filters.py` | `ExplorerState` + widgets (no plot calls) |
| `src/dashboard/components.py` | View builders; call Phase 6 functions; no file I/O |
| `src/dashboard/layout.py` | Overview copy and tab chrome |
| `src/dashboard/app.py` | Wire state to views; `create_app` / `create_explorer` |

Phase 6 visualization modules were not rewritten to depend on Panel.

### Default state

| Control | Default | Reason |
| --- | --- | --- |
| RQ1 era | All eras | Full classified history |
| Race | 2024 Abu Dhabi Grand Prix | Complete modern race used in Phase 5/6 |
| Highlighted drivers | 4 classified finishers of that race | Under the 6-cap; highlight-on-grey |
| Trajectory Y | Race position (inverted) | Places-from-grid is a toggle |
| Pit overlay | On | Same race as RQ2 |
| Circuit colour / metric | `median_first_pit_lap` | Approved encoding |
| Min race count | Off (0) | n = 1 circuits stay visible |
| RQ5 type / ids | Drivers 1, 4, 830 | Demo selection, not a ranking |
| RQ5 metric | `dnf_rate` | More comparable across scoring eras than points or average finish |

### Linking

- One `race_id` drives RQ2 trajectory, RQ2 overlay, and RQ3 timeline.
- Changing race resets highlights to that race’s top classified finishers.
- Highlighted drivers colour the trajectory; they do not subset the pit-count vs finish chart (that view is modern-window, not one-race).
- RQ1 era does not filter RQ4/RQ5 windows.
- RQ5 entity type swaps metric lists (`race_entries` vs `race_count`).

### Widget decisions

- Race: searchable `Select` of `YYYY — race name`
- Drivers / entities: `MultiChoice` with `max_items=6`; extras truncated with a message
- Circuit sample filter: checkbox “5 or more races”, default off
- Reset buttons for era and default race
- Race / entity-type changes suppress the MultiChoice value-trim callback so default highlights are not reduced to the name intersection with the previous race

### Rejected dashboard features

- Sidebar that filters every tab through one constructor dropdown
- Cross-era points ranking
- Plotting all 320k laps
- Violin plots (SciPy)
- Parallel coordinates
- Tyre / weather controls
- Deployment / auth / theming beyond a light academic layout

### Performance

Tables load once. Trajectory and pit timeline always filter to one `raceId` before plotting. Unrelated widgets do not rebuild every view (`pn.depends` is per section).

---

## Explicit non-claims

Do not interpret these prototypes as evidence that:

- pit-stop count **causes** finishing position
- starting grid **alone determines** race outcome
- a circuit **causes** a strategy
- one driver or constructor is historically **best**
- 1950s and 2020s points are comparable
