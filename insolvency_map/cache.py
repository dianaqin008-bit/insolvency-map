"""Download a file once and reuse the saved copy.

Every download lands in data/raw/, which is not committed. Being polite to a
free public data source means never asking for the same file twice.
"""

from __future__ import annotations

from pathlib import Path

import requests

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# A generic name. No personal details go to the data sources.
HEADERS = {"User-Agent": "portfolio-research-client"}


def download(url: str, filename: str, force: bool = False, timeout: float = 120) -> Path:
    """Save `url` as data/raw/<filename> and return the path.

    If the file is already there it is reused, unless `force` is True.
    """
    path = RAW_DIR / filename
    if path.exists() and not force:
        return path
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    path.write_bytes(response.content)
    return path


def get_json(url: str, params: dict | None = None, timeout: float = 30) -> dict:
    """Small JSON request, used to look up where a file currently lives."""
    response = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    return response.json()
