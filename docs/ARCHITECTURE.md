# Architecture & Design Decisions

## 1. Star Schema (Data Warehouse Modeling)

Kita pakai **Kimball star schema** — standar industri untuk analytical workload.

```
                 dim_coin
                (dimension)
                 coin_id (PK)
                 name, symbol, currency
                      │
        ┌─────────────┼─────────────┐
        │             │             │
  fact_ohlc_daily   fact_snapshot   (fact tables)
  coin_id (FK)      coin_id (FK)
  trade_date        snapshot_ts
  open/high/low/    price
  close/points      volume_24h / change_24h_pct
```

**Kenapa star schema?**
- Query analitik cepat (few JOINs, columnar-friendly)
- Pisah *what happened* (fact) dari *deskripsi* (dimension)
- Mudah di-extend: tambah `dim_date`, `fact_trades`, dll.

## 2. Idempotency (Upsert)

Setiap load pakai `INSERT OR REPLACE` dengan **PRIMARY KEY** yang tepat:
- `fact_ohlc_daily`: `(coin_id, currency, trade_date)`
- `fact_snapshot`: `(coin_id, currency, snapshot_ts, fetched_at)`

Pipeline bisa di-run berkali-kali → **tidak** ada duplikat. Ini sifat
production-grade: pipeline gagal di tengah jalan bisa di-rerun aman.

## 3. API Resilience

CoinGecko free tier rate-limit (HTTP 429). Penanganan:
```python
# exponential backoff: 2, 4, 8, 16, 32 detik
# + delay 15s antar coin
```
Sengaja dibuat eksplisit (bukan library magis) supaya terlihat di portfolio
bahwa kita paham *failure mode* API eksternal.

## 4. Separation of Concerns

| Layer | Tanggung jawab | Bisa di-test independently |
|---|---|---|
| extract | ambil data mentah | mock API response |
| transform | bisnis logic / agregasi | unit test fungsi pandas |
| load | persist ke DB | test schema + upsert |
| pipeline | orkestrasi | integration test end-to-end |

Ganti sumber data (Binance, Yahoo) → cuma `extract.py` yang berubah.

## 5. Mengapa DuckDB?

- **Zero-setup** (embedded file, tidak perlu server)
- **Analytical performance** (columnar, vectorized)
- **Python-native** — `pandas` ↔ DuckDB tanpa friction
- Untuk production: ganti ke Postgres/BigQuery dengan mengubah *hanya*
  connection string di `load.py`.

## 6. Trade-off Scheduler

Loop `time.sleep` dipilih untuk **kesederhanaan & zero-dependency**.
Di produksi, orchestrator seperti Airflow menawarkan:
- DAG dependencies & retries bawaan
- Backfill historis
- UI monitoring & alerting

Konsep yang sama — cuma alatnya berbeda.
