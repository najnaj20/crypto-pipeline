"""Unit tests untuk layer Transform."""
import pandas as pd

from src.transform import transform_current, transform_historical


def test_transform_current_drops_null_price(sample_raw):
    df = transform_current(sample_raw)
    # 3 input, 1 null price -> harus 2 baris
    assert len(df) == 2
    assert "solana" not in df["coin_id"].values
    assert set(df.columns) >= {
        "coin_id", "currency", "price", "volume_24h",
        "change_24h_pct", "snapshot_ts", "fetched_at",
    }


def test_transform_current_types(sample_raw):
    df = transform_current(sample_raw)
    assert df["price"].dtype == float
    assert df["volume_24h"].dtype == float
    assert df["change_24h_pct"].dtype == float


def test_transform_historical_ohlc_correct(sample_raw):
    df = transform_historical(sample_raw)
    # 2 coin, masing-masing 1 hari -> 2 baris
    assert len(df) == 2
    btc = df[df["coin_id"] == "bitcoin"].iloc[0]
    # bitcoin: 63000, 63500 -> open=63000, high=63500, low=63000, close=63500
    assert btc["open"] == 63000.0
    assert btc["high"] == 63500.0
    assert btc["low"] == 63000.0
    assert btc["close"] == 63500.0
    assert btc["points"] == 2


def test_transform_historical_empty():
    df = transform_historical({"historical": []})
    assert df.empty
