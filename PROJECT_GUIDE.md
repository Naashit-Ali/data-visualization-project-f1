# F1 Race Strategy Explorer — Your Project Guide

This is written for **you**, before the presentation and defense.

It is not a README and not a slide script. It is a senior teammate walking you through the whole project so you can explain it calmly to a professor.

Facts here match the actual implementation, data dictionary, visualization decisions, and the last full test run: **66 passed**.

Launch the dashboard when you want to practise:

```bash
source .venv/bin/activate
panel serve dashboard.py --show
```

---

## What is this project?

You built an **interactive analytical dashboard** called **F1 Race Strategy Explorer**. It is a Python app. Someone opens it in a browser, chooses filters, and explores Formula 1 history and modern race strategy through charts that update together.

You did **not** build a predictor. You did **not** build a “best driver” ranking. You did **not** add tyre or weather data from outside the project. You built a tool that lets a person **look carefully** at official race data and ask five research questions without lying to themselves about what the data can prove.

The data is the public **Kaggle Formula 1 World Championship** dataset (Rohan Rao), originally from the **Ergast** database. The Kaggle title still says 1950–2020. Your copy actually covers **1950–2024**: 75 seasons, 1,125 Grands Prix, 861 drivers, 212 constructors. You never edited the original download. Code always reads a raw copy, then writes *derived* processed tables.

You are trying to understand a few honest things:

- If a driver starts near the front and **finishes classified**, how often do they also finish near the front?
- Inside **one** modern race, how do positions move lap by lap?
- When do pit stops happen, how many are there, and how does that sit next to classified finish — as a **pattern**, not as a cause?
- Do pit timing and stop frequency look different across circuits, once you can see sample size?
- How do a **few** selected drivers or constructors differ across decades on things that are actually comparable (not raw championship points)?

You needed a dashboard because static charts break this dataset. 15,671 classified grid-to-finish points are too dense to print once and forget. 320,274 modern lap rows are the wrong thing to plot all at once. 861 drivers cannot share one colour legend. A professor should be able to **pick a race**, **highlight four drivers**, then **see the same race’s pit timeline** without you exporting ten PDFs.

Inside the dashboard the user does this:

1. Reads the Overview (what the tool is, what it is not).
2. Looks at starting grid vs classified finish, then changes **era**.
3. Picks a Grand Prix and up to six drivers, watches the trajectory, optionally sees pit marks.
4. Stays on that same race for the pit timeline, then looks at modern-window pit timing, count vs finish, and duration.
5. Looks at a world map of circuits and an ordered comparison (not a ranking).
6. Picks up to six drivers or constructors and one historical metric.

The five research questions, in the wording on the dashboard:

1. **RQ1.** How strongly is starting position associated with classified finishing position, and where do large position gains occur?
2. **RQ2.** Within a selected race, how do drivers’ positions change throughout the race?
3. **RQ3.** When do pit stops occur, how frequently are they made, and how are pit-stop patterns associated with classified finishing position?
4. **RQ4.** How do pit timing and stop-frequency patterns differ across circuits?
5. **RQ5.** How do selected drivers or constructors differ in historical performance and reliability across eras?

If you remember nothing else: **two time windows**. History (1950–2024) for RQ1 and RQ5. Modern strategy (2011–2024) for RQ2, RQ3, and RQ4, because pit-stop rows only start in 2011.

---

## The whole project as one flow

```text
Kaggle Dataset
      ↓
Raw CSV Files
      ↓
Data Cleaning
      ↓
Data Validation
      ↓
Feature Engineering
      ↓
Analytical Tables
      ↓
Visualization Functions
      ↓
Panel Dashboard
      ↓
Interactive Analysis
      ↓
Research Findings
```

**Kaggle Dataset → Raw CSV Files.**  
You downloaded a public Formula 1 dump. You keep it in `dataset/` and a working copy in `data/raw/`. Those folders are the originals. The app is not allowed to overwrite them. Ergast stores “missing” as the text `\N`. Your loader turns that into a real empty value.

**Raw CSV Files → Data Cleaning.**  
Cleaning does **not** mean “delete weird history.” It means: give columns proper types, flag strange cases (grid = 0, shared drives, 40-minute pit stops), and keep every raw row. You still have 1,125 races and 26,759 result records after cleaning.

**Data Cleaning → Data Validation.**  
Tests and validation checks ask: did we lose rows we should not lose? Did we invent a finish of 0? Did we treat `positionOrder` as the classified finish? Did 2021 Belgium keep laps and *not* invent pits?

**Data Validation → Feature Engineering.**  
Now you *compute* things the raw files do not give you: places gained, grid bands, pit-stop **row** counts, first-pit fraction of race distance, DNF rate, decade labels.

**Feature Engineering → Analytical Tables.**  
You write new CSVs, one grain each. Example: one row per classified driver-race for RQ1; one row per driver-lap for RQ2; one row per circuit for RQ4. The dashboard reads these. It does not rebuild history on every click.

**Analytical Tables → Visualization Functions.**  
Functions named `create_*` take a **prepared DataFrame** and return a HoloViews / Bokeh / GeoViews chart. They do not open CSV files. They do not know what a Panel dropdown is. That is deliberate, so you can test a chart without launching a website.

**Visualization Functions → Panel Dashboard.**  
Panel is the website. Widgets change a small state object. The app filters a **copy** of a table, calls `create_*`, and puts the chart on the page.

**Panel Dashboard → Interactive Analysis.**  
A user changes era, race, drivers, circuit metric, or historical metric. Linked views (same race on RQ2 and RQ3) update. Empty or illegal filters show a friendly message, not a Python traceback.

