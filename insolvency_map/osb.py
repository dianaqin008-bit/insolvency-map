"""Consumer insolvency counts from the Office of the Superintendent of Bankruptcy.

The OSB publishes one Excel workbook, "Historic Insolvency Statistics -
Monthly (from 1987)", on the federal open data portal. It is laid out for
people, not programs:

    row 0      a title, then one column per month
    rows 1-15  Canada: total, consumer and business counts
    rows 16+   the same 15 rows for each province and territory

The region name appears only on the first row of its block, labels are
"English/French", and the month headers are a mix of text ("Jan/janv 1987")
and real Excel dates. `parse_workbook` turns that into a tidy table.

Two words to know. A consumer **bankruptcy** hands over assets to a trustee
and wipes most debts. A consumer **proposal** is a negotiated deal to repay
part of the debt over up to five years and keep the assets. Insolvencies are
the two added together.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pandas as pd

from insolvency_map import cache
from insolvency_map.regions import REGIONS

CKAN_URL = "https://open.canada.ca/data/api/3/action/package_show"
PACKAGE_ID = "746709f1-c729-44a1-ba84-7be5eadd3664"  # the monthly history dataset

# Row label in the workbook (English half) -> column name in our table.
MEASURES = {
    "Consumer Insolvencies": "insolvencies",
    "Consumer Bankruptcies": "bankruptcies",
    "Consumer Proposals": "proposals",
}

MONTH_NUMBERS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}  # fmt: skip


def find_workbook_url() -> str:
    """Ask the open data portal where the workbook is right now.

    The file name changes every month (it ends in "-october-2026.xlsx" and so
    on), so the address cannot be written down once and kept.
    """
    payload = cache.get_json(CKAN_URL, params={"id": PACKAGE_ID})
    resources = payload["result"]["resources"]
    for resource in resources:
        if resource["url"].lower().endswith(".xlsx"):
            return resource["url"]
    raise ValueError("No .xlsx file is listed for the OSB monthly dataset")


def download_workbook(force: bool = False) -> Path:
    """Download the workbook into data/raw/ (or reuse the saved copy)."""
    url = find_workbook_url()
    filename = url.rsplit("/", 1)[-1]
    return cache.download(url, filename, force=force)


def parse_month_label(label) -> pd.Timestamp:
    """Turn one month header into the first day of that month.

    Headers are either text such as "Jan/janv 1987" or " Mar 1988", or an
    Excel date. Some of the dates carry a stray day (2026-10-03), so only the
    year and month are used.
    """
    if isinstance(label, (datetime.datetime, datetime.date)):
        return pd.Timestamp(year=label.year, month=label.month, day=1)

    words = str(label).split()
    if len(words) < 2:
        raise ValueError(f"Cannot read a month from {label!r}")
    english_month = words[0][:3].lower()  # "Jan/janv" -> "jan"
    if english_month not in MONTH_NUMBERS:
        raise ValueError(f"Cannot read a month from {label!r}")
    return pd.Timestamp(year=int(words[-1]), month=MONTH_NUMBERS[english_month], day=1)


def parse_workbook(raw: pd.DataFrame) -> pd.DataFrame:
    """Tidy the workbook: one row per region and month.

    `raw` is the sheet read with no header (`pd.read_excel(path, header=None)`).
    Returns the columns region, month, insolvencies, bankruptcies, proposals,
    for Canada and the ten provinces.
    """
    months = [parse_month_label(label) for label in raw.iloc[0, 2:]]

    # Guard against a misread header: the months must run one after another.
    expected = pd.date_range(months[0], periods=len(months), freq="MS")
    if list(expected) != months:
        raise ValueError("Month headers are not consecutive; the layout may have changed")

    # The region is written once per block, so carry it down the rows below.
    region_names = raw[0].ffill().astype(str).str.split("/").str[0].str.strip()
    labels = raw[1].astype(str).str.split("/").str[0].str.strip()

    columns = {}
    for row in range(1, len(raw)):
        region, label = region_names[row], labels[row]
        if region in REGIONS and label in MEASURES:
            # A few cells hold the text "0" instead of the number 0.
            counts = pd.to_numeric(raw.iloc[row, 2:], errors="coerce")
            columns[(region, MEASURES[label])] = counts.to_numpy()

    found = {region for region, _ in columns}
    missing = [region for region in REGIONS if region not in found]
    if missing:
        raise ValueError(f"Regions missing from the workbook: {missing}")

    frames = []
    for region in REGIONS:
        frame = pd.DataFrame({"region": region, "month": months})
        for measure in MEASURES.values():
            frame[measure] = columns[(region, measure)].astype(int)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def load_consumer_insolvencies(force: bool = False) -> pd.DataFrame:
    """Download (or reuse) the workbook and return the tidy table."""
    path = download_workbook(force=force)
    raw = pd.read_excel(path, header=None)
    return parse_workbook(raw)
