"""Unit tests untuk layer Load (schema + idempotency)."""
import duckdb

from src.load import load_all, get_connection, init_schema


def test_schema_created(temp_db):
    con = get_connection(temp_db)
    try:
        init_schema(con)
        tables = con.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema='main'"
        ).fetchall()
        names = {t[0] for t in tables}
        assert {"dim_coin", "fact_ohlc_daily", "fact_snapshot"} <= names
    finally:
        con.close()


def test_load_idempotent(transformed, temp_db):
    """Upsert 2x dengan data sama -> row count tetap (tidak duplikat)."""
    r1 = load_all(transformed, temp_db)
    r2 = load_all(transformed, temp_db)

    assert r1["ohlc_rows"] == r2["ohlc_rows"]
    assert r1["snapshot_rows"] == r2["snapshot_rows"]

    con = duckdb.connect(str(temp_db), read_only=True)
    n_ohlc = con.execute("SELECT COUNT(*) FROM fact_ohlc_daily").fetchone()[0]
    n_snap = con.execute("SELECT COUNT(*) FROM fact_snapshot").fetchone()[0]
    con.close()

    # 2 coin x 1 hari = 2 OHLC; 2 coin = 2 snapshot
    assert n_ohlc == 2
    assert n_snap == 2


def test_dim_coin_loaded(transformed, temp_db):
    load_all(transformed, temp_db)
    con = duckdb.connect(str(temp_db), read_only=True)
    n = con.execute("SELECT COUNT(*) FROM dim_coin").fetchone()[0]
    con.close()
    assert n == 5  # COIN_META punya 5 coin
