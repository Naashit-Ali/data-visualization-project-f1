"""Light academic theme for the explorer.

Charts stay the main visual. This only fixes contrast, spacing, and type.
"""

from __future__ import annotations

DASHBOARD_CSS = """
:root {
  color-scheme: light;
  --bg: #f3f0ea;
  --paper: #fffcf7;
  --ink: #1c1917;
  --muted: #57534e;
  --line: #e4ddd3;
  --accent: #b42318;
  --accent-soft: #f8e9e6;
  --chip: #ffffff;
}

html, body, .slick-list, .bk-root, .pn-wrapper, .bk-body {
  background: var(--bg) !important;
  color: var(--ink) !important;
  font-family: "Source Sans 3", "IBM Plex Sans", "Segoe UI", Helvetica, Arial, sans-serif !important;
}

.explorer-shell {
  max-width: 1220px;
  margin: 0 auto;
  padding: 8px 18px 36px;
}

.explorer-header h1 {
  margin: 4px 0 2px 0;
  font-size: 1.85rem;
  letter-spacing: 0.01em;
  color: var(--ink) !important;
  border-left: 5px solid var(--accent);
  padding-left: 12px;
}

.explorer-header p, .explorer-header strong {
  color: var(--muted) !important;
  margin: 0 0 4px 18px;
  font-weight: 500;
}

.bk-tabs-header {
  border-bottom: 1px solid var(--line) !important;
  background: transparent !important;
}

.bk-tab {
  background: transparent !important;
  color: var(--muted) !important;
  border: none !important;
  font-weight: 600 !important;
  padding: 8px 14px !important;
}

.bk-tab.bk-active {
  color: var(--ink) !important;
  border-bottom: 3px solid var(--accent) !important;
  background: var(--paper) !important;
}

.markdown, .bk-clearfix, p, li, h1, h2, h3, h4 {
  color: var(--ink) !important;
}

h2 {
  font-size: 1.35rem !important;
  margin-bottom: 4px !important;
}

.question-line p {
  color: var(--muted) !important;
  font-size: 1.02rem;
  margin-top: 0;
}

.filter-banner {
  background: var(--accent-soft);
  border: 1px solid #efd2cc;
  border-radius: 6px;
  padding: 8px 12px;
  color: var(--ink) !important;
  font-size: 0.92rem;
}

.filter-bar {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 10px 12px 4px;
  margin: 8px 0 12px;
}

.notes-block {
  background: var(--paper);
  border-left: 4px solid var(--accent);
  padding: 10px 14px;
  margin-top: 12px;
  color: var(--ink) !important;
}

.stat-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin: 8px 0 16px;
}

.stat-chip {
  background: var(--chip);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 12px 16px;
  min-width: 180px;
  flex: 1;
}

.stat-chip .stat-value {
  font-size: 1.45rem;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.2;
}

.stat-chip .stat-label {
  color: var(--muted);
  font-size: 0.86rem;
  margin-top: 4px;
}

.bk-input, .bk-input-group, select, input {
  background: #ffffff !important;
  color: var(--ink) !important;
}

.overview-copy p, .overview-copy li {
  max-width: 72ch;
  line-height: 1.55;
}
"""


def apply_theme() -> None:
    """Force a light academic theme even if the OS is in dark mode."""
    import panel as pn

    pn.config.theme = "default"
    if DASHBOARD_CSS not in pn.config.raw_css:
        pn.config.raw_css.append(DASHBOARD_CSS)
