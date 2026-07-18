"""
Layer TRANSFORM - Crypto Market Data Pipeline
Bersihkan raw data & hitung agregat (OHLC harian).
Input : dict hasil extract_all()
Output: pandas.DataFrame (fact tables)
"""
import pandas as pd
from datetime import datetime, timezone
from loguru import logger


def _epoch_ms_to_utc(ms) -> pd.Timestamp:
    """Konversi epoch millisecond -> datetime UTC.
    Menerima scalar maupun pandas Series.
    """
    if isinstance(ms, (list, tuple)) or hasattr(ms, "iloc"):
        # pandas Series / array
        return pd.to_datetime(pd.Series(ms), unit="ms", utc=True, errors="coerce")
    if pd.isna(ms):
        return pd.NaT
    return pd.to_datetime(ms, unit="ms", utc=True)


def transform_current(raw: dict) -> pd.DataFrame:
    """
    Transform data harga real-time -> tabel snapshot harian.
    Kolom: coin_id, currency, price, volume_24h, change_24h_pct,
           snapshot_ts (UTC date), fetched_at
    """
    logger.info("Transforming current price data")
    df = pd.DataFrame(raw.get("current", []))

    if df.empty:
        logger.warning("No current price data to transform")
        return df

    # Data quality: drop baris tanpa price
    df = df.dropna(subset=["price"])
    # Normalisasi tipe
    df["price"] = df["price"].astype(float)
    df["volume_24h"] = df["volume_24h"].astype(float)
    df["change_24h_pct"] = df["change_24h_pct"].astype(float)
    # Snapshot date (UTC) sebagai partition key
    df["snapshot_ts"] = _epoch_ms_to_utc(df["last_updated_at"]).dt.date
    df["fetched_at"] = pd.to_datetime(df["fetched_at"], utc=True)

    cols = ["coin_id", "currency", "price", "volume_24h",
            "change_24h_pct", "snapshot_ts", "fetched_at"]
    return df[cols]


def transform_historical(raw: dict) -> pd.DataFrame:
    """
    Transform data historis -> OHLC harian per coin.
    Kolom: coin_id, currency, trade_date (UTC), open, high, low, close, points
    """
    logger.info("Transforming historical data -> OHLC daily")
    df = pd.DataFrame(raw.get("historical", []))

    if df.empty:
        logger.warning("No historical data to transform")
        return df

    df = df.dropna(subset=["price"])
    df["price"] = df["price"].astype(float)
    df["ts"] = _epoch_ms_to_utc(df["timestamp"])
    df["trade_date"] = df["ts"].dt.date

    # OHLC per coin per hari
    ohlc = (
        df.groupby(["coin_id", "currency", "trade_date"])["price"]
          .agg(["first", "max", "min", "last", "count"])
          .reset_index()
    )
    ohlc = ohlc.rename(columns={
        "first": "open", "max": "high",
        "min": "low", "last": "close", "count": "points",
    })
    logger.info(f"Built OHLC for {ohlc['trade_date'].nunique()} days")
    return ohlc


def transform_all(raw: dict) -> dict:
    """Jalankan semua transformer, kembalikan bundle DataFrame."""
    return {
        "snapshot": transform_current(raw),
        "ohlc": transform_historical(raw),
        "transformed_at": datetime.now(timezone.utc).isoformat(),
    }
