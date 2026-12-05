"""Maps: statewide site overview, the grouping check, and the top-50 map."""
from html import escape
from pathlib import Path

import folium
import matplotlib.pyplot as plt
import numpy as np

from src.sites import to_latlng

TYPE_COLOURS = {
    "intersection": "#d62728",
    "interchange": "#9467bd",
    "street_segment": "#1f77b4",
    "freeway_segment": "#ff7f0e",
}
# for colouring crashes by site on the zoomed map
PALETTE = ["#e41a1c", "#377eb8", "#4daf4a", "#984ea3", "#ff7f00", "#a65628",
           "#f781bf", "#999999", "#66c2a5", "#fc8d62", "#8da0cb", "#e78ac3"]


def plot_sites_static(table, out_path, min_crashes=3):
    t = table[table["n_before"] >= min_crashes]
    fig, ax = plt.subplots(figsize=(7, 8))
    # segments first so the (fewer) node sites are drawn on top of them
    for kind, colour in reversed(TYPE_COLOURS.items()):
        s = t[t["site_type"] == kind]
        ax.scatter(s["lng"], s["lat"], s=np.clip(s["n_before"] / 20, 0.5, 30),
                   c=colour, alpha=0.5, linewidths=0, label=f"{kind} ({len(s):,})")
    ax.set_aspect(1 / np.cos(np.radians(t["lat"].mean())))
    ax.set_xlabel("longitude")
    ax.set_ylabel("latitude")
    ax.set_title(f"Sites with >= {min_crashes} crashes, 2016-2019\n(dot size = crash count)")
    ax.legend(markerscale=4, fontsize=8, loc="upper right")
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    return fig


def grouping_map(crashes, table, radius, out_path):
    """Crashes in a small area coloured by the site they were assigned to.

    crashes: before-period rows with Start_Lat/Start_Lng/site_id/site_type.
    Used to eyeball whether the grouping rules make sense on a real street grid.
    """
    centre = [crashes["Start_Lat"].mean(), crashes["Start_Lng"].mean()]
    m = folium.Map(location=centre, zoom_start=16, tiles="OpenStreetMap")

    ids = sorted(crashes["site_id"].dropna().unique())
    colour_of = {sid: PALETTE[i % len(PALETTE)] for i, sid in enumerate(ids)}

    # one marker per distinct location, sized by how many crashes it holds
    pts = (crashes.groupby(["site_id", "Start_Lat", "Start_Lng"]).size()
           .rename("n").reset_index())
    for r in pts.itertuples():
        folium.CircleMarker(
            [r.Start_Lat, r.Start_Lng], radius=2 + min(r.n, 30) ** 0.5,
            color=colour_of[r.site_id], fill=True, fill_opacity=0.7, weight=0,
            tooltip=f"{r.site_id} ({r.n} crashes here)",
        ).add_to(m)

    for sid, row in table.loc[table.index.isin(ids)].iterrows():
        popup = (f"<b>{sid}</b><br>{row['site_type']}<br>{row['roads']}<br>"
                 f"before-period crashes: {row['n_before']}")
        if row["site_type"] in radius:
            folium.Circle([row["lat"], row["lng"]], radius=radius[row["site_type"]],
                          color=TYPE_COLOURS[row["site_type"]], fill=False, weight=2,
                          popup=popup).add_to(m)
        else:
            folium.Marker([row["lat"], row["lng"]], popup=popup,
                          icon=folium.Icon(color="blue", icon="road", prefix="fa")).add_to(m)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out_path))
    return m


# ------------------------------------------------------------- top-50 map

def site_shape(site_id, radius, cell_m, proj):
    """The area a site covers, from its ID.

    INT:x:y / IC:x:y  -> ("circle", (lat, lng), radius in m)
    FS:cx:cy / SS:name:cx:cy -> ("rect", [[lat, lng] south-west, [lat, lng] north-east])
    """
    kind, rest = site_id.split(":", 1)
    a, b = rest.rsplit(":", 2)[-2:]
    if kind in ("INT", "IC"):
        lat, lng = to_latlng(np.array([float(a)]), np.array([float(b)]), proj)
        r = radius["intersection" if kind == "INT" else "interchange"]
        return "circle", (float(lat[0]), float(lng[0])), r
    cx, cy = int(a), int(b)
    lat, lng = to_latlng(np.array([cx, cx + 1]) * cell_m, np.array([cy, cy + 1]) * cell_m, proj)
    return "rect", [[float(lat[0]), float(lng[0])], [float(lat[1]), float(lng[1])]]


