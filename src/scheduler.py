"""
Scheduler - Crypto Market Data Pipeline
Jalankan pipeline berulang tiap interval (dari config).
Resilience: 1 siklus gagal tidak menghentikan scheduler.
Run:  python -m src.scheduler
Stop: Ctrl+C
"""
import time
import sys
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.extract import load_config
from src.pipeline import run_pipeline


def run_scheduler(cfg: dict | None = None):
    cfg = cfg or load_config()
    interval = cfg["pipeline"]["interval_seconds"]
    logger.info(f"SCHEDULER STARTED | interval={interval}s")

    cycle = 0
    try:
        while True:
            cycle += 1
            logger.info(f"--- cycle #{cycle} @ "
                        f"{datetime.now(timezone.utc).isoformat()} ---")
            try:
                run_pipeline(cfg)
            except Exception as e:
                # Resilience: jangan matiin scheduler kalau 1 cycle gagal
                logger.error(f"Cycle #{cycle} failed: {e} | "
                             f"retrying in {interval}s")
            logger.info(f"Sleeping {interval}s until next cycle...")
            time.sleep(interval)
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received -> scheduler shutting down")
        sys.exit(0)


if __name__ == "__main__":
    run_scheduler()
