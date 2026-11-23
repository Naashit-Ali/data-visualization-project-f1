"""Panel application for the F1 Race Strategy Explorer.

Load processed tables once, hold state in ``ExplorerState``, filter copies,
then call Phase 6 visualization functions. Visualization modules do not import
Panel widgets.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

# ``panel serve src/dashboard/app.py`` executes this file as a script.
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.dashboard.components import (
    build_rq1_grid_band,
    build_rq1_position_change,
    build_rq1_scatter,
    build_rq2_trajectory,
    build_rq3_count_vs_finish,
    build_rq3_duration,
    build_rq3_timeline,
    build_rq3_timing,
    build_rq4_comparison,
    build_rq4_map,
    build_rq5_era,
    build_rq5_explorer,
    build_summary_cards,
    render_view,
    rq1_notes,
    rq2_notes,
    rq3_notes,
    rq4_notes,
    rq5_notes,
)
from src.dashboard.data import load_dashboard_tables
from src.dashboard.filters import ExplorerState, build_filters, init_state
from src.dashboard.layout import (
    active_filters_race,
    active_filters_rq1,
    active_filters_rq4,
    active_filters_rq5,
    build_layout,
    build_overview,
    filter_banner,
    notes_block,
    question_line,
)
from src.dashboard.styles import apply_theme


@dataclass
class ExplorerApp:
    """Test-friendly handle: view + state + the tables used (never mutated)."""

    view: Any
    state: ExplorerState
    tables: dict
    widgets: dict


def _configure_panel() -> None:
    import panel as pn
    import holoviews as hv

    hv.extension("bokeh", logo=False)
    try:
        import geoviews as gv

        gv.extension("bokeh")
    except Exception:  # noqa: BLE001 — map tiles are optional if GeoViews fails
        pass
    apply_theme()
    pn.extension(sizing_mode="stretch_width")


def create_explorer(tables: Optional[dict] = None) -> ExplorerApp:
    """Build dashboard state, widgets, and layout without starting a server."""
    _configure_panel()
    import panel as pn

    data = tables if tables is not None else load_dashboard_tables()
    state = init_state(data)
    widgets = build_filters(data, state)

    def _md(text: str):
        return pn.pane.Markdown(text, sizing_mode="stretch_width")

    @pn.depends(state.param.era)
    def rq1_scatter_pane(era):
        return render_view(lambda: build_rq1_scatter(data["grid_finish_analysis"], era))

    @pn.depends(state.param.era, state.param.group_by)
    def rq1_change_pane(era, group_by):
        return render_view(
            lambda: build_rq1_position_change(
                data["grid_finish_analysis"], era=era, group_by=group_by
            )
        )

    @pn.depends(state.param.era)
    def rq1_band_pane(era):
        return render_view(lambda: build_rq1_grid_band(data["grid_finish_analysis"], era))

    @pn.depends(state.param.era, state.param.group_by)
    def rq1_filter_line(era, group_by):
        return filter_banner(active_filters_rq1(state))

    @pn.depends(
        state.param.race_id,
        state.param.highlight_driver_ids,
        state.param.y_mode,
        state.param.show_pit_overlay,
    )
    def rq2_pane(race_id, highlight_driver_ids, y_mode, show_pit_overlay):
        return render_view(
            lambda: build_rq2_trajectory(
                data["race_progression"],
                data["pit_stop_analysis"],
                race_id=race_id,
                highlight_driver_ids=list(highlight_driver_ids),
                y=y_mode,
                show_overlay=show_pit_overlay,
            )
        )

    @pn.depends(state.param.race_id)
    def rq3_timeline_pane(race_id):
        return render_view(
            lambda: build_rq3_timeline(data["pit_stop_analysis"], race_id=race_id)
        )

    def rq3_timing_pane():
        return render_view(lambda: build_rq3_timing(data["pit_strategy_summary"]))

    def rq3_finish_pane():
        return render_view(
            lambda: build_rq3_count_vs_finish(data["pit_strategy_summary"])
        )

    def rq3_duration_pane():
        return render_view(lambda: build_rq3_duration(data["pit_stop_analysis"]))

    @pn.depends(
        state.param.race_id,
        state.param.highlight_driver_ids,
        state.param.y_mode,
        state.param.selection_message,
    )
    def race_filter_line(race_id, highlight_driver_ids, y_mode, selection_message):
        return filter_banner(active_filters_race(state, data))

    @pn.depends(state.param.min_race_count)
    def rq4_map_pane(min_race_count):
        return render_view(
            lambda: build_rq4_map(
                data["circuit_strategy_summary"], min_race_count=min_race_count
            )
        )

    @pn.depends(state.param.circuit_metric, state.param.min_race_count)
    def rq4_compare_pane(circuit_metric, min_race_count):
        return render_view(
            lambda: build_rq4_comparison(
                data["circuit_strategy_summary"],
                metric=circuit_metric,
                min_race_count=min_race_count,
            )
        )

    @pn.depends(state.param.circuit_metric, state.param.min_race_count)
    def rq4_filter_line(circuit_metric, min_race_count):
        return filter_banner(active_filters_rq4(state))

    @pn.depends(
        state.param.entity_type,
        state.param.entity_ids,
        state.param.historical_metric,
    )
    def rq5_pane(entity_type, entity_ids, historical_metric):
        return render_view(
            lambda: build_rq5_explorer(
                data["driver_season_summary"],
                data["constructor_season_summary"],
                entity_type=entity_type,
                entity_ids=list(entity_ids),
                metric=historical_metric,
            )
        )

    def rq5_era_pane():
        return render_view(lambda: build_rq5_era(data["driver_season_summary"]))

    @pn.depends(
        state.param.entity_type,
        state.param.entity_ids,
        state.param.historical_metric,
        state.param.selection_message,
    )
    def rq5_filter_line(entity_type, entity_ids, historical_metric, selection_message):
        return filter_banner(active_filters_rq5(state))

    rq1_controls = pn.Row(
        widgets["era"],
        widgets["group_by"],
        widgets["reset_rq1"],
        sizing_mode="stretch_width",
        align="end",
        css_classes=["filter-bar"],
    )
    rq2_controls = pn.Column(
        pn.Row(
            widgets["race"],
            widgets["reset_race"],
            sizing_mode="stretch_width",
            align="end",
        ),
        widgets["drivers"],
        pn.Row(widgets["y_mode"], widgets["overlay"], sizing_mode="stretch_width"),
        css_classes=["filter-bar"],
    )
    rq3_controls = pn.Column(
        _md("Pit views use the **same Grand Prix** as RQ2."),
        pn.Row(widgets["race"], sizing_mode="stretch_width"),
        css_classes=["filter-bar"],
    )
    rq4_controls = pn.Row(
        widgets["circuit_metric"],
        widgets["min_race_count"],
        sizing_mode="stretch_width",
        align="end",
        css_classes=["filter-bar"],
    )
    rq5_controls = pn.Column(
        pn.Row(widgets["entity_type"], widgets["historical_metric"], align="end"),
        widgets["entities"],
        css_classes=["filter-bar"],
    )

    overview = build_overview(build_summary_cards(data))
    rq1 = pn.Column(
        _md("## RQ1 — Grid → Finish"),
        question_line(
            "How strongly is starting position associated with classified finishing "
            "position, and where do large position gains occur?"
        ),
        rq1_filter_line,
        rq1_controls,
        _md(
            "Each dot is a **classified** race result. Hover for the driver and "
            "race. Zoom and pan with the toolbar on the right."
        ),
        rq1_scatter_pane,
        rq1_change_pane,
        rq1_band_pane,
        notes_block(rq1_notes()),
        sizing_mode="stretch_width",
        margin=(8, 4),
    )
    rq2 = pn.Column(
        _md("## RQ2 — Race Progression"),
        question_line(
            "Within a selected race, how do drivers’ positions change throughout "
            "the race?"
        ),
        race_filter_line,
        rq2_controls,
        rq2_pane,
        notes_block(rq2_notes()),
        sizing_mode="stretch_width",
        margin=(8, 4),
    )
    rq3 = pn.Column(
        _md("## RQ3 — Pit Strategy"),
        question_line(
            "When do pit stops occur, how frequently are they made, and how are "
            "pit-stop patterns associated with classified finishing position?"
        ),
        race_filter_line,
        rq3_controls,
        rq3_timeline_pane,
        rq3_timing_pane,
        rq3_finish_pane,
        rq3_duration_pane,
        notes_block(rq3_notes()),
        sizing_mode="stretch_width",
        margin=(8, 4),
    )
    rq4 = pn.Column(
        _md("## RQ4 — Circuit Differences"),
        question_line(
            "How do pit timing and stop-frequency patterns differ across circuits?"
        ),
        rq4_filter_line,
        rq4_controls,
        rq4_map_pane,
        rq4_compare_pane,
        notes_block(rq4_notes()),
        sizing_mode="stretch_width",
        margin=(8, 4),
    )
    rq5 = pn.Column(
        _md("## RQ5 — Driver / Constructor Explorer"),
        question_line(
            "How do selected drivers or constructors differ in historical "
            "performance and reliability across eras?"
        ),
        rq5_filter_line,
        rq5_controls,
        rq5_pane,
        rq5_era_pane,
        notes_block(rq5_notes()),
        sizing_mode="stretch_width",
        margin=(8, 4),
    )

    view = build_layout(
        [
            ("Overview", overview),
            ("RQ1 — Grid → Finish", rq1),
            ("RQ2 — Race Progression", rq2),
            ("RQ3 — Pit Strategy", rq3),
            ("RQ4 — Circuits", rq4),
            ("RQ5 — Drivers / Constructors", rq5),
        ]
    )
    return ExplorerApp(view=view, state=state, tables=data, widgets=widgets)


def create_app(tables: Optional[dict] = None):
    """Return the Panel viewable used by ``panel serve`` and tests."""
    return create_explorer(tables).view


def main() -> None:
    """Launch a local server: ``python -m src.dashboard.app``."""
    import panel as pn

    explorer = create_explorer()
    pn.serve(explorer.view, show=True, port=5006, title="F1 Race Strategy Explorer")


if __name__ == "__main__":
    main()
