"""Phase 6: do the sites ranked on 2016-2019 stay bad in 2020-2021?

Tests from Cheng & Washington (2008), "New criteria for evaluating methods
of identifying hot spots":

  site consistency      crashes in the after period at the top-n sites picked
                        in the before period (higher = the method picked
                        sites that really are bad)
  method consistency    how many of the top-n sites the same method picks
                        again when it is applied to the after period
  total rank difference sum over the before top-n of |before rank - after rank|
                        (lower = more stable)

Uncertainty: block bootstrap over calendar weeks of the after period, so
that crashes in the same week (weather, holidays, incidents) stay together.
"""
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from src import ranking as R


def after_counts(after, index, major_levels, weight):
    """Per-site counts in the after period (matched crashes only)."""
    a = after.dropna(subset=["site_id"])
    major = a["Severity"].isin(major_levels)
    src2 = a["Source"].astype(str).eq("Source2")
    g = pd.DataFrame({"site_id": a["site_id"], "total": 1, "major": major.astype(int),
                      "source2": src2.astype(int), "source2_major": (src2 & major).astype(int)})
    out = g.groupby("site_id").sum().reindex(index, fill_value=0)
    out["weighted"] = (out["total"] - out["major"]) + weight * out["major"]
    return out


def source_trend(before, after, index, years_before, years_after):
    """What each site would have per year in the after period if each of its
    sources simply followed that source's statewide change.

    Source1 roughly tripled and Source2 halved after 2019 (Phase 2), so a
    site mostly reported by Source2 "drops" even if nothing changed on the
    road. Comparing with this trend separates that from regression to the mean.
    """
    b = before.dropna(subset=["site_id"])
    a = after.dropna(subset=["site_id"])
    growth = ((a["Source"].astype(str).value_counts() / years_after)
              / (b["Source"].astype(str).value_counts() / years_before))
    per_site = pd.crosstab(b["site_id"], b["Source"].astype(str)).reindex(index, fill_value=0)
    return (per_site / years_before * growth.reindex(per_site.columns)).sum(axis=1), growth


def last_year_rates(before, index, last_year_start, first):
    """Crashes in the last before-year, and the yearly rate before it, per site."""
    b = before.dropna(subset=["site_id"])
    last = b["Start_Time"] >= last_year_start
    n_last = b.loc[last, "site_id"].value_counts().reindex(index, fill_value=0)
    early_years = (last_year_start - first).days / 365.25
    early_rate = b.loc[~last, "site_id"].value_counts().reindex(index, fill_value=0) / early_years
    return n_last, early_rate


def continuity_flag(before, index, last_year_start, first, threshold, min_rate=12):
    """Sites whose crash count in the last before-year fell below `threshold`
    times their earlier yearly rate: a sign that crashes stopped being
    recorded under this site. In CA that happened when a source renamed the
    road (street name -> freeway or another street name), which moves the
    crashes to another site. Uses before-period data only.

    Only sites with at least `min_rate` crashes a year are judged: for a
    small site a quiet year is normal chance, while P(K <= 2 | mean 12) is
    about 0.0005.
    """
    n_last, early_rate = last_year_rates(before, index, last_year_start, first)
    # the last before-year is one calendar year, so n_last is already per year
    return (early_rate >= min_rate) & (n_last < threshold * early_rate)


def area_counts(after_xy, ids, radius, cell_m, major_levels):
    """After-period crashes inside each site's AREA, whatever road name they carry.

    Street stretches are keyed by (street name, cell), so if a source renames a
    road (Source2 changed "MANCHESTER AVE" to "FIRESTONE BLVD" in 2019) its
    crashes stop matching the site. This counts by location only:
    intersections/interchanges = every crash within the radius of the centre,
    stretches = every crash in the 500 m cell. It is a loose upper bound
    (a cell can also hold a freeway), used next to the strict name-based count.

    after_xy: after-period crashes with x, y (metres) and Severity.
    """
    x, y = after_xy["x"].to_numpy(), after_xy["y"].to_numpy()
    major = after_xy["Severity"].isin(major_levels).to_numpy()
    tree = cKDTree(np.column_stack([x, y]))
    cells = (pd.DataFrame({"cx": np.floor(x / cell_m).astype(np.int64),
                           "cy": np.floor(y / cell_m).astype(np.int64), "major": major})
             .groupby(["cx", "cy"])["major"].agg(["size", "sum"]))
    rows = {}
    for sid in ids:
        kind, rest = sid.split(":", 1)
        a, b = rest.rsplit(":", 2)[-2:]
        if kind in ("INT", "IC"):
            idx = tree.query_ball_point([float(a), float(b)], radius["intersection" if kind == "INT" else "interchange"])
            rows[sid] = (len(idx), int(major[idx].sum()))
        else:
            key = (int(a), int(b))
            rows[sid] = tuple(int(v) for v in cells.loc[key]) if key in cells.index else (0, 0)
    return pd.DataFrame.from_dict(rows, orient="index", columns=["total", "major"])


