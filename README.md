# Insolvency Map

A dashboard that tracks consumer insolvencies in each Canadian province, per 100,000 residents, next to unemployment and the Bank of Canada policy rate.

<!-- TODO(you): add a screenshot or GIF of the app here, and the live link once deployed. -->

## The question

Where is household credit stress building, and how far does it lag interest rate increases? A consumer insolvency is a person filing for bankruptcy or making a formal proposal to repay part of what they owe. Lenders watch these filings as an early warning for credit losses: a province where the rate is climbing is one where loan books are about to get worse.

## Findings

- Canada had 350.1 consumer insolvencies per 100,000 residents in the 12 months to October 2026, up 4.4% from a year earlier. 78% of them were proposals, where the person repays part of the debt, and not bankruptcies.
- The highest rates are in Atlantic Canada: Newfoundland and Labrador 445.9, New Brunswick 401.6 and Nova Scotia 399.7. The lowest is Manitoba at 275.0. The fastest growth is somewhere else: British Columbia (+8.9%) and Ontario (+8.6%).
- The policy rate on its own says little about insolvencies. The correlation between the two is -0.24 with no lag and peaks at only +0.08, at a lag of 19 months. The same 0.25% policy rate came with both the highest insolvency rate in the data (451.8, in the 12 months to December 2009) and the lowest (228.9, in the 12 months to March 2021).

## Results from the first run (2026-12-20)

These are the numbers the code produced from data downloaded on 2026-12-20. Insolvency data ran to October 2026. They are descriptions of the data, not conclusions.

**Canada.** 146,186 consumer insolvencies in the 12 months to October 2026 (32,348 bankruptcies and 113,838 proposals, so 78% were proposals). That is 350.1 per 100,000 residents, up 4.4% from 335.5 a year earlier.

**By province, 12 months to October 2026, per 100,000 residents.**

| Region | Rate | A year earlier | Change |
|---|---|---|---|
| Newfoundland and Labrador | 445.9 | 437.0 | +2.0% |
| New Brunswick | 401.6 | 405.8 | -1.0% |
| Nova Scotia | 399.7 | 393.9 | +1.5% |
| Quebec | 386.2 | 384.2 | +0.5% |
| Alberta | 372.8 | 378.7 | -1.6% |
| Prince Edward Island | 350.7 | 328.8 | +6.7% |
| *Canada* | *350.1* | *335.5* | *+4.4%* |
| Ontario | 349.7 | 321.9 | +8.6% |
| British Columbia | 287.5 | 263.9 | +8.9% |
| Saskatchewan | 284.8 | 287.2 | -0.8% |
| Manitoba | 275.0 | 260.4 | +5.6% |

**History.** The Canada rate peaked at 451.8 in the 12 months to December 2009 and fell to 228.9 in the 12 months to March 2021, its lowest since October 1995.

**Lag view.** Over April 2009 to October 2026, the correlation between the policy rate and Canada's 12-month insolvency rate is -0.24 with no lag, crosses zero at a lag of 10 months, and is highest at +0.08 with a lag of 19 months (192 months of data). All of these are weak. A correlation of 0.08 means the policy rate "explains" well under 1% of the variation. Caveats: this compares the levels of two slow-moving series, the 12-month window itself delays the insolvency series by up to a year, and the same 0.25% policy rate came with both the highest insolvency rate in the sample (12 months to December 2009) and the lowest (12 months to March 2021).

**Seasonality.** From 2010 to 2019, March filings were on average 10% above that year's monthly average, December 14% below and January 11% below.

**Check against a second source.** The monthly counts add up exactly to the annual totals the Office of the Superintendent of Bankruptcy publishes in a separate file: Canada 137,178 (2019), 137,295 (2024) and 140,457 (2025); Ontario 44,852 (2019) and 51,637 (2024). This is one of the tests.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app reads two small files in `data/processed/`, so it works without internet.

Update the data (new insolvency figures come out about once a month):

```bash
python refresh_data.py --force
```

The first refresh downloads about 60 MB into `data/raw/`, which is not committed. Without `--force` the script reuses whatever is already there.

Run the tests:

```bash
pytest
```

## How it works

| File | What it does |
|---|---|
| `insolvency_map/osb.py` | Finds, downloads and untangles the insolvency workbook |
| `insolvency_map/statcan.py` | Population and unemployment from Statistics Canada |
| `insolvency_map/valet.py` | Policy rate from the Bank of Canada |
| `insolvency_map/metrics.py` | Per-capita rates, 12-month rates, lag correlations |
| `insolvency_map/dataset.py` | Joins the sources into one table and saves it |
| `insolvency_map/charts.py` | Builds the Plotly charts |
| `insolvency_map/cache.py` | Downloads each file once and keeps it in `data/raw/` |
| `insolvency_map/regions.py` | The list of regions covered |
| `refresh_data.py` | Runs the whole pipeline and rewrites `data/processed/` |
| `app.py` | The Streamlit page |
| `tests/` | Hand-computed examples for the math, plus checks on the real table |

