"""
Orchestrator - Crypto Market Data Pipeline
Gabungkan Extract -> Transform -> Load jadi satu alur.
Bisa dijalankan sekali (run_once) atau di-loop oleh scheduler.
"""
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

# Pastikan import relatif jalan kalau dijalankan sebagai script
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.extract import extract_all, load_config
from src.transform import transform_all
from src.load import load_all


def run_pipeline(cfg: dict | None = None) -> dict:
    """
    Jalankan full pipeline sekali: extract -> transform -> load.
    Return ringkasan eksekusi.
    """
    start = datetime.now(timezone.utc)
    logger.info("=" * 50)
    logger.info(f"PIPELINE START @ {start.isoformat()}")
    logger.info("=" * 50)

    try:
        # 1. EXTRACT
        logger.info("[1/3] Extracting raw data from CoinGecko API...")
        raw = extract_all(cfg)

        # 2. TRANSFORM
        logger.info("[2/3] Transforming & aggregating...")
        transformed = transform_all(raw)

        # 3. LOAD
        logger.info("[3/3] Loading into DuckDB (star schema)...")
        result = load_all(transformed)

        duration = (datetime.now(timezone.utc) - start).total_seconds()
        summary = {
            "status": "success",
            "ohlc_rows": result.get("ohlc_rows", 0),
            "snapshot_rows": result.get("snapshot_rows", 0),
            "duration_sec": round(duration, 2),
            "finished_at": datetime.now(timezone.utc).isoformat(),
        }
        logger.info(f"PIPELINE SUCCESS in {summary['duration_sec']}s "
                    f"| OHLC={summary['ohlc_rows']} "
                    f"snapshot={summary['snapshot_rows']}")
        return summary

    except Exception as e:
        logger.error(f"PIPELINE FAILED: {e}")
        raise


def run_once():
    """Entry point CLI: jalankan pipeline sekali, exit code 0/1."""
    cfg = load_config()
    try:
        run_pipeline(cfg)
        sys.exit(0)
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    run_once()