**Interactive Analysis → Research Findings.**  
What you can honestly say is on the charts: associations, distributions, sample sizes. What you cannot say is “this pit strategy caused that result.”

---

## The dataset, as if you just opened it

**Grain** means: *what does one row stand for?*

If you mix grains, charts lie. A results row is not a lap. A pit-stop row is not “the driver’s whole strategy.” A circuit row is not a ranking of tracks. You spent a lot of this project protecting grain.

### `races.csv`

- **One row = one Grand Prix** (one Sunday race on the calendar).
- **Why we need it:** year, name, date, which circuit, so every other table can say “this was the 2024 Abu Dhabi Grand Prix.”
- **Example in your head:** `2024, Abu Dhabi Grand Prix, Yas Marina, raceId 1144`.

### `results.csv`

- **One row = one official result record** for a driver in a race.
- **Why we need it:** starting grid, classified finish, status (finished / retired / DSQ…), points.
- **Watch the grain:** historically, two rows can share the same driver and race (shared drives). So this file is **not** always “one driver, one race.”
- **Example:** Lewis Hamilton, 2024 Abu Dhabi, started 2nd, classified 4th, status Finished.

### `drivers.csv`

- **One row = one person** (Hamilton, Alonso, Fangio…).
- **Why we need it:** names on hover and in selectors. 861 people.

### `constructors.csv`

- **One row = one team identity** (Ferrari, Mercedes, Red Bull…).
- **Why we need it:** constructor labels and RQ5 constructor mode. 212 teams. Names change over history; the ID is what joins.

### `circuits.csv`

- **One row = one venue**, with a **single** latitude/longitude point.
- **Why we need it:** the RQ4 map. This is **not** a track outline. It is a pin on the planet.
- **Example:** Circuit de Monaco, Monaco, about 43.73°N, 7.42°E.

### `lap_times.csv`

- **One row = one driver, one lap, one race** (position at the end of that lap, plus lap time).
- **Why we need it:** RQ2 trajectories. Coverage starts **1996**, but you only use **2011–2024** so it lines up with pits.
- **Example:** Verstappen, 2024 Abu Dhabi, lap 12, running P1.

### `pit_stops.csv`

- **One row = one pit-stop event.**
- **Why we need it:** RQ3. Coverage starts **2011**. 11,371 stops.
- **Example:** Sainz, 2024 Abu Dhabi, stop on lap 18, about 23 seconds.

**Also in the download, but not core dashboard fuel:** standings, constructor results, sprint results. Sprints are Saturday events; your unit of analysis is the Sunday GP. Standings encode era-specific points systems.

**Supporting files you kept:** `seasons.csv` (75 years), `qualifying.csv` (session times). Starting position is still `results.grid`, not qualifying position, because grid includes penalties and pit-lane starts.

---

## Data cleaning (the decisions you must be able to say out loud)

Cleaning here means **honest labels**, not a tidy-looking spreadsheet that deleted the past.

### Grid = 0

In the raw file, `grid` is the official starting position. `1` means pole. `0` does **not** mean “started from position zero.”

It usually means one of two things:

- the driver started from the **pit lane** (or another zero-coded start) and still ran laps
- the driver **did not start** (DNQ, withdrew, injury, zero laps)

You copied the original number into `original_grid` and added `grid_start_type`:

- `normal_grid` — grid 1 or higher
- `pit_lane_or_zero_start` — grid 0, but they started
- `non_starter_or_unclassified` — grid 0, and they did not start

You did **not** replace 0 with 20, or with “last,” or with missing. That would invent a starting slot. RQ1’s x-axis only uses **grid ≥ 1**. The weird rows still exist in the cleaned results if someone asks.

In 2011–2024 there are 85 grid-zero rows: 72 started (60 classified), 13 did not start.

### Missing values

Ergast writes `\N` instead of an empty cell. You convert that to a real missing value.

You did **not** fill missing classified finish with `0`. Position 0 is not a real finish. Filling it would park retirements on the chart as if they finished P0 — a disaster next to P1. Same idea for race time, fastest lap, and empty Q2/Q3 (those empties often mean “did not reach that session”).

### Shared drives

In early Formula 1 (your data: **1950–1978**), two drivers could share one car, or one driver could appear on more than one result row in the same race. You found **85 driver-race pairs** and **176 result rows**. Those are real history, not a merge bug.

You **kept** them in `results_clean` with a flag `is_shared_drive`.  
You **dropped them from** `grid_finish_analysis`, because RQ1 needs **one row per driver per race**. If you left two rows for the same driver-race, the scatter would double-count them.

### Position, `positionOrder`, `positionText`

Three different ideas in one results file:

| Field | Plain meaning |
| --- | --- |
| `position` | Official **classified** finishing position. Empty if they were not classified. **This is RQ1’s Y.** |
| `positionOrder` | A ranking that **still orders retirements**. Never use this as “where they finished.” |
| `positionText` | Short code: a number if classified; `R` retired; `F` failed to qualify; `W` withdrew; `N` not classified; `D` disqualified; `E` excluded. |

You recover classified finish from `position`, plus two 2005 Australian GP rows where `position` was empty but `positionText` was `11` and `14`.

### Pit-stop count = number of rows, not `max(stop)`

The raw file has a column called `stop` that *looks* like “this was their 2nd stop.” In a few races that number is garbage.

