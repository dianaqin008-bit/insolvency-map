import pandas as pd

from insolvency_map.statcan import filter_unemployment, tidy_population

# Column names copied from the real Statistics Canada files; the values are
# invented so the tests need no download.


def test_tidy_population_keeps_our_regions_and_drops_blanks():
    raw = pd.DataFrame(
        {
            "REF_DATE": ["2024-04-01", "2024-01-01", "2024-01-01", "2024-01-01", "1950-01-01"],
            "GEO": ["Ontario", "Ontario", "Canada", "Yukon", "Ontario"],
            "VALUE": [1010.0, 1000.0, 5000.0, 40.0, None],
        }
    )
    tidy = tidy_population(raw)
    assert list(tidy["region"]) == ["Canada", "Ontario", "Ontario"]
    assert list(tidy["population"]) == [5000.0, 1000.0, 1010.0]  # sorted by month
    assert tidy["month"].iloc[-1] == pd.Timestamp("2024-04-01")


def unemployment_row(**changes) -> dict:
    row = {
        "REF_DATE": "2024-05",
        "GEO": "Ontario",
        "Labour force characteristics": "Unemployment rate",
        "Gender": "Total - Gender",
        "Age group": "15 years and over",
        "Statistics": "Estimate",
        "Data type": "Seasonally adjusted",
        "VALUE": 6.5,
    }
    row.update(changes)
    return row


def test_filter_unemployment_keeps_only_the_headline_rate():
    raw = pd.DataFrame(
        [
            unemployment_row(),
            unemployment_row(GEO="Canada", VALUE=6.2),
            unemployment_row(GEO="Yukon", VALUE=4.0),  # not one of our regions
            unemployment_row(**{"Labour force characteristics": "Employment rate", "VALUE": 61.0}),
            unemployment_row(**{"Gender": "Men+", "VALUE": 6.9}),
            unemployment_row(**{"Age group": "15 to 24 years", "VALUE": 13.0}),
            unemployment_row(**{"Statistics": "Standard error of estimate", "VALUE": 0.2}),
            unemployment_row(**{"Data type": "Unadjusted", "VALUE": 6.8}),
        ]
    )
    result = filter_unemployment(raw)
    assert list(result["region"]) == ["Ontario", "Canada"]
    assert list(result["unemployment_rate"]) == [6.5, 6.2]
    assert result["month"].iloc[0] == pd.Timestamp("2024-05-01")
