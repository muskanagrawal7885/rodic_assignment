"""Exploratory tables and figures for one state.

Each plot function takes the cleaned DataFrame, saves a PNG into out_dir and
returns the figure (so notebooks can display it). The caller closes figures.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _save(fig, out_dir, name):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_dir / name, dpi=150)
    return fig


# ---------- tables ----------

def counts_by_year_source(df):
    """Crashes per year split by data provider. This is the main coverage check."""
    return pd.crosstab(df["Year"], df["Source"].astype(str), margins=True, margins_name="Total")


def severity_share_by_year(df):
    return pd.crosstab(df["Year"], df["Severity"], normalize="index").round(3)


def major_share_by_year_source(df):
    """Share of Severity 3-4 crashes per year and source.

    If severity were a property of the crash, this would be similar across
    sources. It is not, which matters for the severity weighting.
    """
    major = df["Severity"] >= 3
    return major.groupby([df["Year"], df["Source"].astype(str)]).mean().unstack().round(3)


def feature_share_by_year(df, features):
    """Share of crashes flagged with each road feature, per year.

    If these move a lot between years without a real-world reason, it points
    to a change in how the data was collected or tagged.
    """
    return df.groupby("Year")[features].mean().round(3)


# ---------- figures ----------

def plot_missing(missing_share, out_dir):
    fig, ax = plt.subplots(figsize=(7, 4))
    if missing_share.empty:
        ax.text(0.5, 0.5, "no missing values", ha="center", va="center", transform=ax.transAxes)
    else:
        (missing_share * 100).plot.barh(ax=ax, color="#4c72b0")
        ax.invert_yaxis()
    ax.set_xlabel("% of rows missing")
    ax.set_title("Missing values (raw rows for the state)")
    return _save(fig, out_dir, "01_missing_values.png")


def plot_severity(df, out_dir):
    fig, ax = plt.subplots(figsize=(5, 3.5))
    counts = df["Severity"].value_counts().sort_index()
    ax.bar(counts.index.astype(str), counts.values, color="#4c72b0")
    for x, v in zip(counts.index.astype(str), counts.values):
        ax.annotate(f"{v / counts.sum():.1%}", (x, v), ha="center", va="bottom", fontsize=8)
    ax.set_xlabel("Severity (1 = least traffic impact, 4 = most)")
    ax.set_ylabel("crashes")
    ax.set_title("Severity distribution")
    return _save(fig, out_dir, "02_severity.png")


def plot_monthly_by_source(df, out_dir, periods):
    monthly = (
        df.groupby([df["Start_Time"].dt.to_period("M"), df["Source"].astype(str)])
        .size()
        .unstack(fill_value=0)
    )
    monthly.index = monthly.index.to_timestamp()

    fig, ax = plt.subplots(figsize=(10, 4))
    monthly.plot.area(ax=ax, linewidth=0, alpha=0.8)
    b0, b1 = periods["before"]
    a0, a1 = periods["after"]
    ax.axvspan(pd.Timestamp(f"{b0}-01-01"), pd.Timestamp(f"{b1}-12-31"), color="green", alpha=0.07, label="before (rank)")
    ax.axvspan(pd.Timestamp(f"{a0}-01-01"), pd.Timestamp(f"{a1}-12-31"), color="red", alpha=0.07, label="after (test)")
    ax.set_ylabel("crashes per month")
    ax.set_xlabel("")
    ax.set_title("Monthly crashes by data source")
    ax.legend(loc="upper left", fontsize=8)
    return _save(fig, out_dir, "03_monthly_by_source.png")


def plot_severity_by_year(share, out_dir):
    fig, ax = plt.subplots(figsize=(7, 4))
    share.plot.bar(stacked=True, ax=ax, colormap="viridis", width=0.8)
    ax.set_ylabel("share of crashes")
    ax.set_title("Severity mix by year")
    ax.legend(title="Severity", bbox_to_anchor=(1.01, 1), loc="upper left")
    return _save(fig, out_dir, "04_severity_by_year.png")


def plot_hour_day(df, out_dir):
    table = pd.crosstab(df["DayOfWeek"], df["Hour"])
    table.index = [DAY_NAMES[i] for i in table.index]
    fig, ax = plt.subplots(figsize=(10, 3.5))
    sns.heatmap(table, cmap="rocket_r", ax=ax, cbar_kws={"label": "crashes"})
    ax.set_xlabel("hour of day")
    ax.set_ylabel("")
    ax.set_title("Crashes by day and hour")
    return _save(fig, out_dir, "05_hour_by_day.png")


def plot_weather(df, out_dir, top=15):
    counts = df["Weather_Condition"].astype(str).value_counts().head(top)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    counts.plot.barh(ax=ax, color="#4c72b0")
    ax.invert_yaxis()
    ax.set_xlabel("crashes")
    ax.set_title(f"Top {top} weather conditions")
    return _save(fig, out_dir, "06_weather.png")


def plot_road_features(df, features, out_dir):
    share = df[features].mean().sort_values() * 100
    fig, ax = plt.subplots(figsize=(6, 4))
    share.plot.barh(ax=ax, color="#4c72b0")
    ax.set_xlabel("% of crashes with the feature nearby")
    ax.set_title("Road features (OpenStreetMap tags)")
    return _save(fig, out_dir, "07_road_features.png")


def plot_spatial(df, out_dir):
    fig, ax = plt.subplots(figsize=(6, 7))
    hb = ax.hexbin(df["Start_Lng"], df["Start_Lat"], gridsize=150, bins="log", cmap="inferno", mincnt=1)
    fig.colorbar(hb, ax=ax, label="crashes (log scale)")
    ax.set_aspect(1 / np.cos(np.radians(df["Start_Lat"].mean())))
    ax.set_xlabel("longitude")
    ax.set_ylabel("latitude")
    ax.set_title("Where crashes are recorded")
    return _save(fig, out_dir, "08_spatial_density.png")