**2024 Monaco** is the story to tell: some rows have `stop` = 15, 42, 48, 51, 52, 57, 70, while the stop itself lasted a normal ~24 seconds. If you took `max(stop)`, you would claim a driver pitted 70 times. They did not. You **count how many pit-stop rows** that driver has in that race. You also build a clean sequence 1, 2, 3… by lap. Ten rows in the whole modern file have a mismatch flag.

---

## Feature engineering (what you added, and why)

Feature engineering here means: **compute a column the raw CSV does not give you**, so a chart can answer a question without the user doing mental arithmetic.

| Feature | What it means | Why you created it | Where it is used |
| --- | --- | --- | --- |
| `position_change` | `grid − classified finish`. Positive = gained places. | So “gained 8 places” is a number, not a guess from two axes. | RQ1 scatter hover, box plots |
| `grid_band` / `grid_group` | Five **disjoint** start groups: front row 1–2, top 5 = 3–5, top 10 = 6–10, midfield 11–15, back 16+. | Nested “top 10 includes pole” would double-count. Disjoint bands compare groups fairly. | RQ1 boxes |
| `finish_band` / `finish_group` | Finish groups `P1`, `P2`, `P3`, `P4–P10`, `P11+`. | Position bands, **not** old points thresholds (points systems changed). | RQ1 companion views |
| `era` | Decade from the year: 1950s … 2020s. | A filter that is easy to say. It is **not** “the ground-effect era.” | RQ1 filter; RQ5 era table |
| `position_change_from_grid` | On **this lap**, `grid − current position`. Positive = running ahead of where they started. | RQ2’s second mode: recovery vs decline, not just “they are P4.” | RQ2 toggle |
| `pit_stop_count` | How many pit-stop **rows** that driver has in that race. | Monaco numbering is unsafe. | RQ3 categories, overlays |
| `pit_lap_fraction` | Pit lap ÷ length of that race (max recorded lap). | Lap 20 means different things in Monaco vs a 50-lap race. | Timing views |
| `first_pit_lap_fraction` | Same idea, first stop only. Bands: early / middle / late / no_stop. | Compare one-stop vs two-stop *when* the first stop happened. Labels are **timing**, not “aggressive strategy.” | RQ3 timing boxes |
| `analysis_pit_duration_seconds` | Duration **only if** the stop was normal service (≤ 60s). Otherwise empty. | A 40-minute red-flag hold must not sit on the same histogram as a 23-second tyre change. | RQ3 duration |
| `dnf_rate` | `dnf_count / result_records` (entries-weighted). | Raw DNF counts punish drivers who raced more. Shared-drive seasons cannot exceed 1. | RQ5 default metric; era table |
| `race_entries` | How many Grands Prix that driver has in that season. Constructors use `race_count`. | Short seasons (~37% have fewer than 3 entries) make averages noisy. Hover needs a denominator. | RQ5 |

You did **not** engineer tyre compound, weather, or “undercut success.” Those are not in the files.

---

## The analytical tables

Think of these as **menus you actually cook from**, after the raw ingredients are washed.

| Table | One row represents | Why you created it |
| --- | --- | --- |
| `grid_finish_analysis` | One **classified** driver-race with a normal grid (15,671 rows, 1950–2024) | RQ1 without DNFs, grid=0, or shared-drive doubles |
| `race_progression` | One driver on one lap of one modern race (320,274 rows, 2011–2024) | RQ2 trajectories |
| `driver_race_summary` | One driver in one modern race (5,980 rows) | Race picker, default highlights, “this race has N laps” |
| `pit_stop_analysis` | One pit stop (11,371 rows) | RQ3 timeline, duration, overlay |
| `pit_strategy_summary` | One driver’s pit **profile** in one race, including zero stops (5,980 rows) | First-pit timing, stop-count vs finish |
| `circuit_strategy_summary` | One circuit in the modern window (35 rows) | RQ4 map and comparison |
| `driver_season_summary` | One driver in one season (3,211 rows, 1950–2024) | RQ5 driver lines |
| `constructor_season_summary` | One constructor in one season (1,111 rows) | RQ5 constructor lines |

**How raw became these.**  
`results` + flags → keep classified + grid ≥ 1 + not shared drive → add `position_change` and bands → `grid_finish_analysis`.  
Modern `lap_times` + grid from results → `race_progression`.  
Modern results + lap summaries + pit profiles → `driver_race_summary` / `pit_strategy_summary`.  
Each pit row + race/driver labels + around-pit positions → `pit_stop_analysis` (join did **not** multiply rows).  
Pit profiles rolled up by circuit, with `race_count` as sample size → `circuit_strategy_summary`.  
Results rolled up by driver-year or constructor-year → season summaries.

---

## RQ1 like a story

> We wanted to know whether starting near the front usually means finishing near the front — **among drivers who were classified**.

You take 15,671 classified starts from 1950–2024.

**X-axis:** starting grid (1 is pole).  
**Y-axis:** classified finishing position.  
**Why Y is inverted:** in F1, P1 is the *best* result. People read a timing screen with P1 at the top. If Y went 1 at the bottom, the professor’s eye would fight the sport. The diagonal is still “started P5, finished P5.”

**Diagonal line:** `grid = finish`. Points above/below that (on the inverted chart) are gains or losses. You also store `position_change = grid − finish` so “+8” means gained eight places.

**Grid bands** split the field into five non-overlapping groups so you can ask: do backmarkers who *finish* tend to climb? Do front-row classified results stay near the front?

**Box plots** show the *distribution* of position change (or of finish) in each band or decade. Averages alone would hide how much overlap there is.

**Era filter** defaults to all decades. The 2010s subset is tighter than the whole history.

