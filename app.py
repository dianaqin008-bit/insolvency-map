"""Insolvency Map: Streamlit app.

Run with:  streamlit run app.py

The app reads the small tables in data/processed/, so it works offline.
Rebuild them with:  python refresh_data.py --force
"""

import pandas as pd
import streamlit as st

from insolvency_map import charts, dataset, metrics
from insolvency_map.regions import CANADA, PROVINCES

st.set_page_config(page_title="Insolvency Map", page_icon="📉", layout="wide")

DEFAULT_PROVINCES = ["Ontario", "Quebec", "Alberta", "British Columbia"]
MAX_LAG = 24  # months


@st.cache_data
def load_data():
    return dataset.load_table(), dataset.load_policy_rate()


table, policy_rate = load_data()
canada = table[table["region"] == CANADA].set_index("month")
last_month = table["month"].max()
first_full_year = int(table["month"].dt.year.min()) + 1  # a 12-month rate needs a year of data

# ---- Inputs -----------------------------------------------------------------
with st.sidebar:
    st.header("What to show")
    provinces = st.multiselect(
        "Provinces",
        PROVINCES,
        default=DEFAULT_PROVINCES,
        max_selections=charts.MAX_PROVINCES,
    )
    st.caption(
        f"Up to {charts.MAX_PROVINCES} provinces at a time, so every line keeps "
        "a colour you can tell apart. Canada is always shown in grey."
    )
    start_year = st.slider("Start year", first_full_year, last_month.year - 2, 2009)
    st.caption("The policy rate series from the Bank of Canada starts in April 2009.")

start = pd.Timestamp(year=start_year, month=1, day=1)

# ---- Headline ---------------------------------------------------------------
st.title("Insolvency Map")
st.caption(
    "Where is household credit stress building in Canada, and how far does it "
    "lag interest rates? Consumer insolvencies (bankruptcies plus proposals) "
    "per 100,000 residents, by province."
)

latest = table[table["month"] == last_month]
ranked = latest[latest["region"] != CANADA].sort_values("t12m_per_100k")
lowest, highest = ranked.iloc[0], ranked.iloc[-1]
canada_rate = canada["t12m_per_100k"]
canada_change = metrics.year_over_year_change(canada_rate).iloc[-1]

col1, col2, col3 = st.columns(3)
col1.metric(
    "Canada, last 12 months",
    f"{canada_rate.iloc[-1]:,.0f} per 100,000",
    delta=f"{canada_change:+.1%} from a year earlier",
    delta_color="inverse",  # more insolvencies is bad news, so up is red
)
col2.metric(f"Highest: {highest['region']}", f"{highest['t12m_per_100k']:,.0f} per 100,000")
col3.metric(f"Lowest: {lowest['region']}", f"{lowest['t12m_per_100k']:,.0f} per 100,000")
st.caption(
    f"Latest month of insolvency data: {last_month:%B %Y}. Rates count filings over "
    "the 12 months ending then, divided by the average population (all ages) "
    "over the same 12 months."
)

# ---- Over time --------------------------------------------------------------
st.subheader("Insolvencies, unemployment and the policy rate")
st.plotly_chart(
    charts.stress_panels(table, policy_rate, provinces, start), width="stretch"
)
st.caption(
    "Three separate charts on one time axis, because the units differ. "
    "Insolvencies are a 12-month total, which removes the seasonal pattern but "
    "also means a sudden change takes up to a year to show in full. "
    "Sources: Office of the Superintendent of Bankruptcy, Statistics Canada, Bank of Canada."
)

# ---- Ranking ----------------------------------------------------------------
st.subheader("Where is the rate highest right now?")
period_label = f"12 months to {last_month:%b %Y}"
st.plotly_chart(charts.ranked_bars(latest, period_label), width="stretch")

