import datetime

import pandas as pd
import pytest

from insolvency_map.osb import parse_month_label, parse_workbook
from insolvency_map.regions import REGIONS


@pytest.mark.parametrize(
    "label, expected",
    [
        ("Jan/janv 1987", "1987-01-01"),
        ("Feb/fév 2022 ", "2022-02-01"),  # trailing space, as in the real file
        (" Mar 1988", "1988-03-01"),  # no French half
        ("Sep/Sept 2020", "2020-09-01"),
        (datetime.datetime(1987, 10, 1), "1987-10-01"),
        (datetime.datetime(2026, 10, 3), "2026-10-01"),  # stray day in the real file
    ],
)
def test_parse_month_label(label, expected):
    assert parse_month_label(label) == pd.Timestamp(expected)


@pytest.mark.parametrize("label", ["Total", "Xyz 1990", ""])
def test_parse_month_label_rejects_other_text(label):
    with pytest.raises(ValueError):
        parse_month_label(label)


def fake_workbook(regions: list[str]) -> pd.DataFrame:
    """A tiny sheet laid out like the real one. The counts are invented."""
    header = [
        "Insolvency Statistics/Statistiques sur l'insolvabilité",
        None,
        "Jan/janv 1987",
        "Feb/fév 1987",
        datetime.datetime(1987, 3, 1),
    ]
    rows = [header]
    for number, region in enumerate(regions, start=1):
        base = number * 100
        rows += [
            # Region name only on the first row of its block, labels bilingual.
            [f"{region}/Nom français", "Total Insolvencies/Nombre total", 9999, 9999, 9999],
            [None, "     Consumer Insolvencies/Insolvabilité des consommateurs", base, base + 10, base + 20],
            [None, "     Consumer Bankruptcies/Faillites des consommateurs", base - 30, base - 25, "0"],
            [None, "     Consumer Proposals/Propositions des consommateurs", 30, 35, base + 20],
            [None, "     Business Insolvencies/Insolvabilité des entreprises", 7, 7, 7],
        ]
    return pd.DataFrame(rows)


def test_parse_workbook_returns_one_row_per_region_and_month():
    table = parse_workbook(fake_workbook(REGIONS + ["Yukon"]))

    assert list(table.columns) == ["region", "month", "insolvencies", "bankruptcies", "proposals"]
    assert len(table) == len(REGIONS) * 3
    assert "Yukon" not in set(table["region"])  # territories are left out

    canada = table[table["region"] == "Canada"]  # first block, so base = 100
    assert list(canada["month"]) == list(pd.date_range("1987-01-01", periods=3, freq="MS"))
    assert list(canada["insolvencies"]) == [100, 110, 120]
    assert list(canada["bankruptcies"]) == [70, 75, 0]  # the text "0" became a number
    assert list(canada["proposals"]) == [30, 35, 120]

    # Ontario is the 7th block (Canada, then six provinces before it).
    ontario = table[table["region"] == "Ontario"]
    assert list(ontario["insolvencies"]) == [700, 710, 720]


def test_parse_workbook_rejects_a_gap_in_the_months():
    raw = fake_workbook(REGIONS)
    raw.iat[0, 4] = "May/mai 1987"  # skips March and April
    with pytest.raises(ValueError, match="consecutive"):
        parse_workbook(raw)


def test_parse_workbook_rejects_a_missing_region():
    without_ontario = [region for region in REGIONS if region != "Ontario"]
    with pytest.raises(ValueError, match="Ontario"):
        parse_workbook(fake_workbook(without_ontario))