**What you observed (classified only):**

- Grid and classified finish move together: correlation about **0.65** overall, about **0.77** in the 2010s.
- About **12%** finish exactly where they started; about **53%** finish within three places.
- Pole converts to a classified win about **56%** of the time; the front row about **44%**.
- Classified back-of-grid starts have a median change of **+8**.
- Only **8** classified wins came from grid 16 or worse.

**What RQ1 cannot tell you.**  
Anyone who retired, was excluded, or never classified is **not on the scatter**. A last-place classified finish is on the chart; a crash on lap 2 is not. So you must say: “among classified results…” not “starting last still wins often.” It also does not prove grid *causes* the result. The rest of the field, reliability, and weather are not in this plot.

---

## RQ2 like a story

> Now instead of asking only where a driver started and finished, we wanted to see what happened **during** the race.

You pick **one** Grand Prix. Default: **2024 Abu Dhabi**. The chart draws a line per driver: lap on X, race position on Y, P1 at the top.

The rest of the field is **grey**. Up to **six** drivers are coloured. Default is four classified finishers of that race (Norris, Sainz, Leclerc, Hamilton). If you change race, highlights reset to *that* race’s top classified finishers — not leftover names from Abu Dhabi.

**Why six?** Twenty colours become spaghetti. 861 lines would be a joke. Six is enough to compare and still see the field.

**Places-from-grid mode** changes Y to “how many places ahead or behind my start am I on this lap?” Same race, different question.

**No interpolation.** If a lap is missing, there is a gap. You do not draw a straight line through missing telemetry and pretend they were P7.

**Why one race only?** Lap 30 in Monaco is not lap 30 in Spa. Mixing races on one lap axis is meaningless.

**Why not plot all 320k modern laps?**  
Even if the computer can draw it, the picture has no question. You would see a cloud of every 2011–2024 lap. Filter first (~1,000 rows per race), then draw. That is faster **and** it answers RQ2.

**Things to mention:** 172 modern driver-races have **no lap rows**. The 2021 Belgian Grand Prix is a real one-lap rain race — almost no trajectory, and no pits. Last recorded lap is not always the official classified finish (someone can retire after the last timing row you have).

**Observation:** among modern driver-races with laps, typical peak gain is about **3** places; the 95th percentile is about **10**. That is a description of this window, not a law of Formula 1.

---

## RQ3 like a story

> After looking at race movement, we wanted to investigate pit stops.

Same selected race as RQ2, first: a **pit timeline**. Each mark is “this driver stopped on this lap.” Colour is duration *category* (normal / unusually long / interruption-like). Marker **size is constant**, so a 40-minute hold does not become a planet.

**Pit overlay** puts those stops on the RQ2 trajectory. The join is `race + driver + lap`. Tests check you did not accidentally duplicate rows.

Then you zoom out to the **whole modern window**:

- **Pit timing:** when did the *first* stop happen, as a fraction of race distance, split by one-stop / two-stop / …?
- **Pit count vs classified finish:** how do classified finishes sit for one-stop vs two-stop vs four-plus? This is a **box of associations**. It is not “two stops make you faster.”
- **Pit duration:** histogram of **normal service only** (median about **23.4 seconds**). The caption tells you 39 unusually long and 478 interruption-like stops were kept as stops but **excluded from this histogram**.

**Normal service vs interruption.**  
Most stops are ~13–46 seconds. Then there is a thin 1–3 minute tail, then a clump of 5–51 minute stops. The files have **no official red-flag column**. You labelled from duration: ≤60s normal, 60–180 unusually long, >180 likely interruption. Those long rows still count as “they pitted” and still have a lap.

**Do not say:** “Two pit stops make drivers finish better.”  
**Do say:** “Among classified modern results, the finish *distributions* differ by stop-count category. Weather, safety cars, and retirements are not controlled. Almost nobody who made zero stops was classified (23 of 405).”

**Other observations:** around a pit, the median recorded position change is **−3** (lost places when both neighbouring laps exist). Classified one-stop first pits sit near **40%** of race distance; two-stop first pits near **25%**. Timing difference, not a proven “strategy win.”

---

## RQ4 like a story

> We then asked whether pit timing and stop frequency look different across circuits.

There are **35** circuits in the 2011–2024 window (not all 77 historical venues).

**Map:** one pin per circuit (lat/lng).  
**Colour** = median first-pit lap (approved encoding).  
**Size** = how many races that circuit has in the window (sample size, not “importance”).  
**Hover** = name, country, race count, driver-race count, average stops, median first-pit lap.

**Comparison chart:** circuits ordered by the metric you pick. You call it **comparison**, not **ranking**, because “best circuit” is not a thing this data defines. A later first pit is not a gold medal.

**Why n = 1 stays visible.**  
Mugello has one modern race. If you hide it by default, you silently delete a real weekend. The honest move: show it, put `n` in the hover, and offer an optional “5 or more races” checkbox (off by default). Algarve has only 2 races — its median first-pit lap is fragile.

**Observation:** in this window, Monaco, Mexico, and Austria show **later** median first-pit laps; Sepang and Mugello show **earlier**. That is a timing pattern with sample size attached. It does not mean the track “causes” a strategy. Tiles need the internet; you may see a Carto “API key” watermark. The points still plot.

---

## RQ5 like a story

> Finally, we wanted to explore drivers and constructors across history — a few at a time.

You pick Driver or Constructor, then up to **six** names. Default demo: Hamilton, Alonso, Verstappen. That is a **demo**, not a claim they are the three most important people in the sport.

**Metrics you allow:**

