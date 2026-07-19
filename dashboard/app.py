"""
Dashboard - Crypto Market Data Pipeline (Streamlit)
Baca dari DuckDB, tampilkan visualisasi interaktif.
Run:  streamlit run dashboard/app.py
"""
import sys
from pathlib import Path

import streamlit as st
import pandas as pd
import duckdb

sys.path.insert(0, str(Path(__file__).parent.parent))
DB_PATH = Path(__file__).parent.parent / "data" / "crypto.duckdb"


@st.cache_data(ttl=60)
def load_ohlc() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("""
        SELECT c.name AS coin, f.trade_date, f.open, f.high, f.low, f.close
        FROM fact_ohlc_daily f
        JOIN dim_coin c ON c.coin_id = f.coin_id
        ORDER BY f.trade_date
    """).fetchdf()
    con.close()
    return df


@st.cache_data(ttl=60)
def load_latest_snapshot() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("""
        WITH ranked AS (
            SELECT c.name AS coin, s.price, s.volume_24h, s.change_24h_pct,
                   s.snapshot_ts,
                   ROW_NUMBER() OVER (
                       PARTITION BY s.coin_id
                       ORDER BY s.snapshot_ts DESC, s.fetched_at DESC
                   ) AS rn
            FROM fact_snapshot s
            JOIN dim_coin c ON c.coin_id = s.coin_id
        )
        SELECT coin, price, volume_24h, change_24h_pct, snapshot_ts
        FROM ranked
        WHERE rn = 1
        ORDER BY change_24h_pct DESC
    """).fetchdf()
    con.close()
    return df


st.set_page_config(page_title="Crypto Market Pipeline", layout="wide")
st.title("🪙 Crypto Market Data Pipeline — Dashboard")

try:
    ohlc = load_ohlc()
    snap = load_latest_snapshot()
except Exception as e:
    st.error(f"Gagal baca database: {e}. Jalankan pipeline dulu: "
             "`python -m src.pipeline`")
    st.stop()

if ohlc.empty:
    st.warning("Belum ada data. Jalankan `python -m src.pipeline` untuk "
               "mengisi DuckDB.")
    st.stop()

# Sidebar filter
coins = sorted(ohlc["coin"].unique())
selected = st.sidebar.multiselect("Pilih Coin", coins, default=coins[:3])

# KPI: top gainer / loser
top_gainer = snap.iloc[0]
top_loser = snap.iloc[-1]
c1, c2, c3 = st.columns(3)
c1.metric("Top Gainer", top_gainer["coin"],
          f"{top_gainer['change_24h_pct']:.2f}%")
c2.metric("Top Loser", top_loser["coin"],
          f"{top_loser['change_24h_pct']:.2f}%")
c3.metric("Coins Tracked", len(coins))

# Line chart harga close
st.subheader("📈 Harga Penutupan Harian (USD)")
filtered = ohlc[ohlc["coin"].isin(selected)]
chart = filtered.pivot(index="trade_date",
                       columns="coin", values="close").ffill()
st.line_chart(chart)

# Bar chart volume
st.subheader("📊 Volume 24h Terbaru")
vol = snap[snap["coin"].isin(selected)].set_index("coin")["volume_24h"]
st.bar_chart(vol)

# Tabel snapshot
st.subheader("🔎 Snapshot Terbaru")
st.dataframe(
    snap.style.format({
        "price": "${:,.2f}",
        "volume_24h": "${:,.0f}",
        "change_24h_pct": "{:+.2f}%",
    }),
    use_container_width=True,
)
