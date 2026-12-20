"""Plotly figures for the app. Each function takes data and returns a figure."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from insolvency_map.regions import CANADA

# A colourblind-safe order. Four colours, so at most four provinces at once.
PROVINCE_COLOURS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
BLUE = PROVINCE_COLOURS[0]
NEUTRAL = "#9c9c9c"  # national series: the reference everything is compared with
GRID = "rgba(128,128,128,0.2)"
ZERO_LINE = "rgba(128,128,128,0.6)"
MAX_PROVINCES = len(PROVINCE_COLOURS)

PANEL_TITLES = (
    "Consumer insolvencies per 100,000 residents, last 12 months",
    "Unemployment rate",
    "Bank of Canada policy rate",
)


def _base_layout(fig: go.Figure, height: int = 340) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        showlegend=False,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def colour_for(region: str, provinces: list[str]) -> str:
    """Grey for Canada; otherwise the colour for that province's place in the list."""
    if region == CANADA:
        return NEUTRAL
    return PROVINCE_COLOURS[provinces.index(region)]


def stress_panels(
    table: pd.DataFrame,
    policy_rate: pd.Series,
    provinces: list[str],
    start: pd.Timestamp,
) -> go.Figure:
    """Three charts stacked on one time axis.

    Top: trailing 12-month insolvency rate. Middle: unemployment rate.
    Bottom: policy rate. They have different units, so each gets its own
    y-axis in its own panel instead of sharing one chart with two scales.
    """
    if len(provinces) > MAX_PROVINCES:
        raise ValueError(f"Pick at most {MAX_PROVINCES} provinces")

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=PANEL_TITLES,
    )
    table = table[table["month"] >= start]

    for region in [CANADA] + list(provinces):
        rows = table[table["region"] == region]
        colour = colour_for(region, provinces)
        fig.add_trace(
            go.Scatter(
                x=rows["month"],
                y=rows["t12m_per_100k"],
                name=region,
                legendgroup=region,
                mode="lines",
                line=dict(color=colour, width=2),
                hovertemplate="%{y:.0f} per 100,000",
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=rows["month"],
                y=rows["unemployment_rate"],
                name=region,
                legendgroup=region,  # one legend entry controls both panels
                showlegend=False,
                mode="lines",
                line=dict(color=colour, width=2),
                hovertemplate="%{y:.1f}% unemployed",
            ),
            row=2,
            col=1,
        )

    policy_rate = policy_rate[policy_rate.index >= start]
    fig.add_trace(
        go.Scatter(
            x=policy_rate.index,
            y=policy_rate.to_numpy(),
            name="Policy rate",
            showlegend=False,
            mode="lines",
            # The rate jumps on announcement days and is flat in between.
            line=dict(color=NEUTRAL, width=2, shape="hv"),
            hovertemplate="%{y:.2f}% policy rate",
        ),
        row=3,
        col=1,
    )

    last_month = max(table["month"].max(), policy_rate.index.max())
    fig.update_xaxes(showgrid=False, range=[start, last_month])
    fig.update_yaxes(gridcolor=GRID, zeroline=False, rangemode="tozero")
    fig.update_yaxes(title_text="per 100,000", row=1, col=1)
    fig.update_yaxes(title_text="% of labour force", ticksuffix="%", row=2, col=1)
    fig.update_yaxes(title_text="% a year", ticksuffix="%", row=3, col=1)
    fig.update_annotations(font_size=14, x=0, xanchor="left")  # panel titles, left-aligned
    fig.update_layout(
        height=760,
        margin=dict(l=10, r=10, t=70, b=10),
        hovermode="x unified",
        hoversubplots="axis",  # one hover box that reads all three panels
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.05, x=0),
    )
    return fig


def ranked_bars(latest: pd.DataFrame, period_label: str) -> go.Figure:
    """Provinces ranked by their trailing 12-month insolvency rate.

    `latest` has one row per region with the columns region and t12m_per_100k.
    Canada is drawn in grey as the yardstick; every province is the same blue
    because the bar length already shows the value.
    """
    ranked = latest.sort_values("t12m_per_100k")  # plotly draws the last row on top
    colours = [NEUTRAL if region == CANADA else BLUE for region in ranked["region"]]
    fig = go.Figure(
        go.Bar(
            x=ranked["t12m_per_100k"],
            y=ranked["region"],
            orientation="h",
            marker=dict(color=colours, cornerradius=4),
            text=[f"{value:,.0f}" for value in ranked["t12m_per_100k"]],
            textposition="outside",
            textfont=dict(size=12),
            cliponaxis=False,
            hovertemplate="%{y}: %{x:.1f} per 100,000<extra></extra>",
        )
    )
    fig.update_layout(bargap=0.45)
    fig.update_xaxes(
        title_text=f"Consumer insolvencies per 100,000 residents, {period_label}",
        range=[0, ranked["t12m_per_100k"].max() * 1.12],
    )
    fig = _base_layout(fig, height=420)
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False, ticksuffix="  ")  # a little air before the bars
    return fig


def lag_bars(lags: pd.DataFrame) -> go.Figure:
    """Correlation at each lag, on a fixed -1 to +1 scale.

    The scale is fixed on purpose: a correlation of 0.1 should look small.
    Only the highest bar is labelled.
    """
    best = lags.loc[lags["correlation"].idxmax()]
    fig = go.Figure(
        go.Bar(
            x=lags["lag"],
            y=lags["correlation"],
            marker=dict(color=BLUE, cornerradius=3),
            customdata=lags["months"],
            hovertemplate=(
                "Policy rate %{x} months earlier<br>"
                "correlation %{y:+.2f} over %{customdata} months<extra></extra>"
            ),
        )
    )
    fig.add_annotation(
        x=best["lag"],
        y=max(best["correlation"], 0),
        text=f"Highest: {best['correlation']:+.2f} at {int(best['lag'])} months",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1,
        ax=0,
        ay=-36,
    )
    fig.update_layout(bargap=0.35)
    fig.update_xaxes(title_text="Lag in months (how far back the policy rate is taken from)", dtick=3)
    fig.update_yaxes(title_text="Correlation (-1 to +1)", range=[-1, 1], dtick=0.5)
    fig = _base_layout(fig, height=360)
    fig.update_yaxes(zeroline=True, zerolinecolor=ZERO_LINE, zerolinewidth=1)
    return fig