- average grid
- average classified finish (Y inverted — lower/better is up)
- wins
- podiums
- DNF rate (default)
- race entries (drivers) or race count (constructors)

**Metric you refuse:** raw `total_points`.

**Why points are a trap (easy story).**  
In the 1950s the highest season point total in your table is about **57**. In the 2020s it is **530**. That is not “drivers got ten times better.” The **scoring system changed** (more races, different points for a win, sprint weekends in later years, etc.). Comparing Fangio and Verstappen on raw points would be like comparing currencies without an exchange rate. So the dropdown does not offer it.

**DNF rate** uses entries as the denominator, so a driver who raced 16 times is not compared like someone who entered twice. About **37%** of driver-seasons have fewer than three entries — another reason you cap the chart at six named lines and show denominators.

**Era table:** entries-weighted DNF rate falls from about **0.45** in the 1950s to about **0.12** in the 2020s. Average classified finish can look “worse” later because **fields got bigger**, not because everyone forgot how to drive. The table exists so you can say that out loud.

---

## The dashboard, from the user’s seat

```text
Overview
   ↓
RQ1 — Grid → Finish
   ↓
RQ2 — Race Progression
   ↓
RQ3 — Pit Strategy
   ↓
RQ4 — Circuits
   ↓
RQ5 — Drivers / Constructors
```

You can jump tabs in any order. The story above is the one you should tell.

| Tab | What it does | Main controls | What updates |
| --- | --- | --- | --- |
| **Overview** | Title, coverage, five questions, how to use, limitations. Almost no charts. | None | Nothing to filter |
| **RQ1** | Classified grid vs finish + two box companions | Era; grid-band vs decade; reset era | Those three charts; “Active filters” line |
| **RQ2** | One-race trajectory | Shared Grand Prix; up to 6 drivers; position vs places-from-grid; pit overlay on/off; reset race | Trajectory (and overlay) |
| **RQ3** | Pit story for the **same race**, plus modern-window distributions | Same Grand Prix selector | Timeline follows the race. Timing / count / duration stay modern-window (not one-race) |
| **RQ4** | Map + comparison | Metric; optional 5+ races | Map (min-n) and comparison (metric + min-n) |
| **RQ5** | Few careers + era context | Driver/constructor; names (max 6); metric | Lines and metric list; era table is the historical denominator view |

**Linked on purpose**

- One `race_id` drives RQ2 trajectory, RQ2 pit overlay, and RQ3 timeline.
- Changing race resets the six-or-fewer highlights.
- Highlighted drivers colour the trajectory. They do **not** hide the modern-window “pit count vs finish” boxes.

**Not linked on purpose**  
RQ1 era does not shrink the circuit map. A constructor dropdown does not filter the entire app. You rejected a “one sidebar rules everything” design because it would empty unrelated views.

**If something is empty** (no drivers, no pits, circuit filter too strict, bad metric), the user sees a short warning, not a stack trace.

---

## Technical architecture, simply

```text
src/
├── data/             # wash and chop ingredients
├── analysis/         # small “get me this race” helpers
├── visualizations/   # plate the dish (create_* charts)
└── dashboard/        # restaurant: menus, waiters, tables
```

**A usable analogy: a restaurant.**

- **`data/`** is the kitchen that receives deliveries (`dataset/` / `data/raw/`), checks them (`validation`), washes them (`cleaning`), and preps mise en place (`transformation` → analytical CSVs). The delivery boxes are never thrown back into the truck rewritten.
- **`analysis/`** is a few written recipes: “give me this race’s rows.” Thin on purpose.
- **`visualizations/`** is plating. The chef (`create_grid_finish_plot`, `create_race_trajectory`, …) only accepts a bowl that is already the right grain. They will not walk into the storeroom and open a new crate of CSVs. They will not take drink orders (Panel widgets).
- **`dashboard/`** is the dining room. The waiter (`filters.py` / `ExplorerState`) takes the order. The pass (`components.py`) sends the right bowl to plating. The floor plan (`layout.py` / `app.py`) is the room. `data.py` loads the walk-in fridge **once** per service.

That separation is how you defend the project: “I can test a chart without starting the website. I can test a widget without redrawing 15,000 points in the test itself.”

| Tool | In one sentence |
| --- | --- |
| **Pandas** | Tables: load, join, group, filter. |
| **NumPy** | Numbers underneath (means, sizes, arrays). |
| **Panel** | The actual web app and widgets. |
| **HoloViews** | “This is a scatter / line / box” in a library-neutral way. |
| **hvPlot** | Pandas-friendly way to build those HoloViews plots. |
| **Bokeh** | What the browser actually draws (hover, zoom). |
| **GeoViews** | The circuit **point** map. |
| **PyTest** | 66 automated checks so a cleaning rule cannot silently rot. |

This stack is the course’s **PyViz** requirement. You did not add SciPy; interactive distributions are box plots, not violins.

---

## Why Panel?

You needed **widgets in Python**, next to Pandas, without rewriting the project in JavaScript.

A **widget** is a control: dropdown, radio, checkbox, multi-select. When the user changes it, Panel notices. Your code writes the new value into `ExplorerState` (era, race id, driver ids, …). A small function filters a **copy** of an analytical table. Then a Phase 6 `create_*` function returns a chart. Panel puts that chart in the tab.

```text
Widget
   ↓
Dashboard state (ExplorerState)
   ↓
Filter / prepare a copy of a DataFrame
   ↓
Visualization function (no widgets inside)
   ↓
Interactive HoloViews / Bokeh chart
   ↓
Panel layout
```

