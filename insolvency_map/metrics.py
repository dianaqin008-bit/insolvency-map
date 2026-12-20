"""The calculations: per-capita rates, trailing 12-month rates, lag correlations.

Every function here takes plain pandas Series indexed by month (the first day
of each month, with no months missing) so each one can be checked by hand.

Why per capita? Ontario files more insolvencies than Prince Edward Island
because it has almost 90 times the people. Dividing by population turns a
count into a rate that can be compared across provinces.

Why trailing 12 months? Filings are seasonal: they tend to peak in March and
dip in December. A 12-month window always holds exactly one of each calendar
month, so the season cancels out and what is left is the trend.
"""

from __future__ import annotations

import pandas as pd

PER = 100_000  # rates are quoted per 100,000 residents


def spread_to_months(quarterly: pd.Series, months: pd.DatetimeIndex) -> pd.Series:
    """Give every month the most recent quarterly value.

    Population estimates are dated January 1, April 1, July 1 and October 1.
    February and March reuse the January figure, and so on. Population moves
    by a fraction of a percent per quarter, so this is close enough.
    """
    combined = quarterly.reindex(quarterly.index.union(months)).ffill()
    return combined.reindex(months)


def per_100k(counts: pd.Series, population: pd.Series) -> pd.Series:
    """Filings in one month per 100,000 residents."""
    return counts / population * PER


def trailing_12m_sum(counts: pd.Series) -> pd.Series:
    """Total over the 12 months ending in each month.

    The first 11 months have no full year behind them, so they are blank.
    """
    return counts.rolling(12, min_periods=12).sum()


def trailing_12m_rate(counts: pd.Series, population: pd.Series) -> pd.Series:
    """Filings over the last 12 months per 100,000 residents.

    The top is the 12-month total. The bottom is the average population over
    the same 12 months, so a fast-growing province is not flattered by
    dividing last year's filings by today's larger population.
    """
    average_population = population.rolling(12, min_periods=12).mean()
    return trailing_12m_sum(counts) / average_population * PER


def year_over_year_change(series: pd.Series) -> pd.Series:
    """Change from the same month a year earlier, as a fraction (0.05 is +5%)."""
    return series / series.shift(12) - 1


def add_rates(table: pd.DataFrame) -> pd.DataFrame:
    """Add `per_100k` and `t12m_per_100k` columns, region by region.

    `table` needs the columns region, month, insolvencies and population.
    """
    pieces = []
    for _, group in table.groupby("region", sort=False):
        group = group.sort_values("month").copy()
        group["per_100k"] = per_100k(group["insolvencies"], group["population"])
        group["t12m_per_100k"] = trailing_12m_rate(
            group["insolvencies"], group["population"]
        )
        pieces.append(group)
    return pd.concat(pieces, ignore_index=True)


def lag_correlations(
    driver: pd.Series, response: pd.Series, max_lag: int = 24
) -> pd.DataFrame:
    """Correlation between `driver` k months ago and `response` today.

    For each lag k from 0 to `max_lag`, the driver value from month t - k is
    paired with the response value from month t, and the ordinary (Pearson)
    correlation of those pairs is reported. A peak at lag 12 would mean the
    response lines up best with where the driver was a year earlier.

    This is a description, not proof of cause. Two series that both drift
    over time can show a high correlation at every lag for no reason at all.

    Returns one row per lag: lag, correlation, months (pairs used).
    """
    # shift() below moves values by rows, so every row must be exactly one month.
    expected = pd.date_range(driver.index[0], periods=len(driver), freq="MS")
    if not driver.index.equals(expected):
        raise ValueError("driver must have one value per month with no gaps")

    response = response.reindex(driver.index)
    rows = []
    for lag in range(max_lag + 1):
        earlier_driver = driver.shift(lag)  # the value from `lag` months before
        both_present = earlier_driver.notna() & response.notna()
        rows.append(
            {
                "lag": lag,
                "correlation": earlier_driver[both_present].corr(response[both_present]),
                "months": int(both_present.sum()),
            }
        )
    return pd.DataFrame(rows)


# TODO(you): stretch goal 1. Levels of two slow-moving series are a weak test.
# Write `lag_correlations_of_changes(driver, response, max_lag)` that first
# turns both series into 12-month changes (driver.diff(12) and
# year_over_year_change(response)) and then calls lag_correlations. Compare
# the two charts: does the peak move, and does it get clearer?

# TODO(you): stretch goal 2. Add `proposal_share(proposals, insolvencies)`:
# trailing 12-month proposals divided by trailing 12-month insolvencies. The
# share has climbed for years, and it differs a lot between provinces.
