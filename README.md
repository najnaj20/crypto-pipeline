# 🪙 Crypto Market Data Pipeline

> 📖 **Bahasa**: [English](README.md) · [Bahasa Indonesia](README.id.md)

End-to-end data engineering portfolio project: pulls cryptocurrency price data
from a public API, transforms it, stores it in a data warehouse (DuckDB star
schema), then visualizes it in an interactive dashboard.

> **Status**: ✅ Working end-to-end (verified: `PIPELINE SUCCESS`, 60 OHLC rows + 2 snapshot rows loaded)

---

## 🏗️ Architecture

```
CoinGecko API
     │  (Extract)
     ▼
pandas transform  ──►  DuckDB (star schema)  ──►  Streamlit Dashboard
     │                    dim_coin                📈 prices
     │                    fact_ohlc_daily         📊 volume
     │                    fact_snapshot           🔎 snapshot table
     ▼
Orchestrator (src/pipeline.py)  ──►  Scheduler (src/scheduler.py)
```

See detailed explanation in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 📦 Tech Stack

| Layer | Tools |
|---|---|
| Extract | Python `requests`, CoinGecko API, retry + exponential backoff |
| Transform | `pandas` (resample → daily OHLC) |
| Load | `duckdb` — star schema, idempotent upserts |
| Orchestrate | Python functions with logging + error handling |
| Schedule | Interval loop (resilience: one failed cycle ≠ stop) |
| Visualize | `streamlit` |

---

## 🚀 How to Run

### 1. Setup
```bash
git clone <repo-url> && cd crypto-pipeline
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium   # only for screenshot (optional)
```

### 2. Run the pipeline once (populate the database)
```bash
python -m src.pipeline
```

### 3. Run the scheduler (repeat every interval)
```bash
python -m src.scheduler      # Ctrl+C to stop
```

### 4. Open the dashboard
```bash
streamlit run dashboard/app.py
# open http://localhost:8501
```

---

## 📁 Structure

```
crypto-pipeline/
├── config/settings.yaml      # coins, currency, interval
├── src/
│   ├── extract.py            # Layer 1: API fetch (+ retry/backoff)
│   ├── transform.py          # Layer 2: clean + daily OHLC
│   ├── load.py               # Layer 3: DuckDB star schema (idempotent)
│   ├── pipeline.py           # Orchestrator
│   └── scheduler.py          # Interval scheduler
├── dashboard/
│   ├── app.py                # Streamlit dashboard
│   └── dashboard_preview.png # example screenshot
├── data/crypto.duckdb        # database (gitignored)
├── docs/ARCHITECTURE.md      # design explanation
├── tests/                    # pytest suite (10 tests)
└── requirements.txt
```

---

## 🎯 What This Demonstrates

- **Dimensional modeling** (star schema: fact + dimension)
- **Idempotency** — pipeline can re-run without duplicating data
- **API resilience** — retry + exponential backoff for rate-limits (429)
- **Separation of concerns** — each layer isolated & testable
- **Observability** — clear logging at every stage
- **Reproducibility** — venv, requirements.txt, .gitignore
- **CI/CD** — GitHub Actions runs the test suite on every push

---

## ⚠️ Notes / Limitations (honest)

- CoinGecko **free tier** has a strict rate-limit (~5–10 req/min). The pipeline
  handles this with retry + delay, but for many coins an **API key** is
  recommended (set in `config/settings.yaml`).
- This scheduler uses a `time.sleep` loop — for production use
  **Airflow / Prefect / Dagster** (same orchestration concept, better tooling).
- Database uses **DuckDB** (embedded, zero-setup) — for larger scale, swap to
  **PostgreSQL / BigQuery / Snowflake** without changing transform logic.

---

## 🔜 Future Work

- [ ] Add data quality checks (Great Expectations / Soda)
- [ ] Migrate scheduler to Prefect/Airflow
- [ ] Add alerting (e.g. price drops >X% → notification)
- [ ] Add dbt for more structured transformations
