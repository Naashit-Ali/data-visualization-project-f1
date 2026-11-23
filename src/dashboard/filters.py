"""Reusable Panel widgets bound to a shared explorer state.

Widgets do not call visualization functions. They only hold parameters.
"""

from __future__ import annotations

from typing import Any, Optional

import param

from src.dashboard.data import (
    ALL_ERAS_LABEL,
    DEFAULT_CIRCUIT_METRIC,
    DEFAULT_ENTITY_TYPE,
    DEFAULT_ERA,
    DEFAULT_GROUP_BY,
    DEFAULT_HISTORICAL_METRIC,
    DEFAULT_MIN_RACE_COUNT,
    DEFAULT_SHOW_PIT_OVERLAY,
    DEFAULT_Y_MODE,
    default_highlight_ids,
    drivers_in_race,
    entity_option_map,
    enforce_selection_cap,
    race_label_for_id,
    race_option_map,
    resolve_default_race_id,
)
from src.visualizations.prep import (
    CIRCUIT_COMPARISON_METRICS,
    ERA_ORDER,
    HISTORICAL_CONSTRUCTOR_METRICS,
    HISTORICAL_DRIVER_METRICS,
    MAX_SELECTED_ENTITIES,
)


class ExplorerState(param.Parameterized):
    """Dashboard state. Visualization functions never read this object."""

    era = param.Selector(default=DEFAULT_ERA, objects=[ALL_ERAS_LABEL, *ERA_ORDER])
    group_by = param.Selector(default=DEFAULT_GROUP_BY, objects=["grid_band", "era"])
    race_id = param.Integer(default=0, bounds=(0, None))
    highlight_driver_ids = param.List(default=[], item_type=int)
    y_mode = param.Selector(
        default=DEFAULT_Y_MODE,
        objects=["position", "position_change_from_grid"],
    )
    show_pit_overlay = param.Boolean(default=DEFAULT_SHOW_PIT_OVERLAY)
    circuit_metric = param.Selector(
        default=DEFAULT_CIRCUIT_METRIC,
        objects=list(CIRCUIT_COMPARISON_METRICS),
    )
    min_race_count = param.Integer(default=DEFAULT_MIN_RACE_COUNT, bounds=(0, 20))
    entity_type = param.Selector(default=DEFAULT_ENTITY_TYPE, objects=["driver", "constructor"])
    entity_ids = param.List(default=[], item_type=int)
    historical_metric = param.Selector(
        default=DEFAULT_HISTORICAL_METRIC,
        objects=list(HISTORICAL_DRIVER_METRICS),
    )
    selection_message = param.String(default="")


def init_state(tables: dict, state: Optional[ExplorerState] = None) -> ExplorerState:
    """Fill defaults from the loaded tables without mutating those tables."""
    explorer = state or ExplorerState()
    race_id = resolve_default_race_id(tables["driver_race_summary"])
    explorer.race_id = race_id
    explorer.highlight_driver_ids = default_highlight_ids(
        tables["driver_race_summary"], race_id
    )
    explorer.entity_type = DEFAULT_ENTITY_TYPE
    explorer.entity_ids = list(
        default_driver_ids_present(tables["driver_season_summary"])
    )
    explorer.historical_metric = DEFAULT_HISTORICAL_METRIC
    explorer.selection_message = ""
    return explorer


def default_driver_ids_present(driver_season) -> list[int]:
    from src.dashboard.data import DEFAULT_DRIVER_IDS

    available = set(driver_season["driverId"].unique())
    return [i for i in DEFAULT_DRIVER_IDS if i in available][:MAX_SELECTED_ENTITIES]


def default_constructor_ids_present(constructor_season) -> list[int]:
    from src.dashboard.data import DEFAULT_CONSTRUCTOR_IDS

    available = set(constructor_season["constructorId"].unique())
    return [i for i in DEFAULT_CONSTRUCTOR_IDS if i in available][:MAX_SELECTED_ENTITIES]


def apply_race_change(state: ExplorerState, tables: dict, race_id: int) -> None:
    """Shared race state: reset highlights to the new race's top classified finishers."""
    state.race_id = int(race_id)
    state.highlight_driver_ids = default_highlight_ids(
        tables["driver_race_summary"], state.race_id
    )
    state.selection_message = ""


def apply_driver_selection(state: ExplorerState, driver_ids: list[int]) -> None:
    kept, message = enforce_selection_cap(driver_ids, label="drivers")
    state.highlight_driver_ids = kept
    state.selection_message = message


def apply_entity_selection(state: ExplorerState, entity_ids: list[int]) -> None:
    label = "drivers" if state.entity_type == "driver" else "constructors"
    kept, message = enforce_selection_cap(entity_ids, label=label)
    state.entity_ids = kept
    state.selection_message = message


