"""The Bank of Canada policy rate, from the Valet API.

Docs: https://www.bankofcanada.ca/valet/docs
No API key is needed. Values come back in percent (2.75 means 2.75%).
"""

from __future__ import annotations

import json

import pandas as pd

from insolvency_map import cache

BASE_URL = "https://www.bankofcanada.ca/valet"
POLICY_RATE = "V39079"  # target for the overnight rate, one value per business day


def parse_observations(payload: dict, series_id: str) -> pd.Series:
    """Turn a Valet JSON response into a date-indexed Series of floats."""
    dates, values = [], []
    for obs in payload.get("observations", []):
        point = obs.get(series_id)
        if not point or point.get("v") in (None, ""):
            continue  # some dates have no value for a given series
        dates.append(obs["d"])
        values.append(float(point["v"]))
    return pd.Series(values, index=pd.to_datetime(dates), name=series_id).sort_index()


def month_end_values(daily: pd.Series) -> pd.Series:
    """The last value in each month, labelled with the first day of the month.

    The policy rate only moves on announcement dates and then stays put, so
    the month-end value is the rate households actually faced going forward.
    """
    monthly = daily.groupby(daily.index.to_period("M")).last()
    monthly.index = monthly.index.to_timestamp()  # first day of the month
    return monthly


def fetch_policy_rate(force: bool = False) -> pd.Series:
    """All available history of the policy rate (Valet starts in April 2009)."""
    url = f"{BASE_URL}/observations/{POLICY_RATE}/json"
    path = cache.download(url, f"{POLICY_RATE}.json", force=force)
    payload = json.loads(path.read_text())
    return parse_observations(payload, POLICY_RATE)
