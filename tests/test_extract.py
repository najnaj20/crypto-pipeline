"""Unit tests untuk layer Extract (retry/backoff rate-limit)."""
from unittest.mock import patch, MagicMock

from src.extract import _get_with_retry


def test_retry_then_success():
    """429 lalu 200 -> harus return response sukses (retry jalan)."""
    bad = MagicMock()
    bad.status_code = 429
    good = MagicMock()
    good.status_code = 200
    good.raise_for_status.return_value = None

    with patch("src.extract.requests.get", side_effect=[bad, good]):
        resp = _get_with_retry("http://x", {}, max_retries=3)
    assert resp.status_code == 200


def test_retry_exhausted_raises():
    """Selalu 429 sampai habis -> raise_for_status dipanggil -> exception."""
    bad = MagicMock()
    bad.status_code = 429
    bad.raise_for_status.side_effect = Exception("429 still")

    with patch("src.extract.requests.get", return_value=bad):
        try:
            _get_with_retry("http://x", {}, max_retries=2)
        except Exception as e:
            assert "429" in str(e)
        else:
            raise AssertionError("Expected exception after retries exhausted")
