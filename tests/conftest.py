"""Pytest path setup and shared fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session")
def raw_tables():
    from src.data.loader import load_raw_tables

    return load_raw_tables()


@pytest.fixture(scope="session")
def cleaned_tables(raw_tables):
    from src.data.cleaning import clean_raw_tables

    return clean_raw_tables(raw_tables)


@pytest.fixture(scope="session")
def analytical_tables(cleaned_tables):
    from src.data.transformation import build_processed_datasets

    return build_processed_datasets(cleaned_tables)