**Why keep visualization functions separate?**  
If `create_race_trajectory` imported a Panel dropdown, you could not reuse it in a notebook, and tests would have to boot a whole UI. The professor can be told: “the science of the chart is tested without the website; the website only chooses *which prepared table* to send in.”

---

## What the tests are actually checking

You have **66** tests. They are not “did the screenshot look pretty?” They are “did we break a rule we promised?”

**Cleaning truth.** Row counts stay 1,125 / 26,759 / 589,081 / 11,371. Missing finish is not 0. `positionOrder` is not used as classified finish. Shared drives stay in results and stay out of RQ1. Long pits stay in the pit file. 2021 Belgium has laps and no pits. Monaco 2024 stop numbers are not treated as counts. `\N` becomes missing on load. Raw folders still exist.

**Features.** `position_change` really is grid minus finish. Grid bands are disjoint. Modern tables stay in 2011–2024. Pit count uses rows. Joining pits onto laps does not multiply rows. DNF is not “every non-classified result.”

**Visualization contracts.** Required columns; empty frames fail clearly; trajectory and timeline refuse two races at once; more than six IDs are rejected; overlay length equals pit rows for that race; circuit points have coordinates and n=1 remains; `total_points` is not a legal RQ5 metric.

**Dashboard behaviour.** App starts with 2024 Abu Dhabi and valid highlights. Changing race updates trajectory and pits. Changing the race **widget** keeps the new race’s default highlights (not “whoever was named Hamilton in both races”). Empty selection shows an Alert. Circuit min-n can empty the map on purpose. Components never load CSVs themselves. Filtering does not edit the source DataFrame in memory.

**Why this matters in a defense.**  
A visualization project can look fine and still be wrong (zero-filled finishes, 70-stop Monaco, 861-line chart). Tests are how you show the professor the rules are enforced, not just mentioned in a slide.

---

## Performance (and why “plot everything” is the wrong instinct)

```text
320,274 modern lap rows exist
        ↓
One race is about 1,000 rows
        ↓
The question is about one race
        ↓
Filter by raceId first
        ↓
Then draw
```

Plotting everything is slower **and** analytically empty. Same idea everywhere:

- RQ1 plots 15,671 classified points (fine, with transparency), not 26,759 results including DNFs.
- RQ5 plots ≤6 series, not 861 drivers.
- RQ4 plots 35 circuits, not a fake track outline.
- CSVs load **once** when the dashboard starts (~8 seconds including the big lap table). After that, building a view is milliseconds. Unrelated widgets do not rebuild every tab.

Phase 6 measured Bokeh render times in the 0.02–0.25s range for the core views, after data were already in memory. First time you open RQ1 in the browser, the big scatter can take a couple of seconds. That is expected.

---

## The most important findings (observation vs meaning vs trap)

### RQ1

**Observation.** Classified finish tracks starting grid (r ≈ 0.65; ≈ 0.77 in the 2010s). Huge classified comebacks from the very back are rare as *wins* (only 8 from grid 16+), but the median classified backmarker still gains about 8 places.

**How.** `grid_finish_analysis` scatter and boxes; era filter.

**What it means.** Among people who were classified, start and finish are associated. The 2010s cloud is tighter.

**What it does NOT mean.** Grid “decides” the race. Retirements are included. Starting P20 is a good winning strategy.

### RQ2

**Observation.** Typical peak gain in modern races with laps is about 3 places; big swings (~10) live in the tail. Some races barely have a tape (Belgium 2021; 172 driver-races with zero laps).

**How.** One-race trajectory on `race_progression`.

**What it means.** You can *see* a race develop if you stay on recorded laps.

**What it does NOT mean.** Every F1 race looks like Abu Dhabi 2024. Missing laps were “really” a straight line.

### RQ3

**Observation.** Normal stops cluster around 23.4s. First stops come earlier in two-stop classified races (~25% distance) than in one-stop ones (~40%). Finish distributions differ by stop-count category. Around-pit median change is −3.

**How.** Timeline + overlay + modern boxes + duration histogram.

**What it means.** Pit *patterns* exist and are visible.

**What it does NOT mean.** Two stops cause a better result. A 40-minute stop was “bad pit work.” We have official red flags.

### RQ4

**Observation.** Monaco / Mexico / Austria sit later on median first-pit lap than Sepang / Mugello in 2011–2024. Sample sizes differ a lot (Mugello n = 1).

**How.** GeoViews map (colour = median first-pit lap, size = race count) and ordered dots.

**What it means.** Circuits do not all share the same first-stop timing in this window.

**What it does NOT mean.** Monaco is “better.” Geography causes strategy. A one-race median is a law.

### RQ5

**Observation.** Entries-weighted DNF rate falls from about 0.45 (1950s) to about 0.12 (2020s). Max season points are 57 vs 530. Many seasons are tiny (<3 entries ≈ 37%).

**How.** ≤6 career lines + era table with denominators.

**What it means.** Reliability *rates* and scoring *scales* changed. You can compare a few careers on DNF or wins if you show entries.

**What it does NOT mean.** Later drivers are automatically greater. Fangio “scored worse” than a modern champion.

---

## Limitations (how to defend them, not hide them)

Treat limitations as **design**. You chose honesty over a sexier story.