**Per 100,000 residents.** A count of filings mostly tells you how big a province is. Dividing by population gives a rate that can be compared. The population is everyone living in the province, children included, because that is what Statistics Canada publishes every quarter. Each month uses the latest quarterly estimate available at that point.

**Why 12-month totals.** Filings are seasonal: March is usually the busiest month, December and January the quietest. Comparing March with February would mostly measure the calendar. A total over the last 12 months always contains one of each calendar month, so the season cancels out and the trend is left. The rate is that 12-month total divided by the average population over the same 12 months. The cost is speed: a sudden change takes up to a year to show in full.

**Lag correlation.** To ask whether insolvencies follow the policy rate, the policy rate is shifted back by 0, 1, 2 ... 24 months and its correlation with Canada's 12-month insolvency rate is measured each time. If insolvencies followed rates with a clear delay, the bars would rise to a peak at that delay. The chart keeps its scale fixed at -1 to +1 so a small correlation looks small.

**One time axis, three charts.** Insolvencies per 100,000, the unemployment rate and the policy rate have different units. They are drawn as three stacked charts sharing the time axis, never as one chart with two y-axes, because the way two scales line up is arbitrary and can make any two lines look related.

## Data

| What | Source | ID | Frequency | Licence |
|---|---|---|---|---|
| Consumer insolvencies, bankruptcies and proposals by province | Office of the Superintendent of Bankruptcy, [Historic Insolvency Statistics - Monthly (from 1987)](https://open.canada.ca/data/en/dataset/746709f1-c729-44a1-ba84-7be5eadd3664) | Open data package `746709f1-c729-44a1-ba84-7be5eadd3664` | Monthly, January 1987 on | [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada) |
| Population by province | Statistics Canada, Population estimates, quarterly | Table 17-10-0009 | Quarterly | [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence) |
| Unemployment rate by province, seasonally adjusted, age 15 and over | Statistics Canada, Labour Force Survey | Table 14-10-0287 | Monthly | Statistics Canada Open Licence |
| Policy rate (target for the overnight rate) | Bank of Canada [Valet API](https://www.bankofcanada.ca/valet/docs) | Series `V39079` | Daily, April 2009 on; the app uses the last value of each month | [Bank of Canada terms](https://www.bankofcanada.ca/terms/) |

None of these needs an account or a key.

`data/processed/insolvencies_by_province.csv` has one row per region and month: `region`, `month`, `insolvencies`, `bankruptcies`, `proposals`, `population`, `unemployment_rate`, `per_100k` (that month alone) and `t12m_per_100k` (last 12 months). `data/processed/policy_rate.csv` has `month` and `policy_rate`.

Contains information licensed under the Open Government Licence - Canada. Adapted from Statistics Canada tables 17-10-0009 and 14-10-0287, downloaded 2026-12-20; this does not constitute an endorsement by Statistics Canada of this project.

## Limitations

- It is a ranked bar chart, not a map yet. See the roadmap.
- Rates are per resident of any age. The Office of the Superintendent of Bankruptcy quotes its own rate per 1,000 residents aged 18 and over, so its numbers will not match these.
- The three territories are left out. They file a handful of insolvencies a month, so their rates jump around. Their filings are still in the Canada total.
- The lag view is a correlation between the levels of two slow-moving series. It cannot show cause, and with only about 17 years of policy rate data it covers just a few rate cycles.
- The policy rate series on Valet starts in April 2009, so nothing can be said here about earlier rate cycles.
- A province is a big place. Stress concentrated in one city or one industry is averaged away.
- Filing rules and the mix of bankruptcies and proposals have changed over 40 years, so comparing 1990 with today is not like for like.
- Recent months can be revised by the sources.

## Roadmap

- [x] Tidy monthly table from the insolvency workbook, with tests
- [x] Per-capita and 12-month rates
- [x] Dashboard: time series, ranking, lag view
- [x] Offline data file and a refresh script
- [x] Write the Findings section
- [ ] Deploy on Streamlit Community Cloud and link it above
- [ ] Lag analysis on changes instead of levels (12-month change in the policy rate against year-over-year change in insolvencies)
- [ ] Bankruptcies versus proposals: the mix over time and by province
- [ ] A real map: a choropleth of provinces using a boundary file with an open licence
- [ ] Per adult instead of per resident (Statistics Canada table 17-10-0005 has population by age, once a year)
