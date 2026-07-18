"""Pytest configuration & shared fixtures."""
import sys
from pathlib import Path

import pandas as pd
import pytest

# Pastikan src bisa di-import
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.transform import transform_all
from src.load import load_all
from src.extract import extract_all


@pytest.fixture
def sample_raw():
    """Raw data tiruan (tidak perlu API sungguhan)."""
    return {
        "current": [
            {"coin_id": "bitcoin", "currency": "usd", "price": 64000.0,
             "volume_24h": 2.0e10, "change_24h_pct": 2.3,
             "last_updated_at": 1718700000000,
             "fetched_at": "2026-07-18T13:00:00+00:00"},
            {"coin_id": "ethereum", "currency": "usd", "price": 1840.0,
             "volume_24h": 5.5e9, "change_24h_pct": 1.9,
             "last_updated_at": 1718700000000,
             "fetched_at": "2026-07-18T13:00:00+00:00"},
            # baris kotor: price None harus di-drop
            {"coin_id": "solana", "currency": "usd", "price": None,
             "volume_24h": None, "change_24h_pct": None,
             "last_updated_at": None,
             "fetched_at": "2026-07-18T13:00:00+00:00"},
        ],
        "historical": [
            {"coin_id": "bitcoin", "currency": "usd", "price": 63000.0,
             "timestamp": 1718745600000},
            {"coin_id": "bitcoin", "currency": "usd", "price": 63500.0,
             "timestamp": 1718745600000},
            {"coin_id": "ethereum", "currency": "usd", "price": 1800.0,
             "timestamp": 1718745600000},
            {"coin_id": "ethereum", "currency": "usd", "price": 1850.0,
             "timestamp": 1718745600000},
        ],
        "extracted_at": "2026-07-18T13:00:00+00:00",
    }


@pytest.fixture
def transformed(sample_raw):
    """Hasil transform dari sample_raw."""
    return transform_all(sample_raw)


@pytest.fixture
def temp_db(tmp_path):
    """Path DuckDB temp untuk tiap test (isolated)."""
    return tmp_path / "test_crypto.duckdb"
