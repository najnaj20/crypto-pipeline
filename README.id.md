# 🪙 Crypto Market Data Pipeline

> 📖 **Language**: [English](README.md) · [Bahasa Indonesia](README.id.md)

Proyek portofolio data engineering end-to-end: mengambil data harga cryptocurrency
dari API publik, mentransformasinya, menyimpannya ke data warehouse (DuckDB star
schema), lalu menampilkannya dalam dashboard interaktif.

> **Status**: ✅ Berjalan end-to-end (terverifikasi: `PIPELINE SUCCESS`, 60 baris OHLC + 2 baris snapshot ter-load)

---

## 🏗️ Arsitektur

```
CoinGecko API
     │  (Extract)
     ▼
pandas transform  ──►  DuckDB (star schema)  ──►  Streamlit Dashboard
     │                    dim_coin                📈 harga
     │                    fact_ohlc_daily         📊 volume
     │                    fact_snapshot           🔎 tabel snapshot
     ▼
Orchestrator (src/pipeline.py)  ──►  Scheduler (src/scheduler.py)
```

Penjelasan detail ada di [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 📦 Tech Stack

| Layer | Tools |
|---|---|
| Extract | Python `requests`, CoinGecko API, retry + exponential backoff |
| Transform | `pandas` (resample → OHLC harian) |
| Load | `duckdb` — star schema, upsert idempoten |
| Orchestrate | Fungsi Python dengan logging + error handling |
| Schedule | Loop interval (resilience: 1 siklus gagal ≠ berhenti) |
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

### 3. Jalankan scheduler (ulang tiap interval)
```bash
python -m src.scheduler      # Ctrl+C untuk berhenti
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
│   ├── extract.py            # Layer 1: ambil API (+ retry/backoff)
│   ├── transform.py          # Layer 2: bersihkan + OHLC harian
│   ├── load.py               # Layer 3: DuckDB star schema (idempoten)
│   ├── pipeline.py           # Orchestrator
│   └── scheduler.py          # Scheduler interval
├── dashboard/
│   ├── app.py                # Streamlit dashboard
│   └── dashboard_preview.png # contoh screenshot
├── data/crypto.duckdb        # database (gitignored)
├── docs/ARCHITECTURE.md      # penjelasan desain
├── tests/                    # suite pytest (10 tests)
└── requirements.txt
```

---

## 🎯 Yang Dipelajari / Ditunjukkan

- **Dimensional modeling** (star schema: fact + dimension)
- **Idempotency** — pipeline bisa di-run ulang tanpa duplikat data
- **API resilience** — retry + exponential backoff untuk rate-limit (429)
- **Separation of concerns** — tiap layer terisolasi & testable
- **Observability** — logging jelas di setiap stage
- **Reproducibility** — venv, requirements.txt, .gitignore
- **CI/CD** — GitHub Actions menjalankan test suite tiap push

---

## ⚠️ Catatan / Limitasi (jujur)

- CoinGecko **free tier** punya rate-limit ketat (~5–10 req/menit). Pipeline
  sudah menanganinya dengan retry + delay, tapi untuk banyak coin disarankan
  pakai **API key** (set di `config/settings.yaml`).
- Scheduler ini pakai loop `time.sleep` — untuk produksi gunakan
  **Airflow / Prefect / Dagster** (konsep orkestrasi sama, tooling lebih baik).
- Database pakai **DuckDB** (embedded, zero-setup) — untuk skala besar, ganti ke
  **PostgreSQL / BigQuery / Snowflake** tanpa ubah logic transform.

---

## 🔜 Pengembangan Selanjutnya

- [ ] Tambah data quality checks (Great Expectations / Soda)
- [ ] Migrasi scheduler ke Prefect/Airflow
- [ ] Tambah alerting (mis. harga turun >X% → notifikasi)
- [ ] Tambah dbt untuk transformasi lebih terstruktur
