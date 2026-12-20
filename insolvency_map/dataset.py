"""Build, save and load the small tables the app runs on.

`refresh_data.py` downloads the sources and calls `build_table`. The results
are saved in data/processed/ and committed, so the app works with no internet.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from insolvency_map import metrics
from insolvency_map.regions import REGIONS

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
TABLE_PATH = PROCESSED_DIR / "insolvencies_by_province.csv"
POLICY_RATE_PATH = PROCESSED_DIR / "policy_rate.csv"


def build_table(
    insolvencies: pd.DataFrame,
    quarterly_population: pd.DataFrame,
    unemployment: pd.DataFrame,
) -> pd.DataFrame:
    """One row per region and month, with counts, population and rates.

    Columns: region, month, insolvencies, bankruptcies, proposals,
    population, unemployment_rate, per_100k, t12m_per_100k.
    """
    pieces = []
    for region in REGIONS:
        rows = insolvencies[insolvencies["region"] == region].sort_values("month").copy()
        quarterly = quarterly_population[quarterly_population["region"] == region]
        quarterly = quarterly.set_index("month")["population"]
        months = pd.DatetimeIndex(rows["month"])
        population = metrics.spread_to_months(quarterly, months)
        rows["population"] = population.to_numpy().astype(int)
        pieces.append(rows)
    table = pd.concat(pieces, ignore_index=True)

    # Left join: keep every insolvency month even if unemployment is missing.
    table = table.merge(unemployment, on=["region", "month"], how="left")
    return metrics.add_rates(table)


def save_table(table: pd.DataFrame) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    rounded = table.round({"per_100k": 3, "t12m_per_100k": 3})
    rounded.to_csv(TABLE_PATH, index=False, date_format="%Y-%m-%d")


def load_table() -> pd.DataFrame:
    return pd.read_csv(TABLE_PATH, parse_dates=["month"])


def save_policy_rate(monthly: pd.Series) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame({"month": monthly.index, "policy_rate": monthly.to_numpy()})
    frame.to_csv(POLICY_RATE_PATH, index=False, date_format="%Y-%m-%d")


def load_policy_rate() -> pd.Series:
    """Month-end policy rate in percent, indexed by the first day of the month."""
    frame = pd.read_csv(POLICY_RATE_PATH, parse_dates=["month"])
    return frame.set_index("month")["policy_rate"]