def major_by_source(after, ids, major_levels):
    """Major crashes and major share per source for one list (2020-2021).

    Sources code severity differently, so a list with more Source2 sites has
    more 'major' crashes for that reason alone; within one source the
    comparison is fair.
    """
    a = after[after["site_id"].isin(set(ids))]
    major = a["Severity"].isin(major_levels)
    g = major.groupby(a["Source"].astype(str)).agg(["size", "sum"])
    g.columns = ["crashes", "major"]
    g["major_share"] = g["major"] / g["crashes"]
    return g


def site_consistency(top, values):
    return float(values.loc[list(top)].sum())


def total_rank_difference(top, rank_before, rank_after):
    top = list(top)
    return int((rank_before.loc[top] - rank_after.loc[top]).abs().sum())


def week_block_bootstrap(after, lists, major_levels, weight, reps, seed):
    """Bootstrap the after-period totals of each list by resampling weeks.

    lists: {name: site ids}. Returns a DataFrame with one row per replicate
    and columns <name>_<measure> for measure in total / major / weighted.
    """
    a = after.dropna(subset=["site_id"])
    sites = sorted(set().union(*map(set, lists.values())))
    a = a[a["site_id"].isin(sites)]
    week = a["Start_Time"].dt.to_period("W").astype(str)
    weeks = np.sort(week.unique())
    major = a["Severity"].isin(major_levels).astype(int)

    # week x site matrices of counts; a replicate is a sum of sampled rows
    def matrix(values):
        m = (pd.DataFrame({"week": week, "site": a["site_id"], "v": values})
             .pivot_table(index="week", columns="site", values="v", aggfunc="sum", fill_value=0)
             .reindex(index=weeks, columns=sites, fill_value=0))
        return m.to_numpy(float)

    tot, maj = matrix(np.ones(len(a))), matrix(major.to_numpy())
    col = {s: i for i, s in enumerate(sites)}
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(reps):
        pick = rng.integers(0, len(weeks), len(weeks))
        t, m = tot[pick].sum(axis=0), maj[pick].sum(axis=0)
        row = {}
        for name, ids in lists.items():
            idx = [col[s] for s in ids]
            row[f"{name}_total"] = t[idx].sum()
            row[f"{name}_major"] = m[idx].sum()
            row[f"{name}_weighted"] = (t[idx] - m[idx]).sum() + weight * m[idx].sum()
        rows.append(row)
    return pd.DataFrame(rows)


def percentile_ci(x, level=0.95):
    lo, hi = np.percentile(x, [50 * (1 - level), 100 - 50 * (1 - level)])
    return float(lo), float(hi)


def eb_after(r, counts, growth, years_after, weight):
    """Apply the same EB method to the after period, for method consistency.

    The model's expected value is moved to the after period: per-year mu
    x 2 years x growth of matched crashes for that site type (reporting
    grew a lot after 2019, Phase 2). alpha and the severity prior stay as
    fitted on the before period; nothing is refitted on after data.
    """
    s = r[["site_type", "alpha", "p_major_prior", "m_major"]].copy()
    s["n_before"] = counts["total"]
    s["n_major"] = counts["major"]
    s["mu_before"] = r["mu_per_year"] * years_after * r["site_type"].map(growth)
    s.index.name = r.index.name
    return s.join(R.eb_scores(s, weight))
