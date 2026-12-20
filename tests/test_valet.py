import pandas as pd

from insolvency_map.valet import month_end_values, parse_observations

# Shape copied from a real Valet response; no network needed to run this test.
PAYLOAD = {
    "observations": [
        {"d": "2026-12-17", "V39079": {"v": "2.75"}},
        {"d": "2026-12-16", "V39079": {"v": "2.75"}},
        {"d": "2026-12-15"},  # a date with no value for this series
        {"d": "2026-12-14", "V39079": {"v": "3.00"}},
    ]
}


def test_parse_observations_returns_sorted_floats():
    series = parse_observations(PAYLOAD, "V39079")
    assert list(series.values) == [3.00, 2.75, 2.75]
    assert series.index[0] == pd.Timestamp("2026-12-14")
    assert series.index.is_monotonic_increasing


def test_parse_observations_handles_empty_payload():
    assert parse_observations({}, "V39079").empty


def test_month_end_values_takes_the_last_value_in_each_month():
    # A made-up rate cut on January 20 and a hike on February 10.
    daily = pd.Series(
        [1.00, 1.00, 0.75, 0.75, 1.25],
        index=pd.to_datetime(
            ["2024-01-02", "2024-01-19", "2024-01-22", "2024-02-09", "2024-02-12"]
        ),
    )
    monthly = month_end_values(daily)
    assert list(monthly) == [0.75, 1.25]
    assert list(monthly.index) == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]
