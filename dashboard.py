"""Serve entry for ``panel serve dashboard.py --show``.

Run this from the repository root so the ``src`` package is importable.
"""

import holoviews as hv
import panel as pn

from src.dashboard.styles import apply_theme

hv.extension("bokeh", logo=False)
apply_theme()
pn.extension(sizing_mode="stretch_width")

from src.dashboard.app import create_app

create_app().servable(title="F1 Race Strategy Explorer")