| Limitation | Why it exists | How you handled it | Future (if asked) |
| --- | --- | --- | --- |
| Missing lap data (172 modern driver-races; last lap ≠ always finish) | Timing files are incomplete / races end oddly | No interpolation; notes on the RQ2 tab | Join a richer timing source if the course allowed extra data |
| No tyre compounds / stints | Not in the Kaggle tables | Out of scope; no inferred “soft/hard” | Only with an official tyre feed, never guessed from pit laps |
| No weather | Not in the files | No weather widgets or claims | Official weather/safety-car flags |
| RQ1 classified-only | Classified `position` is empty for DNFs | Scatter uses classified grain; Overview says so | A separate DNF view — not mixed onto the same Y |
| Scoring systems changed | History is long | `total_points` is not an RQ5 metric | Era-adjusted points would be a new, controversial model |
| Low-n circuits | Calendar changes; Mugello 2020 is one race | Show n; do not silently hide; optional ≥5 filter | Nothing to “fix” — hiding would be worse |
| Interruption-length pits | No red-flag column | Duration categories; analysis duration only for ≤60s | Official interruption flag |
| No causal inference | Confounders everywhere (SC, rain, reliability) | Language: associated, not caused | Still would not claim cause without a designed study |
| Field-size effects | Grids grew; more cars classify | Era table + notes on average finish | Normalize by field size (you already warn) |
| Map tiles need network | GeoViews uses web tiles | Points still draw; watermark possible | Local/OSM tiles |
| Shared drives | Real 1950–1978 practice | Flagged in; excluded from unique RQ1 grain | Keep as-is |
| Sprints excluded | Different session | Sunday GP only | Separate sprint module if wanted |

If the professor says “so you cannot prove strategy,” you say: **“Correct. The contribution is interactive, grain-safe description.”** That is a passable academic sentence.

---

## If the professor asks me…

Memorize the **shape** of these answers. Do not recite them like a script.

**Question:** Why did you choose this dataset?  
**Answer:** Public, documented Ergast-based Kaggle dump with a long results history and modern lap/pit tables. That split matches two visualization grains.

**Question:** Why Formula 1?  
**Answer:** Many entities, two natural time windows, map coordinates, and a high risk of misleading charts — good for a visualization course.

**Question:** Why two time ranges?  
**Answer:** Pits start in 2011. Laps start in 1996. Strategy views stay 2011–2024 so pit and trajectory stay comparable. RQ1 and RQ5 use the full classified history.

**Question:** Why is RQ1 classified-only?  
**Answer:** Classified finish is `position`. `positionOrder` still ranks retirements. Mixing them would put a DNF on the same axis as P1.

**Question:** Why exclude grid = 0?  
**Answer:** Zero is not a starting slot. It mixes pit-lane starts and non-starters. I flag it; I do not plot it as X = 0.

**Question:** Why didn’t you use tyre strategy?  
**Answer:** There is no compound or stint table. Inferring tyres from pit laps would be made up. I refused that.

**Question:** Why is pit count the number of rows?  
**Answer:** 2024 Monaco has stop numbers like 51 and 70 with normal 24-second durations. `max(stop)` would invent 70 stops.

**Question:** Why drop long stops from the duration histogram?  
**Answer:** The distribution is two humps. A 40-minute hold is not a tyre change. The row still counts as a stop; duration stats use the ≤60s field.

**Question:** Why invert the Y-axis?  
**Answer:** P1 is the best result. Inverted Y matches a timing screen. The diagonal is still grid = finish.

**Question:** Why only six drivers?  
**Answer:** More than six coloured series becomes spaghetti. The rest of the field stays grey. Same cap for RQ5.

**Question:** Why not plot all 320k laps?  
**Answer:** Wrong question. A trajectory is one race. I filter first, about a thousand rows.

**Question:** Why not compare total points across eras?  
**Answer:** Max season points go from about 57 to 530 because the scoring system changed, not because I found a superhero.

**Question:** Why avoid causal claims?  
**Answer:** No weather, tyres, or safety-car flag. Stop count vs finish is confounded. I only claim association.

**Question:** Why Panel?  
**Answer:** Course PyViz stack. Widgets in Python next to Pandas. Chart functions stay widget-free so I can test them.

**Question:** Why GeoViews?  
**Answer:** I have a point per circuit, not a track shapefile. Size is sample size. Geography is location, not cause.

**Question:** What is the biggest limitation?  
**Answer:** No tyre or weather data, plus RQ1 ignoring retirements. Together they block “strategy caused the result.”

**Question:** What would you do with more time?  
**Answer:** Better map tiles; official red-flag data *if allowed*; write pipeline tests to a temp folder so pytest does not rewrite processed CSVs. Not a points ranking.

**Question:** How do I know you did not edit the raw files?  
**Answer:** `dataset/` and `data/raw/` are the originals. Loaders refuse to write there. Tests check raw snapshots.

**Question:** What does grain mean here?  
**Answer:** What one row stands for. I never plot mixed grains on one axis — one race of laps, one classified driver-race, one pit event.

**Question:** Are the default drivers a ranking?  
**Answer:** No. 2024 Abu Dhabi highlights are that race’s classified finishers. RQ5’s Hamilton / Alonso / Verstappen is a demo selection.

**Question:** Why keep Mugello if n = 1?  
**Answer:** Hiding it without saying so is more misleading than showing a labelled single race.

**Question:** Did you use qualifying as the start?  
**Answer:** No. `results.grid` is the official start, including penalties and pit-lane.

**Question:** Why Sunday GPs only?  
**Answer:** Sprints are a different session. The analysis unit is the Grand Prix.

**Question:** How many tests, and so what?  
**Answer:** 66. They lock the dangerous rules: no zero-fill, one race, six series, overlay does not duplicate rows, no points metric.

