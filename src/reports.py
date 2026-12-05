"""Phase 8: one-page sheet per top site (A4 PDF, built with matplotlib).

Everything on a sheet comes from the data. The notes at the bottom are
written from simple rules over the site's numbers (see `site_notes`), and
they are phrased as things to check on site, not as diagnoses: crash
records alone do not tell you why crashes happen.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle, Rectangle

from src.maps import TYPE_COLOURS
from src.sites import to_xy

WET = r"Rain|Drizzle|Storm|Thunder|Snow|Sleet|Hail|Showers"
FOG = r"Fog|Mist|Haze|Smoke"
SOURCE_COLOURS = {"Source1": "#1f77b4", "Source2": "#ff7f0e", "Source3": "#2ca02c"}
# (profile label, how many times the similar-site share counts as "more", what to look at)
CONDITION_CHECKS = [
    ("at night", 1.3, "street lighting, signs and markings that are visible at night"),
    ("wet weather", 1.5, "drainage, standing water and skid resistance of the surface"),
    ("fog / haze / smoke", 1.5, "visibility warnings and sight distance"),
    ("weekday peak hours", 1.2, "queues backing up into fast traffic (merges, lane drops, ramps)"),
    ("weekend", 1.3, "leisure and through traffic, and speeds when the road is less congested"),
]


def profile(crashes, major_levels):
    """Shares that describe when and how a group of crashes happened."""
    weather = crashes["Weather_Condition"].astype("string").fillna("")
    weekday = crashes["DayOfWeek"] < 5
    peak = weekday & crashes["Hour"].isin([6, 7, 8, 9, 15, 16, 17, 18])
    return pd.Series({
        "major (severity 3-4)": crashes["Severity"].isin(major_levels).mean(),
        "at night": crashes["Sunrise_Sunset"].astype("string").eq("Night").mean(),
        "wet weather": weather.str.contains(WET).mean(),
        "fog / haze / smoke": weather.str.contains(FOG).mean(),
        "weekday peak hours": peak.mean(),
        "weekend": (~weekday).mean(),
        "reported by Source2": crashes["Source"].astype(str).eq("Source2").mean(),
    })


def site_notes(site, prof, ref, flagged, last_year_ratio, src_growth):
    """Short data-based notes. Each rule is simple enough to explain in a viva."""
    notes = []
    if flagged:
        notes.append("DATA WARNING: crashes in 2019 fell below a quarter of the earlier rate. A source "
                     "may have renamed the road or stopped covering it; confirm before acting.")
    elif last_year_ratio < 0.5:
        notes.append(f"Crashes in 2019 were only {last_year_ratio:.0%} of the earlier yearly rate "
                     "(see the source chart). Part of this may be a reporting change (coverage or "
                     "road naming) rather than a safer road.")
    after_before = site["after_per_year"] / site["before_per_year"]
    change = ", ".join(f"{s} x{g:.1f}" for s, g in src_growth.items())
    notes.append(f"2020-21 had {site['after_per_year']:.0f} crashes a year against "
                 f"{site['before_per_year']:.0f} in 2016-19 ({after_before:.0%}). Coverage changed "
                 f"between the periods ({change} statewide), so compare with care.")
    for label, threshold, check in CONDITION_CHECKS:
        if prof[label] > threshold * ref[label] and prof[label] > 0.05:
            notes.append(f"More crashes {label} than similar sites ({prof[label]:.0%} vs "
                         f"{ref[label]:.0%}). Check {check}.")
    if prof["reported by Source2"] > 0.8:
        notes.append(f"{prof['reported by Source2']:.0%} of crashes come from one source (Source2), "
                     "which records severity differently from the others; the major share may be "
                     "partly a reporting effect.")
    if site["share_stop"] > 0.5:
        notes.append(f"{site['share_stop']:.0%} of crashes are tagged 'Stop' in OpenStreetMap. On a "
                     "freeway this usually means a toll plaza or metering point; check the layout.")
    if site["site_type"] == "interchange":
        notes.append("Road names are the two most common in the crash records. Freeway names have "
                     "aliases (e.g. I-105 = Glenn Anderson Fwy), so both can be the same road; "
                     "confirm the crossing road on the map link.")
    notes.append("Next step: a site visit and police collision reports (crash type, direction), "
                 "which this dataset does not have.")
    return notes


def _site_map(ax, site_id, site, crashes, nearby, proj, radius, cell_m, major_levels):
    cx, cy = to_xy(pd.DataFrame({"Start_Lat": [site["lat"]], "Start_Lng": [site["lng"]]}), proj)
    cx, cy = cx[0], cy[0]
    nx, ny = to_xy(nearby, proj)
    ax.scatter(nx - cx, ny - cy, s=2, c="#cfcfcf", linewidths=0, label="other crashes nearby")
    x, y = to_xy(crashes, proj)
    major = crashes["Severity"].isin(major_levels).to_numpy()
    ax.scatter(x[~major] - cx, y[~major] - cy, s=6, c="#4a90d9", alpha=0.6, linewidths=0,
               label=f"this site, minor ({(~major).sum()})")
    ax.scatter(x[major] - cx, y[major] - cy, s=6, c="#d62728", alpha=0.6, linewidths=0,
               label=f"this site, major ({major.sum()})")
    kind, a, b = site_id.split(":")[0], *site_id.rsplit(":", 2)[-2:]
    colour = TYPE_COLOURS[site["site_type"]]
    if kind in ("INT", "IC"):
        r = radius["intersection" if kind == "INT" else "interchange"]
        ax.add_patch(Circle((float(a) - cx, float(b) - cy), r, fill=False, ec=colour, lw=2))
        half = 3 * r
    else:
        x0, y0 = int(a) * cell_m - cx, int(b) * cell_m - cy
        ax.add_patch(Rectangle((x0, y0), cell_m, cell_m, fill=False, ec=colour, lw=2))
        half = cell_m
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    ax.set_aspect("equal")
    ax.set_xlabel("metres east of centre", fontsize=7)
    ax.set_ylabel("metres north of centre", fontsize=7)
    ax.tick_params(labelsize=6)
    ax.legend(fontsize=6, loc="upper left", markerscale=2, framealpha=0.85)
    ax.set_title("Crashes 2016-2019 (outline = site area)", fontsize=8)


def _numbers(ax, site, years_before):
    rows = [
        ("Rank: EB (main) / raw count", f"{site['rank_eb']:.0f} / {site['rank_raw']:.0f}"),
        ("Crashes 2016-19", f"{site['n_before']:.0f}  ({site['before_per_year']:.0f} a year)"),
        ("Major (severity 3-4)", f"{site['n_major']:.0f}  ({site['n_major'] / site['n_before']:.0%})"),
        ("Expected for similar sites", f"{site['mu_before'] / years_before:.1f} a year"),
        ("EB estimate", f"{site['eb_total'] / years_before:.1f} a year"),
        ("Weight on the model (w)", f"{site['w']:.2f}"),
        ("EB major share", f"{site['p_major_post']:.0%}"),
        ("Score (excess, major x3)", f"{site['score']:.0f}"),
        ("2020-21 (evaluation only)", f"{site['after_per_year']:.0f} a year"),
    ]
    ax.axis("off")
    table = ax.table(cellText=[[v] for _, v in rows], rowLabels=[k for k, _ in rows],
                     colWidths=[0.55], loc="center right", edges="horizontal")
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1, 1.35)
    ax.set_title("Key numbers", fontsize=8)


def _quarterly(ax, quarterly, split_quarter):
    q = quarterly.copy()
    bottom = np.zeros(len(q))
    x = np.arange(len(q))
    for src in [c for c in SOURCE_COLOURS if c in q]:
        ax.bar(x, q[src], bottom=bottom, color=SOURCE_COLOURS[src], width=0.85, label=src)
        bottom += q[src].to_numpy()
    split = list(q.index).index(split_quarter) if split_quarter in q.index else len(q)
    ax.axvspan(split - 0.5, len(q) - 0.5, color="#eeeeee", zorder=0)
    ax.text(split, ax.get_ylim()[1] * 0.92, " 2020-21: evaluation only", fontsize=6.5)
    step = 4
    ax.set_xticks(x[::step], [str(p) for p in q.index[::step]], fontsize=6, rotation=0)
    ax.tick_params(axis="y", labelsize=6)
    ax.set_ylabel("crashes per quarter", fontsize=7)
    ax.legend(fontsize=6, ncol=3, loc="upper left")
    ax.set_title("Crashes per quarter, by reporting source", fontsize=8)


def _hours(ax, crashes):
    # divide by the number of days of that kind (5 or 2) so a typical weekday
    # and a typical weekend day can be compared on one scale
    weekday = crashes["DayOfWeek"] < 5
    for mask, label, colour, days in [(weekday, "Mon-Fri", "#333333", 5), (~weekday, "Sat-Sun", "#d62728", 2)]:
        per_day = crashes.loc[mask, "Hour"].value_counts().reindex(range(24), fill_value=0) / days
        ax.plot(range(24), per_day, marker="o", ms=2.5, color=colour, label=label)
    ax.set_xticks(range(0, 24, 3))
    ax.tick_params(labelsize=6)
    ax.set_xlabel("hour of day", fontsize=7)
    ax.set_ylabel("crashes 2016-19 per day of the week", fontsize=7)
    ax.legend(fontsize=6)
    ax.set_title("When crashes happen", fontsize=8)


def _conditions(ax, prof, ref, site_type):
    labels = list(prof.index)
    y = np.arange(len(labels))
    ax.barh(y + 0.2, prof.values, height=0.4, color=TYPE_COLOURS[site_type], label="this site")
    ax.barh(y - 0.2, ref.values, height=0.4, color="#bbbbbb", label=f"all {site_type.replace('_', ' ')}s")
    ax.set_yticks(y, labels, fontsize=6.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.tick_params(axis="x", labelsize=6)
    ax.set_xlabel("share of crashes, 2016-19", fontsize=7)
    ax.legend(fontsize=6, loc="lower right")
    ax.set_title("Conditions compared with similar sites", fontsize=8)


def site_sheet(site_id, site, crashes, nearby, quarterly, ref, proj, radius, cell_m,
               major_levels, years_before, flagged, last_year_ratio, state, src_growth):
    """Build one A4 page and return the figure."""
    prof = profile(crashes, major_levels)
    fig = plt.figure(figsize=(8.27, 11.69))
    gs = fig.add_gridspec(5, 2, height_ratios=[0.5, 2.6, 1.5, 1.6, 1.6], hspace=0.55, wspace=0.35,
                          left=0.09, right=0.96, top=0.97, bottom=0.03)

    head = fig.add_subplot(gs[0, :])
    head.axis("off")
    warn = "   [DATA WARNING]" if flagged else ""
    head.text(0, 0.95, f"#{site['rank_eb']:.0f}  {site['roads']}{warn}", fontsize=14, weight="bold",
              va="top", color="#b30000" if flagged else "black")
    head.text(0, 0.35, f"{site['site_type'].replace('_', ' ').title()} in {site['city']}, "
              f"{site['county']} County, {state}   |   {site['lat']:.5f}, {site['lng']:.5f}   |   "
              f"site {site_id}", fontsize=8, va="top")
    head.text(0, -0.05, f"Map: https://www.openstreetmap.org/?mlat={site['lat']:.5f}&mlon={site['lng']:.5f}"
              f"#map=17/{site['lat']:.5f}/{site['lng']:.5f}", fontsize=7, va="top", color="#1f4e9a")

    _site_map(fig.add_subplot(gs[1, 0]), site_id, site, crashes, nearby, proj, radius, cell_m, major_levels)
    _numbers(fig.add_subplot(gs[1, 1]), site, years_before)
    _quarterly(fig.add_subplot(gs[2, :]), quarterly, pd.Period("2020Q1"))
    _hours(fig.add_subplot(gs[3, 0]), crashes)
    _conditions(fig.add_subplot(gs[3, 1]), prof, ref, site["site_type"])

    notes_ax = fig.add_subplot(gs[4, :])
    notes_ax.axis("off")
    notes_ax.set_title("Notes from the data (to check on site, not diagnoses)", fontsize=8, loc="left")
    notes = site_notes(site, prof, ref, flagged, last_year_ratio, src_growth)
    text = "\n".join("- " + _wrap(n, 125) for n in notes)
    notes_ax.text(0, 1, text, fontsize=7, va="top", linespacing=1.4)
    fig.text(0.96, 0.01, "Source: US Accidents (Moosavi et al.), CC BY-NC-SA 4.0. Severity = impact "
             "on traffic, not injury.", fontsize=5.5, ha="right", color="#666666")
    return fig


def _wrap(text, width):
    words, lines, line = text.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    lines.append(line)
    return "\n  ".join(lines)