def _popup(sid, row, years_before, years_after):
    flag = ("<p style='color:#b30000'><b>Data warning:</b> crashes in 2019 fell below a quarter "
            "of this site's earlier rate: crashes stopped being recorded under this site (in CA, "
            "usually because a source renamed the road). "
            "Check before acting.</p>") if row["flagged"] else ""
    lines = [
        ("Rank (EB, main)", f"{row['rank_eb']:.0f}"),
        ("Rank (raw count)", f"{row['rank_raw']:.0f}"),
        ("Site type", row["site_type"].replace("_", " ")),
        ("Roads", row["roads"]),
        ("City", f"{row['city']}, {row['county']}"),
        ("Crashes 2016-19", f"{row['n_before']:.0f} ({row['n_before'] / years_before:.0f}/yr)"),
        ("Major (sev 3-4)", f"{row['n_major']:.0f} ({row['n_major'] / row['n_before']:.0%})"),
        ("Expected for similar sites", f"{row['mu_before'] / years_before:.1f}/yr"),
        ("EB estimate", f"{row['eb_total'] / years_before:.1f}/yr (weight on model {row['w']:.2f})"),
        ("Score (excess, major x3)", f"{row['score']:.0f}"),
        ("2020-21 (evaluation only)", f"{row['after_total'] / years_after:.0f}/yr"),
    ]
    rows = "".join(f"<tr><td><b>{escape(k)}</b></td><td>{escape(str(v))}</td></tr>" for k, v in lines)
    return f"<b>{escape(sid)}</b>{flag}<table style='font-size:12px'>{rows}</table>"


def _number_icon(text, colour, warning=False, hollow=False):
    border = "3px solid #b30000" if warning else "1px solid #333"
    bg = "white" if hollow else colour
    fg = colour if hollow else "white"
    return folium.DivIcon(
        icon_size=(24, 24), icon_anchor=(12, 12),
        html=(f"<div style='width:22px;height:22px;border-radius:11px;background:{bg};"
              f"border:{border};color:{fg};font:bold 11px sans-serif;text-align:center;"
              f"line-height:22px'>{text}</div>"))


def top50_map(r, eb_ids, raw_ids, radius, cell_m, proj, years_before, years_after, out_path):
    """Interactive map: EB top 50 (main) and the raw-count top 50 as a second layer.

    r: Phase 5 ranking joined with `flagged` and `after_total` columns.
    """
    eb = r.loc[list(eb_ids)].sort_values("rank_eb")
    m = folium.Map(location=[eb["lat"].mean(), eb["lng"].mean()], zoom_start=7, tiles="OpenStreetMap")

    layers = {
        "EB top 50 (main ranking)": (eb, "rank_eb", False),
        "Raw-count top 50 (comparison)": (r.loc[list(raw_ids)].sort_values("rank_raw"), "rank_raw", True),
    }
    for name, (df, rank_col, hollow) in layers.items():
        group = folium.FeatureGroup(name=name, show=not hollow)
        for sid, row in df.iterrows():
            colour = TYPE_COLOURS[row["site_type"]]
            popup = folium.Popup(_popup(sid, row, years_before, years_after), max_width=380)
            shape = site_shape(sid, radius, cell_m, proj)
            style = dict(color=colour, weight=2, fill=True, fill_opacity=0.15 if not hollow else 0.0,
                         dash_array="4" if hollow else None)
            if shape[0] == "circle":
                folium.Circle(shape[1], radius=shape[2], popup=popup, **style).add_to(group)
                at = shape[1]
            else:
                folium.Rectangle(shape[1], popup=popup, **style).add_to(group)
                at = [(shape[1][0][0] + shape[1][1][0]) / 2, (shape[1][0][1] + shape[1][1][1]) / 2]
            label = f"{row[rank_col]:.0f}"
            folium.Marker(at, popup=folium.Popup(_popup(sid, row, years_before, years_after), max_width=380),
                          tooltip=f"#{label} {row['roads']} ({row['city']})",
                          icon=_number_icon(label, colour, warning=bool(row["flagged"]) and not hollow,
                                            hollow=hollow)).add_to(group)
        group.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    legend = "".join(f"<div><span style='display:inline-block;width:12px;height:12px;"
                     f"background:{c};margin-right:6px'></span>{k.replace('_', ' ')}</div>"
                     for k, c in TYPE_COLOURS.items())
    m.get_root().html.add_child(folium.Element(
        "<div style='position:fixed;bottom:24px;left:12px;z-index:9999;background:white;"
        "padding:8px 10px;border:1px solid #999;font:12px sans-serif'>"
        "<b>Top-50 accident blackspots, 2016-2019</b>" + legend +
        "<div style='margin-top:4px'><span style='display:inline-block;width:12px;height:12px;"
        "border:3px solid #b30000;border-radius:7px;margin-right:4px'></span>data warning (2019 drop)</div>"
        "<div>Number = rank. Click a site for details.</div></div>"))
    m.fit_bounds([[eb["lat"].min(), eb["lng"].min()], [eb["lat"].max(), eb["lng"].max()]])
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out_path))
    return m


