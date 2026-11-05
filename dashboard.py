"""Serve entry for ``panel serve dashboard.py --show``.

Run this from the repository root so the ``src`` package is importable.
"""

from src.dashboard.app import create_app

create_app().servable(title="F1 Race Strategy Explorer")
