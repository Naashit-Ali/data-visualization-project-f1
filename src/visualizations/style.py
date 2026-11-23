"""Lightweight shared visual conventions for Phase 6 prototypes.

This is not the final dashboard theme. Colour is used only when it encodes
meaning. Functions here do not create Panel widgets or global filter state.
"""

from __future__ import annotations

from typing import Any, Optional

# Layout
PLOT_WIDTH = 720
PLOT_HEIGHT = 440
PLOT_WIDTH_WIDE = 780
PLOT_HEIGHT_TALL = 520
MAP_WIDTH = 760
MAP_HEIGHT = 440

# Bokeh tools — analytical, not decorative. Must be a list; a comma-string is
# iterated character-by-character by some hvPlot constructors.
DEFAULT_TOOLS = ["hover", "pan", "wheel_zoom", "box_zoom", "reset", "save"]

# Typography
FONT = "helvetica"
TITLE_SIZE = "13pt"
LABEL_SIZE = "11pt"
TICK_SIZE = "10pt"

# Position / field encoding
MUTED_LINE = "#b8b8b8"
MUTED_LINE_WIDTH = 1.2
HIGHLIGHT_LINE_WIDTH = 3.0
# Six categorical colours for highlighted drivers/constructors. Not a rainbow
# applied to an entire grid.
HIGHLIGHT_PALETTE = (
    "#1f77b4",
    "#d62728",
    "#2ca02c",
    "#9467bd",
    "#ff7f0e",
    "#17becf",
)
# Diverging: red = places lost, green = places gained.
CHANGE_CMAP = "RdYlGn"
CHANGE_CLIM = (-12, 12)

SCATTER_ALPHA = 0.45
SCATTER_SIZE = 7
# Display-only jitter so integer grid/finish pairs do not stack on one pixel.
SCATTER_JITTER = 0.22
PIT_MARKER_SIZE = 10
PIT_OVERLAY_SIZE = 80
CIRCUIT_SIZE_MIN = 10

# Duration categories (not a continuous interruption scale).
DURATION_COLORS = {
    "normal_service": "#1f77b4",
    "unusually_long": "#ff7f0e",
    "likely_race_interruption": "#d62728",
}


def font_opts() -> dict[str, Any]:
    return {
        "fontsize": {
            "title": TITLE_SIZE,
            "labels": LABEL_SIZE,
            "xticks": TICK_SIZE,
            "yticks": TICK_SIZE,
        },
        "fontscale": 1.0,
    }


def base_opts(
    *,
    title: str,
    xlabel: str,
    ylabel: str,
    width: int = PLOT_WIDTH,
    height: int = PLOT_HEIGHT,
    invert_yaxis: bool = False,
    ylim: Optional[tuple[float, float]] = None,
    legend: Any = False,
    colorbar: bool = False,
) -> dict[str, Any]:
    """Keyword arguments shared by hvPlot constructors."""
    opts: dict[str, Any] = {
        "title": title,
        "xlabel": xlabel,
        "ylabel": ylabel,
        "width": width,
        "height": height,
        "tools": list(DEFAULT_TOOLS),
        "legend": legend,
        **font_opts(),
    }
    if colorbar:
        opts["colorbar"] = True
    if ylim is not None:
        opts["ylim"] = ylim
    # invert_yaxis is applied after construction via ``apply_invert_yaxis``.
    # hvPlot line plots do not accept it as a constructor keyword.
    opts["_invert_yaxis"] = invert_yaxis
    return opts


def pop_invert_flag(opts: dict[str, Any]) -> bool:
    return bool(opts.pop("_invert_yaxis", False))


def apply_invert_yaxis(plot, invert: bool):
    """Invert the Y-axis on a HoloViews object so P1 sits above P20."""
    if invert:
        return plot.opts(invert_yaxis=True)
    return plot


def apply_interactive(plot):
    """Keep hover/zoom attached after hvPlot construction and overlays."""
    return plot.opts(
        tools=list(DEFAULT_TOOLS),
        toolbar="right",
    )


def count_note(n: int, noun: str = "observations") -> str:
    return f"n = {n:,} {noun}"