with st.expander("Table: latest 12 months by province"):
    twelve_months = table[table["month"] > last_month - pd.DateOffset(months=12)]
    summary = twelve_months.groupby("region")[["insolvencies", "bankruptcies", "proposals"]].sum()
    summary["t12m_per_100k"] = latest.set_index("region")["t12m_per_100k"]
    summary["unemployment_rate"] = latest.set_index("region")["unemployment_rate"]
    summary = summary.sort_values("t12m_per_100k", ascending=False).reset_index()
    st.dataframe(
        summary,
        column_config={
            "region": "Region",
            "insolvencies": st.column_config.NumberColumn("Insolvencies", format="localized"),
            "bankruptcies": st.column_config.NumberColumn("Bankruptcies", format="localized"),
            "proposals": st.column_config.NumberColumn("Proposals", format="localized"),
            "t12m_per_100k": st.column_config.NumberColumn("Per 100,000 residents", format="%.1f"),
            "unemployment_rate": st.column_config.NumberColumn(
                f"Unemployment rate, {last_month:%b %Y}", format="%.1f%%"
            ),
        },
        hide_index=True,
    )

# TODO(you): stretch goal 2. Bankruptcies versus proposals as its own view.
# The counts are already in `table`. Add metrics.proposal_share (see the TODO
# in metrics.py), then chart the share over time for the selected provinces.
# A proposal keeps the house, so the mix says something about who is filing.

# TODO(you): optional. Turn the ranking into a real map with a choropleth
# (plotly's go.Choropleth plus a province boundary file with an open licence).
# Until then the project is a "map" in name only; see the README.

# ---- Lag view ---------------------------------------------------------------
st.subheader("How far do insolvencies lag the policy rate?")
lags = metrics.lag_correlations(policy_rate, canada_rate, max_lag=MAX_LAG)
best = lags.loc[lags["correlation"].idxmax()]

st.plotly_chart(charts.lag_bars(lags), width="stretch")
st.caption(
    f"Each bar pairs Canada's 12-month insolvency rate with the policy rate from "
    f"that many months earlier ({policy_rate.index.min():%B %Y} to {last_month:%B %Y}, "
    f"{int(lags['months'].max())} months at lag 0 and {int(lags['months'].min())} at "
    f"lag {MAX_LAG}). The highest correlation is {best['correlation']:+.2f} at "
    f"{int(best['lag'])} months."
)
st.warning(
    "Read this as a description, not a cause. Both series move slowly, so "
    "neighbouring months are not independent and a correlation can appear or "
    "vanish by chance. A rate story also leaves a lot unexplained: the same "
    "0.25% policy rate came with the highest insolvency rate in this period "
    "(the 12 months to December 2009) and the lowest (the 12 months to March 2021)."
)

# TODO(you): stretch goal 1. Redo this view on changes instead of levels:
# the 12-month change in the policy rate against the year-over-year change in
# the insolvency rate (see the TODO in metrics.py). Show both charts side by
# side and say which one you trust more, and why.

with st.expander("Table: correlation at each lag"):
    st.dataframe(
        lags,
        column_config={
            "lag": "Lag (months)",
            "correlation": st.column_config.NumberColumn("Correlation", format="%.3f"),
            "months": "Months used",
        },
        hide_index=True,
    )

with st.expander("How the numbers are built"):
    st.markdown(
        """
**Consumer insolvencies** are bankruptcies plus proposals filed by individuals,
counted by the Office of the Superintendent of Bankruptcy.

**Per 100,000 residents** divides by Statistics Canada's population estimate
for the province (everyone, not only adults). Population is published every
three months; each month uses the latest figure available at that point.

**Last 12 months** adds up the 12 months ending in the month shown. Filings
are seasonal (March is usually the busiest month, December and January the
quietest), and a 12-month total always contains one of each, so the season cancels out.

**Lag correlation** shifts the policy rate back by 0 to 24 months and measures
how closely it lines up with the insolvency rate each time.

The three territories are left out because they file only a handful of
insolvencies a month. They are still part of the Canada total.
"""
    )
