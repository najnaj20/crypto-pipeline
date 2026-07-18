"""Integration test: pipeline utuh tanpa API sungguhan (mock extract)."""
from unittest.mock import patch

from src.pipeline import run_pipeline


def test_pipeline_end_to_end(sample_raw, temp_db):
    """Mock extract_all -> jalankan pipeline -> assert sukses & data ke-load."""
    with patch("src.pipeline.extract_all", return_value=sample_raw), \
         patch("src.pipeline.load_all") as mock_load:
        mock_load.return_value = {
            "ohlc_rows": 2, "snapshot_rows": 2,
            "loaded_at": "2026-07-18T13:00:00+00:00",
        }
        summary = run_pipeline()

    assert summary["status"] == "success"
    assert summary["ohlc_rows"] == 2
    assert summary["snapshot_rows"] == 2
    mock_load.assert_called_once()
