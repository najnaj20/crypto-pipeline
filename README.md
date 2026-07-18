# 🪙 Crypto Market Data Pipeline

End-to-end data engineering portfolio project: mengambil data harga cryptocurrency
dari API publik, mentransformasinya, menyimpannya ke data warehouse (DuckDB star
schema), lalu menampilkannya dalam dashboard interaktif.

> **Status**: ✅ Working end-to-end (verified: `PIPELINE SUCCESS`, 60 OHLC rows + 2 snapshot rows loaded)

---

## 🏗️ Arsitektur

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

Lihat penjelasan detail di [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 📦 Tech Stack

| Layer | Tools |
|---|---|
| Extract | Python `requests`, CoinGecko API, retry + exponential backoff |
| Transform | `pandas` (resample → OHLC harian) |
| Load | `duckdb` — star schema, idempotent upserts |
| Orchestrate | Python functions dengan logging + error handling |
| Schedule | Loop interval (resilience: 1 cycle gagal ≠ stop) |
| Visualize | `streamlit` |

---

## 🚀 Cara Menjalankan

### 1. Setup
```bash
git clone <repo-url> && cd crypto-pipeline
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium   # hanya untuk screenshot (opsional)
```

### 2. Jalankan pipeline sekali (isi database)
```bash
python -m src.pipeline
```

### 3. Jalankan scheduler (berulang tiap interval)
```bash
python -m src.scheduler      # Ctrl+C untuk stop
```

### 4. Buka dashboard
```bash
streamlit run dashboard/app.py
# buka http://localhost:8501
```

---

## 📁 Struktur

```
crypto-pipeline/
├── config/settings.yaml      # coins, currency, interval
├── src/
│   ├── extract.py            # Layer 1: ambil data API (+ retry/backoff)
│   ├── transform.py          # Layer 2: bersihkan + OHLC harian
│   ├── load.py               # Layer 3: DuckDB star schema (idempotent)
│   ├── pipeline.py           # Orchestrator
│   └── scheduler.py          # Scheduler interval
├── dashboard/
│   ├── app.py                # Streamlit dashboard
│   └── dashboard_preview.png # screenshot contoh
├── data/crypto.duckdb        # database (gitignored)
├── docs/ARCHITECTURE.md      # penjelasan desain
└── requirements.txt
```

---

## 🎯 Yang Dipelajari / Ditunjukkan

- **Dimensional modeling** (star schema: fact + dimension)
- **Idempotency** — pipeline bisa di-run berulang tanpa duplikat data
- **API resilience** — retry + exponential backoff untuk rate-limit (429)
- **Separation of concerns** — tiap layer terisolasi & testable
- **Observability** — logging jelas di setiap stage
- **Reproducibility** — venv, requirements.txt, .gitignore

---

## ⚠️ Catatan / Limitasi (jujur)

- CoinGecko **free tier** punya rate-limit ketat (~5–10 req/menit). Pipeline
  sudah handle dengan retry + delay, tapi untuk banyak coin disarankan pakai
  **API key** (set di `config/settings.yaml`).
- Scheduler ini pakai `time.sleep` loop — untuk produksi nyata gunakan
  **Airflow / Prefect / Dagster** (konsep orchestration sama, cuma toolnya).
- Database pakai **DuckDB** (embedded, zero-setup) — untuk scale besar bisa
  ganti ke **PostgreSQL / BigQuery / Snowflake** tanpa ubah logic transform.

---

## 🔜 Pengembangan Selanjutnya

- [ ] Tambah data quality checks (Great Expectations / Soda)
- [ ] Ganti scheduler ke Prefect/Airflow
- [ ] Tambah alerting (mis. harga turun >X% → notif)
- [ ] CI/CD + tests (pytest)
- [ ] dbt untuk transformation yang lebih terstruktur
