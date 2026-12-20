import pandas as pd
import pytest

from insolvency_map import metrics

# All numbers in this file are made up for the tests and small enough to
# check with a calculator. None of them are real insolvency figures.


def months(start: str, periods: int) -> pd.DatetimeIndex:
    return pd.date_range(start, periods=periods, freq="MS")


def test_per_100k_is_count_over_population():
    counts = pd.Series([50.0, 30.0])
    population = pd.Series([200_000.0, 1_000_000.0])
    # 50 filings among 200,000 people is 25 per 100,000; 30 among a million is 3.
    assert list(metrics.per_100k(counts, population)) == [25.0, 3.0]


def test_spread_to_months_reuses_the_latest_quarter():
    quarterly = pd.Series(
        [1000.0, 1030.0], index=pd.to_datetime(["2024-01-01", "2024-04-01"])
    )
    monthly = metrics.spread_to_months(quarterly, months("2024-01-01", 6))
    assert list(monthly) == [1000.0, 1000.0, 1000.0, 1030.0, 1030.0, 1030.0]


def test_trailing_12m_sum_needs_a_full_year():
    counts = pd.Series(range(1, 15), index=months("2023-01-01", 14), dtype=float)
    total = metrics.trailing_12m_sum(counts)
    assert total.iloc[:11].isna().all()  # fewer than 12 months so far
    assert total.iloc[11] == 78  # 1 + 2 + ... + 12
    assert total.iloc[12] == 90  # 2 + 3 + ... + 13
    assert total.iloc[13] == 102  # 3 + 4 + ... + 14


def test_trailing_12m_sum_removes_a_seasonal_pattern():
    # Two identical years with a busy March. Month to month the counts jump
    # around, but every 12-month window holds the same twelve numbers.
    one_year = [80, 90, 150, 100, 100, 100, 90, 95, 100, 110, 105, 80]
    counts = pd.Series(one_year * 2, index=months("2022-01-01", 24), dtype=float)
    total = metrics.trailing_12m_sum(counts).dropna()
    assert (total == 1200).all()


def test_trailing_12m_rate_with_constant_population():
    counts = pd.Series([100.0] * 12, index=months("2024-01-01", 12))
    population = pd.Series([1_000_000.0] * 12, index=counts.index)
    rate = metrics.trailing_12m_rate(counts, population)
    # 1,200 filings in a year among a million people: 120 per 100,000.
    assert rate.iloc[-1] == pytest.approx(120.0)
    assert rate.iloc[:-1].isna().all()


def test_trailing_12m_rate_uses_average_population():
    counts = pd.Series([100.0] * 12, index=months("2024-01-01", 12))
    # Six months at 1.0 million, six at 1.2 million: the average is 1.1 million.
    population = pd.Series([1_000_000.0] * 6 + [1_200_000.0] * 6, index=counts.index)
    rate = metrics.trailing_12m_rate(counts, population)
    assert rate.iloc[-1] == pytest.approx(1200 / 1_100_000 * 100_000)  # 109.09


def test_year_over_year_change():
    series = pd.Series([200.0] * 12 + [210.0], index=months("2024-01-01", 13))
    change = metrics.year_over_year_change(series)
    assert change.iloc[-1] == pytest.approx(0.05)
    assert change.iloc[:12].isna().all()


def test_add_rates_works_region_by_region():
    index = months("2024-01-01", 12)
    table = pd.concat(
        [
            pd.DataFrame(
                {"region": "A", "month": index, "insolvencies": 100, "population": 1_000_000}
            ),
            pd.DataFrame(
                {"region": "B", "month": index, "insolvencies": 10, "population": 50_000}
            ),
        ],
        ignore_index=True,
    )
    result = metrics.add_rates(table)
    last = result[result["month"] == index[-1]].set_index("region")
    assert last.loc["A", "per_100k"] == pytest.approx(10.0)
    assert last.loc["A", "t12m_per_100k"] == pytest.approx(120.0)
    # Region B is small but has the higher rate: 120 filings among 50,000 people.
    assert last.loc["B", "t12m_per_100k"] == pytest.approx(240.0)
    # The 12-month window must not reach back into region A's rows.
    assert result[result["region"] == "B"]["t12m_per_100k"].notna().sum() == 1


def test_lag_correlation_matches_a_hand_computed_value():
    # Pairs (1,2) (2,4) (3,5) (4,4) (5,5):
    #   mean x = 3, mean y = 4
    #   sum of (x - 3)(y - 4) = 4 + 0 + 0 + 0 + 2 = 6
    #   sum of (x - 3)^2 = 10, sum of (y - 4)^2 = 6
    #   r = 6 / sqrt(10 * 6) = 0.7746
    index = months("2024-01-01", 5)
    driver = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], index=index)
    response = pd.Series([2.0, 4.0, 5.0, 4.0, 5.0], index=index)
    result = metrics.lag_correlations(driver, response, max_lag=0)
    assert result.loc[0, "correlation"] == pytest.approx(0.7746, abs=1e-4)
    assert result.loc[0, "months"] == 5


def test_lag_correlation_pairs_the_driver_from_k_months_earlier():
    # Same five pairs as above, but the response happens one month later.
    index = months("2024-01-01", 6)
    driver = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 9.0], index=index)
    response = pd.Series([7.0, 2.0, 4.0, 5.0, 4.0, 5.0], index=index)
    result = metrics.lag_correlations(driver, response, max_lag=1).set_index("lag")
    assert result.loc[1, "correlation"] == pytest.approx(0.7746, abs=1e-4)
    assert result.loc[1, "months"] == 5  # one month is lost to the shift


def test_lag_correlation_finds_a_known_lag():
    # The response is an exact copy of the driver, three months late.
    index = months("2020-01-01", 40)
    values = [1, 3, 2, 5, 4, 6, 9, 7, 8, 12] * 4
    driver = pd.Series(values, index=index, dtype=float)
    response = driver.shift(3)
    result = metrics.lag_correlations(driver, response, max_lag=6)
    best = result.loc[result["correlation"].idxmax()]
    assert best["lag"] == 3
    assert best["correlation"] == pytest.approx(1.0)
    assert list(result["lag"]) == [0, 1, 2, 3, 4, 5, 6]


def test_lag_correlation_only_uses_months_both_series_have():
    driver = pd.Series([1.0, 2.0, 4.0, 3.0, 5.0, 6.0], index=months("2024-03-01", 6))
    # The response starts earlier and ends earlier than the driver.
    response = pd.Series(range(8), index=months("2023-11-01", 8), dtype=float)
    result = metrics.lag_correlations(driver, response, max_lag=2).set_index("lag")
    assert result.loc[0, "months"] == 4  # March to June 2024 overlap
    assert result.loc[2, "months"] == 2


def test_lag_correlation_rejects_a_series_with_missing_months():
    index = pd.to_datetime(["2024-01-01", "2024-02-01", "2024-04-01"])  # no March
    driver = pd.Series([1.0, 2.0, 3.0], index=index)
    with pytest.raises(ValueError):
        metrics.lag_correlations(driver, driver, max_lag=1)
