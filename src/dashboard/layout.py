"""Page structure for the Race Strategy Explorer.

Layout only. Data loading and plot construction live elsewhere.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from src.dashboard.data import race_label_for_id


def _md(text: str, css_classes=None):
    import panel as pn

    return pn.pane.Markdown(
        text,
        sizing_mode="stretch_width",
        css_classes=list(css_classes or []),
    )


def filter_banner(text: str):
    import panel as pn

    return pn.pane.Markdown(
        f"**Active filters.** {text}",
        sizing_mode="stretch_width",
        css_classes=["filter-banner"],
    )


def notes_block(text: str):
    return _md(text, css_classes=["notes-block"])


def question_line(text: str):
    return _md(f"*{text}*", css_classes=["question-line"])


def build_overview(summary_cards) -> Any:
    import panel as pn

    return pn.Column(
        _md(
            """
**Historical performance (1950–2024) and modern race strategy (2011–2024).**

This dashboard is an analytical exploration tool. It is not a ranking of drivers,
constructors, or circuits, and it does not claim that pit strategy or grid
position *causes* race results.

### Data

Source: [Kaggle Formula 1 World Championship dataset](https://www.kaggle.com/datasets/rohanrao/formula-1-world-championship-1950-2020/data)
(Ergast). Sunday Grands Prix only. Starting position is `results.grid`, not
qualifying. There is no tyre or weather table in this project.
""",
            css_classes=["overview-copy"],
        ),
        summary_cards,
        _md(
            """
### Research questions

1. **RQ1 — Grid → finish.** How strongly is starting position associated with
   classified finishing position, and where do large position gains occur?
2. **RQ2 — Race progression.** Within a selected race, how do drivers’ positions
   change on recorded laps?
3. **RQ3 — Pit strategy.** When do stops occur, how many are made, and how are
   those patterns *associated* with classified finish?
4. **RQ4 — Circuits.** How do pit timing and stop frequency differ across
   circuits, given sample size?
5. **RQ5 — Drivers / constructors.** How do a few selected careers differ on
   finish, grid, wins, podiums, and DNF rate across decades?

### How to use this dashboard

Use the tabs above. Filters sit at the top of each section. The **Grand Prix**
and **highlighted drivers** on RQ2 also drive the RQ3 pit timeline (one shared
race). Hover for names, years, and sample sizes. Zoom and reset are on each
chart.

### Limitations to keep in mind

- RQ1 uses **classified finishes only** (retirements are absent).
- Lap and pit views are **2011–2024** and one race at a time.
- Missing laps are **not interpolated**.
- Pit count is the number of pit-stop **rows**.
- Interruption-length stops are excluded from normal-service duration.
- Circuits with one modern race stay visible by default.
- Championship points are **not** compared across scoring eras.
- No tyre-strategy or weather-strategy claims.
""",
            css_classes=["overview-copy"],
        ),
        sizing_mode="stretch_width",
        margin=(8, 0, 16, 0),
    )


def section(
    title: str,
    question: str,
    controls,
    views,
    notes: str,
    active_filter_text: Optional[Callable[[], str]] = None,
):
    import panel as pn

    header = [
        _md(f"## {title}"),
        _md(f"*{question}*"),
    ]
    if active_filter_text is not None:
        header.append(pn.bind(_md, pn.bind(lambda: f"**Active filters.** {active_filter_text()}")))
    return pn.Column(
        *header,
        controls,
        *views,
        _md(notes),
        sizing_mode="stretch_width",
        margin=(10, 10),
    )


def active_filters_rq1(state) -> str:
    grouping = "starting grid band" if state.group_by == "grid_band" else "decade"
    return f"Era = {state.era}. Position-change grouping = {grouping}."


def active_filters_race(state, tables) -> str:
    label = race_label_for_id(tables["driver_race_summary"], state.race_id)
    n = len(state.highlight_driver_ids)
    mode = "race position" if state.y_mode == "position" else "places from grid"
    extra = state.selection_message
    text = f"Race = {label}. Highlighted drivers = {n} (max 6). Display = {mode}."
    if extra:
        text += f" {extra}"
    return text


def active_filters_rq4(state) -> str:
    sample = (
        "all circuits (including n = 1)"
        if state.min_race_count < 5
        else "circuits with 5 or more races"
    )
    return f"Comparison metric = `{state.circuit_metric}`. Sample filter = {sample}."


def active_filters_rq5(state) -> str:
    n = len(state.entity_ids)
    extra = state.selection_message
    text = (
        f"Entity = {state.entity_type}. Selected = {n} (max 6). "
        f"Metric = `{state.historical_metric}`."
    )
    if extra:
        text += f" {extra}"
    return text


def build_layout(tabs_items, header_subtitle: str = "") -> Any:
    """Tabs inside a compact academic header. Charts keep most of the space."""
    import panel as pn

    subtitle = header_subtitle or "Historical Performance & Modern Race Strategy"
    header = pn.pane.Markdown(
        f"""
# F1 Race Strategy Explorer
**{subtitle}**
""",
        sizing_mode="stretch_width",
        css_classes=["explorer-header"],
    )
    tabs = pn.Tabs(*tabs_items, dynamic=True, sizing_mode="stretch_width")
    return pn.Column(
        header,
        tabs,
        sizing_mode="stretch_width",
        css_classes=["explorer-shell"],
        max_width=1260,
        styles={"margin": "0 auto"},
    )


def build_layout_from_parts(*args, **kwargs):
    """Alias kept for the Phase 2 stub name."""
    return build_layout(*args, **kwargs)