def apply_entity_type(state: ExplorerState, tables: dict, entity_type: str) -> None:
    state.entity_type = entity_type
    if entity_type == "constructor":
        state.param.historical_metric.objects = list(HISTORICAL_CONSTRUCTOR_METRICS)
        if state.historical_metric not in HISTORICAL_CONSTRUCTOR_METRICS:
            state.historical_metric = "dnf_rate"
        state.entity_ids = default_constructor_ids_present(
            tables["constructor_season_summary"]
        )
    else:
        state.param.historical_metric.objects = list(HISTORICAL_DRIVER_METRICS)
        if state.historical_metric not in HISTORICAL_DRIVER_METRICS:
            state.historical_metric = "dnf_rate"
        state.entity_ids = default_driver_ids_present(tables["driver_season_summary"])
    state.selection_message = ""


def build_filters(tables: dict, state: ExplorerState) -> dict[str, Any]:
    """Create Panel widgets bound to ``state``. Safe to call from tests."""
    import panel as pn

    races = race_option_map(tables["driver_race_summary"])
    inverse_races = {v: k for k, v in races.items()}
    default_label = inverse_races.get(
        state.race_id, race_label_for_id(tables["driver_race_summary"], state.race_id)
    )

    era = pn.widgets.Select(
        name="Era",
        options=list(state.param.era.objects),
        value=state.era,
        width=220,
    )
    group_by = pn.widgets.RadioBoxGroup(
        name="Position-change grouping",
        options={"Starting grid band": "grid_band", "Decade": "era"},
        value=state.group_by,
        inline=True,
    )
    race = pn.widgets.Select(
        name="Grand Prix",
        options=list(races.keys()),
        value=default_label,
        width=360,
    )
    driver_map = drivers_in_race(tables["driver_race_summary"], state.race_id)
    inverse_drivers = {v: k for k, v in driver_map.items()}
    drivers = pn.widgets.MultiChoice(
        name=f"Highlighted drivers (max {MAX_SELECTED_ENTITIES})",
        options=list(driver_map.keys()),
        value=[inverse_drivers[i] for i in state.highlight_driver_ids if i in inverse_drivers],
        max_items=MAX_SELECTED_ENTITIES,
        solid=False,
    )
    y_mode = pn.widgets.RadioBoxGroup(
        name="Trajectory display",
        options={
            "Race position": "position",
            "Places from grid": "position_change_from_grid",
        },
        value=state.y_mode,
        inline=True,
    )
    overlay = pn.widgets.Checkbox(
        name="Show pit-stop markers on trajectory",
        value=state.show_pit_overlay,
    )
    circuit_metric = pn.widgets.Select(
        name="Circuit comparison metric",
        options=list(CIRCUIT_COMPARISON_METRICS),
        value=state.circuit_metric,
        width=280,
    )
    min_n = pn.widgets.Checkbox(
        name="Only circuits with 5 or more races (off by default)",
        value=state.min_race_count >= 5,
    )
    entity_type = pn.widgets.RadioBoxGroup(
        name="Entity type",
        options={"Driver": "driver", "Constructor": "constructor"},
        value=state.entity_type,
        inline=True,
    )
    hist_metrics = (
        list(HISTORICAL_DRIVER_METRICS)
        if state.entity_type == "driver"
        else list(HISTORICAL_CONSTRUCTOR_METRICS)
    )
    historical_metric = pn.widgets.Select(
        name="Historical metric",
        options=hist_metrics,
        value=state.historical_metric
        if state.historical_metric in hist_metrics
        else hist_metrics[0],
        width=260,
    )
    if state.entity_type == "driver":
        entity_map = entity_option_map(
            tables["driver_season_summary"],
            id_col="driverId",
            name_col="driver_name",
            weight_col="race_entries",
        )
    else:
        entity_map = entity_option_map(
            tables["constructor_season_summary"],
            id_col="constructorId",
            name_col="constructor_name",
            weight_col="race_count",
        )
    inverse_entities = {v: k for k, v in entity_map.items()}
    entities = pn.widgets.MultiChoice(
        name=f"Selected {state.entity_type}s (max {MAX_SELECTED_ENTITIES})",
        options=list(entity_map.keys()),
        value=[inverse_entities[i] for i in state.entity_ids if i in inverse_entities],
        max_items=MAX_SELECTED_ENTITIES,
        solid=False,
    )

    # MultiChoice emits a trimmed-value event when options change. Ignore that
    # so a race change can install the new default highlights instead of the
    # intersection with the previous race's names.
    suppress_driver_watch = {"active": False}

    def _on_era(event):
        state.era = event.new

    def _on_group(event):
        state.group_by = event.new

    def _on_race(event):
        apply_race_change(state, tables, races[event.new])
        intended = list(state.highlight_driver_ids)
        new_map = drivers_in_race(tables["driver_race_summary"], state.race_id)
        inv = {v: k for k, v in new_map.items()}
        suppress_driver_watch["active"] = True
        try:
            drivers.options = list(new_map.keys())
            drivers.value = [inv[i] for i in intended if i in inv]
            state.highlight_driver_ids = intended
            state.selection_message = ""
        finally:
            suppress_driver_watch["active"] = False

    def _on_drivers(event):
        if suppress_driver_watch["active"]:
            return
        current_map = drivers_in_race(tables["driver_race_summary"], state.race_id)
        apply_driver_selection(state, [current_map[n] for n in event.new if n in current_map])
        if state.selection_message:
            inv = {v: k for k, v in current_map.items()}
            drivers.value = [inv[i] for i in state.highlight_driver_ids if i in inv]

    def _on_y(event):
        state.y_mode = event.new

    def _on_overlay(event):
        state.show_pit_overlay = bool(event.new)

    def _on_circuit_metric(event):
        state.circuit_metric = event.new

    def _on_min_n(event):
        state.min_race_count = 5 if event.new else 0

    suppress_entity_watch = {"active": False}

    def _on_entity_type(event):
        apply_entity_type(state, tables, event.new)
        intended = list(state.entity_ids)
        if state.entity_type == "driver":
            new_map = entity_option_map(
                tables["driver_season_summary"],
                id_col="driverId",
                name_col="driver_name",
                weight_col="race_entries",
            )
            historical_metric.options = list(HISTORICAL_DRIVER_METRICS)
        else:
            new_map = entity_option_map(
                tables["constructor_season_summary"],
                id_col="constructorId",
                name_col="constructor_name",
                weight_col="race_count",
            )
            historical_metric.options = list(HISTORICAL_CONSTRUCTOR_METRICS)
        inv = {v: k for k, v in new_map.items()}
        entities.name = f"Selected {state.entity_type}s (max {MAX_SELECTED_ENTITIES})"
        suppress_entity_watch["active"] = True
        try:
            entities.options = list(new_map.keys())
            entities.value = [inv[i] for i in intended if i in inv]
            state.entity_ids = intended
            state.selection_message = ""
        finally:
            suppress_entity_watch["active"] = False
        if state.historical_metric in historical_metric.options:
            historical_metric.value = state.historical_metric

    def _on_entities(event):
        if suppress_entity_watch["active"]:
            return
        if state.entity_type == "driver":
            current = entity_option_map(
                tables["driver_season_summary"],
                id_col="driverId",
                name_col="driver_name",
                weight_col="race_entries",
            )
        else:
            current = entity_option_map(
                tables["constructor_season_summary"],
                id_col="constructorId",
                name_col="constructor_name",
                weight_col="race_count",
            )
        apply_entity_selection(state, [current[n] for n in event.new if n in current])
        if state.selection_message:
            inv = {v: k for k, v in current.items()}
            entities.value = [inv[i] for i in state.entity_ids if i in inv]

    def _on_hist_metric(event):
        state.historical_metric = event.new

    era.param.watch(_on_era, "value")
    group_by.param.watch(_on_group, "value")
    race.param.watch(_on_race, "value")
    drivers.param.watch(_on_drivers, "value")
    y_mode.param.watch(_on_y, "value")
    overlay.param.watch(_on_overlay, "value")
    circuit_metric.param.watch(_on_circuit_metric, "value")
    min_n.param.watch(_on_min_n, "value")
    entity_type.param.watch(_on_entity_type, "value")
    entities.param.watch(_on_entities, "value")
    historical_metric.param.watch(_on_hist_metric, "value")

    def reset_rq1():
        era.value = ALL_ERAS_LABEL
        group_by.value = DEFAULT_GROUP_BY

    def reset_race():
        race.value = default_label

    reset_rq1_btn = pn.widgets.Button(name="Reset era", button_type="light", width=140)
    reset_rq1_btn.on_click(lambda *_: reset_rq1())
    reset_race_btn = pn.widgets.Button(
        name="Reset to default race", button_type="light", width=200
    )
    reset_race_btn.on_click(lambda *_: reset_race())

    return {
        "era": era,
        "group_by": group_by,
        "race": race,
        "drivers": drivers,
        "y_mode": y_mode,
        "overlay": overlay,
        "circuit_metric": circuit_metric,
        "min_race_count": min_n,
        "entity_type": entity_type,
        "entities": entities,
        "historical_metric": historical_metric,
        "reset_rq1": reset_rq1_btn,
        "reset_race": reset_race_btn,
        "race_options": races,
    }
