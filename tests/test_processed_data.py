"""Checks on the real table saved in data/processed/.

These run offline. The annual totals were read on 2026-12-20 from a separate
file the Office of the Superintendent of Bankruptcy publishes, "Historic
Insolvency Statistics - Annual (from 1987)", so they are an independent check
that the monthly workbook was parsed correctly.
"""

import pandas as pd
import pytest

from insolvency_map import dataset, metrics
from insolvency_map.regions import CANADA, PROVINCES, REGIONS


@pytest.fixture(scope="module")
def table() -> pd.DataFrame:
    return dataset.load_table()


@pytest.mark.parametrize(
    "region, year, published_total",
    [
        ("Canada", 2019, 137_178),
        ("Canada", 2024, 137_295),
        ("Canada", 2025, 140_457),
        ("Ontario", 2019, 44_852),
        ("Ontario", 2024, 51_637),
    ],
)
def test_monthly_counts_add_up_to_the_published_annual_total(table, region, year, published_total):
    rows = table[(table["region"] == region) & (table["month"].dt.year == year)]
    assert len(rows) == 12
    assert rows["insolvencies"].sum() == published_total


def test_bankruptcies_plus_proposals_equal_insolvencies(table):
    assert (table["bankruptcies"] + table["proposals"] == table["insolvencies"]).all()


def test_every_region_has_every_month(table):
    assert sorted(table["region"].unique()) == sorted(REGIONS)
    for region in REGIONS:
        months = table[table["region"] == region]["month"]
        expected = pd.date_range(months.min(), months.max(), freq="MS")
        assert list(months) == list(expected)


def test_provinces_add_up_to_just_under_canada(table):
    # The gap is the three territories, which are left out of the table.
    by_month = table.pivot(index="month", columns="region", values="insolvencies")
    gap = by_month[CANADA] - by_month[PROVINCES].sum(axis=1)
    assert (gap >= 0).all()
    assert gap.sum() / by_month[CANADA].sum() < 0.005


def test_saved_rates_match_a_fresh_calculation(table):
    ontario = table[table["region"] == "Ontario"].set_index("month")
    fresh = metrics.trailing_12m_rate(ontario["insolvencies"], ontario["population"])
    assert ontario["t12m_per_100k"].iloc[-1] == pytest.approx(fresh.iloc[-1], abs=0.001)
    assert ontario["t12m_per_100k"].iloc[:11].isna().all()


def test_policy_rate_is_monthly_and_plausible():
    policy_rate = dataset.load_policy_rate()
    expected = pd.date_range(policy_rate.index[0], periods=len(policy_rate), freq="MS")
    assert policy_rate.index.equals(expected)
    assert policy_rate.between(0, 10).all()
    # The Bank of Canada held the rate at 0.25% from March 2020 to March 2022.
    assert policy_rate.loc["2021-01-01"] == 0.25