**Question:** Where do the charts actually get drawn?  
**Answer:** hvPlot / HoloViews build them; Bokeh renders in the browser; GeoViews is the map; Panel is only the frame and widgets.

---

## Explain my project in 30 seconds

> I built an interactive Formula 1 dashboard in Python. It uses the public Ergast-based Kaggle data from 1950 to 2024. You can explore how starting grid relates to classified finish, how positions move in one modern race, when people pit, how circuits differ, and how a few drivers or teams look across decades. It is an exploration tool, not a ranking and not a causal strategy model. I was careful about dirty fields — like grid zero, shared drives, and fake pit-stop numbers — and I never plot all 320,000 laps at once.

---

## Explain my project in 2 minutes

> This is a Data Visualization Methods project: a Panel dashboard on the Kaggle Formula 1 World Championship data, which in our copy runs from 1950 to 2024. I kept the raw files frozen. Cleaning turns Ergast’s `\N` into real missing values and flags problems instead of inventing numbers. I do not treat grid zero as a starting slot, I do not fill empty finishes with zero, and I count pit stops as rows because 2024 Monaco’s stop numbers are unusable.
>
> There are two windows. 1950–2024 is historical classified performance. 2011–2024 is modern strategy, because that is when pit-stop files begin.
>
> Five questions. RQ1: among classified results, how does grid relate to finish? That scatter has an inverted Y so P1 is at the top. RQ2: inside one race, how do positions change on recorded laps — max six highlighted drivers, no made-up laps. RQ3: when do pits happen and how do patterns sit next to classified finish, without saying pits *cause* the result. RQ4: do circuits differ in pit timing, with sample size on the map, not a ranking. RQ5: compare at most six careers on things like DNF rate, not raw points, because scoring systems changed — 57 points used to be a huge season, 530 is possible now.
>
> The dashboard loads the analytical tables once. Widgets filter a copy and call the same chart functions I can run in tests. We have 66 tests. The honest limitation is: this is descriptive. No tyres, no weather, no causal claim.

---

## My 5-minute defense story

Say this in order. Glance at the dashboard if it is open; do not hide in slides the whole time.

**1. Motivation (20s).**  
Formula 1 has 75 years of results and a modern pit/lap tape. A static poster cannot keep grain honest. I built an explorer.

**2. Dataset (25s).**  
Kaggle / Ergast / Rohan Rao. Title says 2020; our files go through 2024. 1,125 races, 26,759 results, pits from 2011. Sunday GPs only. Raw folder is untouched.

**3. Cleaning (35s).**  
I flag rather than delete. Grid 0 is pit-lane or DNS. Shared drives stay in results, leave RQ1. Missing finish is not zero. Pit count is row count — Monaco 2024.

**4. Two windows and five RQs (20s).**  
History: RQ1 and RQ5. Modern: RQ2–RQ4. Read the five questions as questions, not as slogans.

**5. RQ1 (40s).**  
Classified-only scatter, inverted Y, diagonal. Era filter. Mention 0.65 / 0.77 and “8 wins from the back.” Then: retirements are missing on purpose.

**6. RQ2 (30s).**  
One race, grey field, four or six colours, no interpolation. Why 320k laps would be the wrong picture.

**7. RQ3 (30s).**  
Same race timeline. Duration split. “Associated, not caused.” 23.4 seconds. 23 classified no-stop races.

**8. RQ4 (25s).**  
Pins, colour = median first pit, size = how many races. Comparison, not ranking. Mugello stays.

**9. RQ5 (25s).**  
Six names. DNF rate. Points dropdown does not exist. 57 vs 530.

**10. Dashboard (20s).**  
Widget → state → filter copy → `create_*`. Shared race links RQ2 and RQ3.

**11. Findings (20s).**  
One sentence each from the observation list. Use the word **observed**.

**12. Limitations (20s).**  
No tyres, no weather, no causality, classified-only RQ1. That is the scientific boundary of the work.

Then stop talking and take questions.

---

## Final mental model

```text
WHAT?
F1 Race Strategy Explorer

WHY?
Understand how grid position, race progression,
pit strategy, circuits, and historical performance
relate to F1 outcomes — descriptively.

DATA?
Kaggle Formula 1 dataset (Ergast), observed 1950–2024

HOW?
Clean → Transform → Analyze → Visualize → Interact

TECH?
Python + Pandas + Panel + HoloViews +
hvPlot + Bokeh + GeoViews

OUTPUT?
Interactive analytical dashboard

LIMITATION?
Descriptive analysis, not causal inference.
```

### If I remember only 10 things

1. **It is an explorer, not a ranking and not a predictor.**
2. **Two windows:** 1950–2024 (RQ1, RQ5) and 2011–2024 (RQ2–RQ4).
3. **Grain is everything:** one race of laps, one classified driver-race, one pit row, one circuit.
4. **Raw files stay frozen.** `\N` becomes missing. Finish is never filled with 0.
5. **Grid 0 is not a starting position.** Shared drives are real and excluded from unique RQ1 rows.
6. **Pit count = number of rows.** Monaco 2024 proves `max(stop)` is unsafe.
7. **P1 is at the top.** Invert position axes. Six coloured series maximum. Never 320k laps on one chart.
8. **RQ3 and RQ4 are associations.** No “two stops cause a better finish.” No “Monaco is best.”
9. **No raw points across eras** (57 vs 530). No tyre or weather story — the files do not have them.
10. **66 tests** lock those rules. Widget → filter a copy → `create_*` → chart.

You have enough to defend this. If you do not know a number, say so and point at the chart or the data dictionary. Guessing is the only way this project actually fails.
