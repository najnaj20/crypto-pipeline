"""
Layer EXTRACT - Crypto Market Data Pipeline
Mengambil data mentah dari CoinGecko API.
Return: raw Python dict/list (belum di-transform).
"""
import requests
import yaml
import time
from pathlib import Path
from datetime import datetime, timezone
from loguru import logger


CONFIG_PATH = Path(__file__).parent.parent / "config" / "settings.yaml"


def _get_with_retry(url: str, params: dict, max_retries: int = 8) -> requests.Response:
    """
    GET dengan exponential backoff untuk handle rate-limit (HTTP 429).
    Best practice API calls di pipeline produksi.
    """
    delay = 3
    for attempt in range(1, max_retries + 1):
        resp = requests.get(url, params=params, timeout=30)
        if resp.status_code == 429:
            wait = delay * (2 ** (attempt - 1))  # 3,6,12,24,48,96...
            logger.warning(f"Rate limited (429). Retry {attempt}/{max_retries} "
                           f"in {wait}s")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp
    resp.raise_for_status()
    return resp  # unreachable, tapi untuk type-safety


def load_config(path: Path = CONFIG_PATH) -> dict:
    """Baca file konfigurasi YAML."""
    with open(path, "r") as f:
        return yaml.safe_load(f)


def fetch_current_prices(cfg: dict) -> list[dict]:
    """
    Ambil harga real-time untuk semua coin di config.
    Return: list of dict, satu per coin.
    """
    coins = ",".join(cfg["api"]["coins"])
    vs = cfg["api"]["vs_currency"]
    url = f"{cfg['api']['base_url']}/simple/price"
    params = {
        "ids": coins,
        "vs_currencies": vs,
        "include_24hr_vol": "true",
        "include_24hr_change": "true",
        "include_last_updated_at": "true",
    }

    logger.info(f"Fetching current prices for: {coins}")
    resp = _get_with_retry(url, params)
    raw = resp.json()

    records = []
    for coin_id, data in raw.items():
        records.append({
            "coin_id": coin_id,
            "currency": vs,
            "price": data.get(f"{vs}"),
            "volume_24h": data.get(f"{vs}_24h_vol"),
            "change_24h_pct": data.get(f"{vs}_24h_change"),
            "last_updated_at": data.get("last_updated_at"),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        })
    logger.info(f"Fetched {len(records)} price records")
    return records


def fetch_historical(cfg: dict, days: int | None = None) -> list[dict]:
    """
    Ambil data historis (harga harian) untuk seeding awal.
    Return: list of dict dengan timestamp + price per coin.
    """
    days = days or cfg["api"]["historical_days"]
    vs = cfg["api"]["vs_currency"]
    records = []

    for coin_id in cfg["api"]["coins"]:
        url = f"{cfg['api']['base_url']}/coins/{coin_id}/market_chart"
        params = {"vs_currency": vs, "days": days, "interval": "daily"}
        logger.info(f"Fetching {days}d history for {coin_id}")
        resp = _get_with_retry(url, params)
        # Delay antar coin untuk hormati rate limit API publik (free tier ~5-10 req/menit)
        # 5 coin -> butuh delay panjang antar request agar tidak kena 429
        time.sleep(30)
        prices = resp.json().get("prices", [])
        for ts, price in prices:
            records.append({
                "coin_id": coin_id,
                "currency": vs,
                "price": price,
                "timestamp": ts,  # epoch ms
            })
    logger.info(f"Fetched {len(records)} historical price points")
    return records


def extract_all(cfg: dict | None = None) -> dict:
    """
    Orchestration mini di level extract:
    jalankan semua extractor, kembalikan bundle raw data.
    """
    cfg = cfg or load_config()
    return {
        "current": fetch_current_prices(cfg),
        "historical": fetch_historical(cfg),
        "extracted_at": datetime.now(timezone.utc).isoformat(),
    }
