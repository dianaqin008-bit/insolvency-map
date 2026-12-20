"""Population and unemployment from Statistics Canada.

Both come as a "full table download": a zip holding one CSV with a row for
every combination of date, place and category. The population table is tiny.
The Labour Force Survey table is about 60 MB zipped and over 1 GB unzipped,
so it is read in pieces and only the rows we need are kept.

    17-10-0009  Population estimates, quarterly
    14-10-0287  Labour force characteristics, monthly, seasonally adjusted
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd

from insolvency_map import cache
from insolvency_map.regions import REGIONS

DOWNLOAD_URL = "https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{table_id}/en"
POPULATION_TABLE = "17100009"
LABOUR_TABLE = "14100287"

# The one series we want out of the Labour Force Survey table: the headline
# unemployment rate, the same one quoted in the news each month.
UNEMPLOYMENT_FILTER = {
    "Labour force characteristics": "Unemployment rate",
    "Gender": "Total - Gender",
    "Age group": "15 years and over",
    "Statistics": "Estimate",
    "Data type": "Seasonally adjusted",
}


def download_table(table_id: str, force: bool = False) -> Path:
    """Download a table's zip into data/raw/ (or reuse the saved copy)."""
    filename = f"{table_id}-eng.zip"
    if (cache.RAW_DIR / filename).exists() and not force:
        return cache.RAW_DIR / filename
    # Statistics Canada answers with the address of the zip, not the zip itself.
    payload = cache.get_json(DOWNLOAD_URL.format(table_id=table_id))
    if payload.get("status") != "SUCCESS":
        raise ValueError(f"Statistics Canada did not return table {table_id}: {payload}")
    return cache.download(payload["object"], filename, force=force, timeout=600)


def tidy_population(table: pd.DataFrame) -> pd.DataFrame:
    """Keep region, month and population from the raw population table.

    Estimates are dated the first day of each quarter (January, April, July,
    October) and count every resident, children included.
    """
    table = table[table["GEO"].isin(REGIONS)]
    tidy = pd.DataFrame(
        {
            "region": table["GEO"].to_numpy(),
            "month": pd.to_datetime(table["REF_DATE"]).to_numpy(),
            "population": table["VALUE"].to_numpy(),
        }
    )
    return tidy.dropna().sort_values(["region", "month"]).reset_index(drop=True)


def read_population(zip_path: Path) -> pd.DataFrame:
    """Quarterly population by region from the downloaded zip."""
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(f"{POPULATION_TABLE}.csv") as file:
            table = pd.read_csv(file, usecols=["REF_DATE", "GEO", "VALUE"])
    return tidy_population(table)


def filter_unemployment(table: pd.DataFrame) -> pd.DataFrame:
    """Keep only the headline unemployment rate rows for our regions.

    Returns region, month, unemployment_rate (in percent: 6.5 means 6.5%).
    """
    keep = table["GEO"].isin(REGIONS)
    for column, wanted in UNEMPLOYMENT_FILTER.items():
        keep &= table[column] == wanted
    rows = table[keep]
    return pd.DataFrame(
        {
            "region": rows["GEO"].to_numpy(),
            "month": pd.to_datetime(rows["REF_DATE"]).to_numpy(),
            "unemployment_rate": rows["VALUE"].to_numpy(),
        }
    )


def read_unemployment(zip_path: Path) -> pd.DataFrame:
    """Monthly unemployment rate by region from the downloaded zip.

    The CSV is too big to load whole, so it is read half a million rows at a
    time and filtered as it goes.
    """
    columns = ["REF_DATE", "GEO", "VALUE"] + list(UNEMPLOYMENT_FILTER)
    pieces = []
    with zipfile.ZipFile(zip_path) as archive:
        with archive.open(f"{LABOUR_TABLE}.csv") as file:
            for chunk in pd.read_csv(file, usecols=columns, chunksize=500_000):
                pieces.append(filter_unemployment(chunk))
    result = pd.concat(pieces, ignore_index=True)
    return result.sort_values(["region", "month"]).reset_index(drop=True)
