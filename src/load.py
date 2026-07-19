"""
Layer LOAD - Crypto Market Data Pipeline
Simpan hasil transform ke DuckDB dengan star schema.
Tables:
  dim_coin          (dimension)
  fact_ohlc_daily   (fact - OHLC harian)
  fact_snapshot     (fact - snapshot real-time)
Idempotent: di-run berulang tidak duplikat.
"""
import duckdb
from pathlib import Path
from datetime import datetime, timezone
from loguru import logger

DB_PATH = Path(__file__).parent.parent / "data" / "crypto.duckdb"


def get_connection(db_path: Path = DB_PATH):
    """Buka koneksi DuckDB (bikin file kalau belum ada)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path))


def init_schema(con: duckdb.DuckDBPyConnection):
    """Buat tabel-tabel kalau belum ada (idempotent)."""
    logger.info("Initializing DuckDB schema (star schema)")
    con.execute("""
        CREATE TABLE IF NOT EXISTS dim_coin (
            coin_id    VARCHAR PRIMARY KEY,
            name       VARCHAR,
            symbol     VARCHAR,
            currency   VARCHAR
        );
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_ohlc_daily (
            coin_id    VARCHAR,
            currency   VARCHAR,
            trade_date DATE,
            open       DOUBLE,
            high       DOUBLE,
            low        DOUBLE,
            close      DOUBLE,
            points     BIGINT,
            PRIMARY KEY (coin_id, currency, trade_date)
        );
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_snapshot (
            coin_id       VARCHAR,
            currency      VARCHAR,
            snapshot_ts   DATE,
            price         DOUBLE,
            volume_24h    DOUBLE,
            change_24h_pct DOUBLE,
            fetched_at    TIMESTAMP,
            PRIMARY KEY (coin_id, currency, snapshot_ts)
        );
    """)
    logger.info("Schema ready")


# Mapping coin_id -> (name, symbol) untuk dim_coin
COIN_META = {
    "bitcoin":  ("Bitcoin",  "BTC"),
    "ethereum": ("Ethereum", "ETH"),
    "solana":   ("Solana",   "SOL"),
    "cardano":  ("Cardano",  "ADA"),
    "ripple":   ("XRP",      "XRP"),
}


def load_dim_coin(con, transformed: dict):
    """Upsert dimension table coin."""
    currency = "usd"
    snap = transformed.get("snapshot")
    if snap is not None and not snap.empty:
        currency = snap["currency"].iloc[0]
    rows = [
        (cid, name, sym, currency)
        for cid, (name, sym) in COIN_META.items()
    ]
    con.executemany(
        "INSERT OR REPLACE INTO dim_coin VALUES (?, ?, ?, ?)", rows
    )
    logger.info(f"Loaded {len(rows)} coins into dim_coin")


def load_fact_ohlc(con, transformed: dict):
    """Upsert fact_ohlc_daily (idempotent via PRIMARY KEY)."""
    ohlc = transformed.get("ohlc")
    if ohlc is None or ohlc.empty:
        logger.warning("No OHLC data to load")
        return 0
    cols = ["coin_id", "currency", "trade_date",
            "open", "high", "low", "close", "points"]
    data = [tuple(r) for r in ohlc[cols].itertuples(index=False)]
    con.executemany(
        "INSERT OR REPLACE INTO fact_ohlc_daily VALUES (?,?,?,?,?,?,?,?)", data
    )
    logger.info(f"Loaded {len(data)} OHLC rows")
    return len(data)


def load_fact_snapshot(con, transformed: dict):
    """Upsert fact_snapshot (idempotent via PRIMARY KEY)."""
    snap = transformed.get("snapshot")
    if snap is None or snap.empty:
        logger.warning("No snapshot data to load")
        return 0
    cols = ["coin_id", "currency", "snapshot_ts",
            "price", "volume_24h", "change_24h_pct", "fetched_at"]
    # Upsert per coin per hari (PK = coin_id, currency, snapshot_ts)
    # Pakai temporary insert lalu UPDATE/INSERT manual agar idempoten
    data = [tuple(r) for r in snap[cols].itertuples(index=False)]
    for row in data:
        con.execute(
            "INSERT OR REPLACE INTO fact_snapshot VALUES (?,?,?,?,?,?,?)", row
        )
    logger.info(f"Loaded {len(data)} snapshot rows")
    return len(data)


def load_all(transformed: dict, db_path: Path = DB_PATH) -> dict:
    """Orkestrasi load: init schema + load semua table."""
    con = get_connection(db_path)
    try:
        init_schema(con)
        load_dim_coin(con, transformed)
        n_ohlc = load_fact_ohlc(con, transformed)
        n_snap = load_fact_snapshot(con, transformed)
        con.commit()
        return {
            "ohlc_rows": n_ohlc,
            "snapshot_rows": n_snap,
            "loaded_at": datetime.now(timezone.utc).isoformat(),
        }
    finally:
        con.close()