def plot_top50_static(r, eb_ids, raw_ids, all_sites, zoom, out_path):
    """Two panels for the slides: the whole state, and a zoom on the busiest area."""
    eb = r.loc[list(eb_ids)]
    raw_only = r.loc[[s for s in raw_ids if s not in set(eb_ids)]]
    bg = all_sites[all_sites["n_before"] >= 3]
    fig, axes = plt.subplots(1, 2, figsize=(13, 7), gridspec_kw={"width_ratios": [1, 1.25]})
    for ax, zoomed in zip(axes, (False, True)):
        ax.scatter(bg["lng"], bg["lat"], s=0.3, c="#cccccc", linewidths=0, label="all sites (3+ crashes)")
        for kind, colour in TYPE_COLOURS.items():
            s = eb[eb["site_type"] == kind]
            ax.scatter(s["lng"], s["lat"], s=60, c=colour, edgecolors="k", linewidths=0.6,
                       label=f"EB top 50: {kind.replace('_', ' ')} ({len(s)})", zorder=3)
        warn = eb[eb["flagged"]]
        ax.scatter(warn["lng"], warn["lat"], s=160, facecolors="none", edgecolors="#b30000",
                   linewidths=1.8, label=f"data warning ({len(warn)})", zorder=4)
        ax.scatter(raw_only["lng"], raw_only["lat"], s=45, facecolors="none", edgecolors="#555",
                   linewidths=1, marker="s", label=f"raw top 50 only ({len(raw_only)})", zorder=2)
        if zoomed:
            ax.set_xlim(*zoom["lng"])
            ax.set_ylim(*zoom["lat"])
            inside = eb[eb["lng"].between(*zoom["lng"]) & eb["lat"].between(*zoom["lat"])]
            for sid, row in inside.iterrows():
                ax.annotate(f"{row['rank_eb']:.0f}", (row["lng"], row["lat"]), fontsize=7,
                            xytext=(4, 4), textcoords="offset points", zorder=5)
            ax.set_title(f"Los Angeles area ({len(inside)} of the EB top 50; number = rank)")
        else:
            ax.add_patch(plt.Rectangle((zoom["lng"][0], zoom["lat"][0]), zoom["lng"][1] - zoom["lng"][0],
                                       zoom["lat"][1] - zoom["lat"][0], fill=False, ls="--", lw=1))
            ax.set_title("California")
            ax.legend(fontsize=7, loc="upper right", markerscale=1)
        ax.set_aspect(1 / np.cos(np.radians(ax.get_ylim()[0] / 2 + ax.get_ylim()[1] / 2)))
        ax.set_xlabel("longitude")
        ax.set_ylabel("latitude")
    fig.suptitle("Top-50 accident blackspots ranked by Empirical Bayes, 2016-2019")
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
