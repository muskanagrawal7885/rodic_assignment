"""Phase 6: test the 2016-2019 rankings on 2020-2021.

This is the only script that reads the after period's crash-to-site file.
Rankings are taken as they are from Phase 5; nothing is refitted.

Outputs
  outputs/evaluation/summary.md, lists.csv, consistency.csv, bootstrap.csv,
                     rtm_by_list.csv, coverage.csv
  outputs/figures/13_after_period_totals.png, 14_before_vs_after.png

Usage:  python scripts/evaluate.py
"""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import evaluation as E  # noqa: E402
from src import ranking as R  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402
from src.sites import make_projection, to_xy  # noqa: E402

log = logging.getLogger("evaluate")
LABELS = {
    "eb": "EB, major weight 3 (main)",
    "raw": "raw count",
    "eb_w1": "EB, major weight 1",
    "raw_weighted": "raw minor + 3*major",
    "eb_to_aug2019": "EB, before period cut at Aug 2019",
    "eb_screened": "EB, continuity screen (post-hoc)",
    "raw_screened": "raw count, continuity screen (post-hoc)",
}
BOOT = ["eb", "raw", "eb_w1", "raw_weighted", "eb_screened", "raw_screened"]
DIFFS = [("eb", "raw"), ("eb_w1", "raw"), ("eb", "raw_weighted"), ("eb_screened", "raw_screened")]


def load(cfg):
    p = cfg["paths"]["processed"]
    st = cfg["state"]
    need = [p / f"{st}_ranking.parquet", p / f"{st}_crash_sites_after.parquet",
            p / f"{st}_crash_sites_before.parquet", p / f"{st}_model.json"]
    for f in need:
        if not f.exists():
            sys.exit(f"{f.name} not found - run the earlier phases first")
    r = pd.read_parquet(need[0])
    after = pd.read_parquet(need[1], columns=["Source", "Severity", "Start_Time", "site_id"])
    before = pd.read_parquet(need[2], columns=["Source", "Severity", "Start_Time", "site_id"])
    return r, after, before, json.loads(need[3].read_text())


def cut_before_period(r, before, info, cut, weight, major_levels, n):
    """Rank again with the before period ending at `cut`.

    Source1 coverage jumped from September 2019 (Phase 2), so the last four
    months of the before period look different from the rest. Same model,
    mu scaled to the shorter period.
    """
    b = before.dropna(subset=["site_id"])
    b = b[b["Start_Time"] < cut]
    first = pd.Timestamp(info["first"])
    years = (cut - first).days / 365.25
    s = r[["site_type", "alpha", "p_major_prior", "m_major", "mu_per_year"]].copy()
    s["n_before"] = b["site_id"].value_counts().reindex(r.index, fill_value=0)
    s["n_major"] = b.loc[b["Severity"].isin(major_levels), "site_id"].value_counts().reindex(r.index, fill_value=0)
    s["mu_before"] = s["mu_per_year"] * years
    s.index.name = r.index.name
    return R.top_n(s.join(R.eb_scores(s, weight)), "score", n)


def growth_by_type(r, counts, years_before, years_after):
    """After/before ratio of matched crashes per year, by site type."""
    before = r.groupby("site_type")["n_before"].sum() / years_before
    after = counts.join(r["site_type"]).groupby("site_type")["total"].sum() / years_after
    return (after / before).rename("growth")


def list_table(lists, r, counts, trend_site, oracle, years_before, years_after):
    total_after = counts["total"].sum()
    rows = []
    for name, ids in lists.items():
        ids = list(ids)
        c = counts.loc[ids]
        before_pa = r.loc[ids, "n_before"].sum() / years_before
        # what these sites would have if each of their sources followed its statewide change
        trend = trend_site.loc[ids].sum()
        rows.append({
            "list": LABELS[name],
            "after_total_per_year": c["total"].sum() / years_after,
            "after_major_per_year": c["major"].sum() / years_after,
            "after_weighted_per_year": c["weighted"].sum() / years_after,
            "after_source2_per_year": c["source2"].sum() / years_after,
            "share_of_all_after_crashes": c["total"].sum() / total_after,
            "share_of_best_possible_total": c["total"].sum() / counts.loc[oracle["total"], "total"].sum(),
            "share_of_best_possible_weighted": c["weighted"].sum() / counts.loc[oracle["weighted"], "weighted"].sum(),
            "before_total_per_year": before_pa,
            "after_vs_trend": c["total"].sum() / years_after / trend,
        })
    return pd.DataFrame(rows)


def consistency_table(r, counts, growth, years_after, weight, n):
    """Method consistency and total rank difference, same method in both periods."""
    after_raw = r[["n_before"]].assign(after=counts["total"])
    rank_raw_after = R.rank_by(after_raw, "after")
    top_raw_after = rank_raw_after.nsmallest(n).index

    eb_a = E.eb_after(r, counts, growth, years_after, weight)
    rank_eb_after = R.rank_by(eb_a, "score")
    top_eb_after = rank_eb_after.nsmallest(n).index

    top_raw = r.index[r["rank_raw"] <= n]
    top_eb = r.index[r["rank_eb"] <= n]
    return pd.DataFrame([
        {"method": "raw count", "method_consistency": R.overlap(top_raw, top_raw_after),
         "total_rank_difference": E.total_rank_difference(top_raw, r["rank_raw"], rank_raw_after)},
        {"method": "EB, major weight 3", "method_consistency": R.overlap(top_eb, top_eb_after),
         "total_rank_difference": E.total_rank_difference(top_eb, r["rank_eb"], rank_eb_after)},
    ])


def bootstrap_table(boot, years_after):
    rows = []
    for measure in ["total", "major", "weighted"]:
        for name in BOOT:
            x = boot[f"{name}_{measure}"] / years_after
            lo, hi = E.percentile_ci(x)
            rows.append({"measure": measure, "comparison": LABELS[name], "mean": x.mean(),
                         "ci_low": lo, "ci_high": hi})
        for a, b in DIFFS:
            d = (boot[f"{a}_{measure}"] - boot[f"{b}_{measure}"]) / years_after
            lo, hi = E.percentile_ci(d)
            rows.append({"measure": measure, "comparison": f"{LABELS[a]} minus {LABELS[b]}",
                         "mean": d.mean(), "ci_low": lo, "ci_high": hi,
                         "share_of_reps_above_0": (d > 0).mean()})
    return pd.DataFrame(rows)


def rtm_example(r, counts, trend_site, flags, lists, years_before, years_after):
    """Sites only one method picked: what happened to them afterwards?"""
    dropped = [s for s in lists["raw"] if s not in set(lists["eb"])]
    added = [s for s in lists["eb"] if s not in set(lists["raw"])]
    rows = []
    for group, ids in [("in raw top 50 only", dropped), ("in EB top 50 only", added)]:
        d = r.loc[ids, ["roads", "city", "site_type", "n_before", "n_major"]].copy()
        d["source2_share"] = r.loc[ids, "n_source2"] / r.loc[ids, "n_before"]
        d["flagged_2019"] = flags.loc[ids]
        d["before_per_year"] = d["n_before"] / years_before
        d["trend_per_year"] = trend_site.loc[ids]
        d["after_per_year"] = counts.loc[ids, "total"] / years_after
        d["after_major_per_year"] = counts.loc[ids, "major"] / years_after
        d["after_vs_trend"] = d["after_per_year"] / d["trend_per_year"]
        d.insert(0, "group", group)
        rows.append(d)
    return pd.concat(rows)


def location_only_table(cfg, after, lists, counts, major_levels, years_after):
    """Strict (name-based) vs loose (location-only) after-period counts per list."""
    p, st = cfg["paths"]["processed"], cfg["state"]
    model = json.loads((p / f"{st}_site_model.json").read_text())
    coords = pd.read_parquet(p / f"{st}_clean.parquet", columns=["ID", "Start_Lat", "Start_Lng", "period"])
    coords = coords[coords["period"] == "after"].drop(columns="period")
    a = pd.read_parquet(p / f"{st}_crash_sites_after.parquet", columns=["ID", "Severity"]).merge(coords, on="ID")
    a["x"], a["y"] = to_xy(a, make_projection(cfg["state_bbox"][st]))
    rows = []
    for k in ["eb", "raw", "eb_w1", "raw_weighted"]:
        loose = E.area_counts(a, lists[k], model["radius"], model["cell_m"], major_levels)
        rows.append({"list": LABELS[k],
                     "strict_total_per_year": counts.loc[list(lists[k]), "total"].sum() / years_after,
                     "location_only_total_per_year": loose["total"].sum() / years_after,
                     "strict_major_per_year": counts.loc[list(lists[k]), "major"].sum() / years_after,
                     "location_only_major_per_year": loose["major"].sum() / years_after})
    return pd.DataFrame(rows)


def coverage_table(after, before, r):
    a = after.assign(src=after["Source"].astype(str), matched=after["site_id"].notna())
    return (a.groupby("src").agg(after_crashes=("matched", "size"), matched_share=("matched", "mean"))
            .join(a[a["matched"]].groupby("src").size().rename("matched_crashes")))


def plot_totals(boot_tab, oracle_vals, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, measure in zip(axes, ["total", "major"]):
        t = boot_tab[(boot_tab["measure"] == measure) & ~boot_tab["comparison"].str.contains("minus")]
        y = np.arange(len(t))
        ax.barh(y, t["mean"], color="#9ecae1")
        ax.errorbar(t["mean"], y, xerr=[t["mean"] - t["ci_low"], t["ci_high"] - t["mean"]],
                    fmt="none", color="k", capsize=3)
        ax.axvline(oracle_vals[measure], color="#d62728", ls="--", label="best possible top 50")
        ax.set_yticks(y, t["comparison"])
        ax.set_xlabel(f"{measure} crashes per year, 2020-21")
        ax.legend(fontsize=8, loc="lower right")
    fig.suptitle("Crashes in 2020-2021 at the top 50 sites picked from 2016-2019 (95% week-block bootstrap)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_before_after(r, counts, lists, years_before, years_after, out_path):
    fig, ax = plt.subplots(figsize=(6.5, 6))
    eb, raw = set(lists["eb"]), set(lists["raw"])
    groups = {"both lists": eb & raw, "EB only": eb - raw, "raw only": raw - eb}
    colours = {"both lists": "#7f7f7f", "EB only": "#1f77b4", "raw only": "#d62728"}
    for g, ids in groups.items():
        ids = list(ids)
        ax.scatter(r.loc[ids, "n_before"] / years_before, counts.loc[ids, "total"] / years_after,
                   label=f"{g} ({len(ids)})", color=colours[g], s=25)
    lim = [0, max(ax.get_xlim()[1], ax.get_ylim()[1])]
    ax.plot(lim, lim, "k--", lw=1, label="same rate")
    ax.set_xlabel("crashes per year, 2016-2019")
    ax.set_ylabel("crashes per year, 2020-2021")
    ax.set_title("Top-50 sites: before vs after")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def fmt(df, digits=2):
    return df.to_markdown(index=False, floatfmt=f".{digits}f")


def main():
    setup_logging()
    cfg = load_config()
    R.refuse_sample_mode(cfg)
    n = cfg["evaluation"]["top_n"]
    w = cfg["severity"]["major_weight"]
    major_levels = cfg["severity"]["groups"]["major"]
    out_dir = cfg["paths"]["outputs"] / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)

    r, after, before, info = load(cfg)
    years_before = info["years"]
    a0, a1 = cfg["periods"]["after"]
    years_after = (pd.Timestamp(a1 + 1, 1, 1) - pd.Timestamp(a0, 1, 1)).days / 365.25
    counts = E.after_counts(after, r.index, major_levels, w)
    growth = growth_by_type(r, counts, years_before, years_after)
    trend_site, src_growth = E.source_trend(before, after, r.index, years_before, years_after)
    log.info("growth per year, after vs before, by source: %s", src_growth.round(2).to_dict())

    # post-hoc data-quality screen; the flag itself only looks at 2016-2019
    last_year = pd.Timestamp(cfg["periods"]["before"][1], 1, 1)
    flags = E.continuity_flag(before, r.index, last_year, pd.Timestamp(info["first"]),
                              cfg["evaluation"]["continuity_threshold"],
                              cfg["evaluation"]["continuity_min_rate"])
    kept = r[~flags]

    eb1 = r.drop(columns=R.eb_scores(r, w).columns).join(R.eb_scores(r, 1.0))
    lists = {
        "eb": r.index[r["rank_eb"] <= n],
        "raw": r.index[r["rank_raw"] <= n],
        "eb_w1": R.top_n(eb1, "score", n),
        "raw_weighted": R.top_n(r.assign(v=r["n_minor"] + w * r["n_major"]), "v", n),
        "eb_to_aug2019": cut_before_period(r, before, info, pd.Timestamp("2019-09-01"), w, major_levels, n),
        "eb_screened": R.top_n(kept, "score", n),
        "raw_screened": R.top_n(kept, "n_before", n),
    }
    oracle = {m: counts[m].nlargest(n).index for m in ["total", "weighted", "major"]}

    lt = list_table(lists, r, counts, trend_site, oracle, years_before, years_after)
    ct = consistency_table(r, counts, growth, years_after, w, n)
    log.info("bootstrap: %d replicates", cfg["evaluation"]["bootstrap_reps"])
    boot = E.week_block_bootstrap(after, {k: lists[k] for k in BOOT},
                                  major_levels, w, cfg["evaluation"]["bootstrap_reps"], cfg["random_seed"])
    bt = bootstrap_table(boot, years_after)
    rtm = rtm_example(r, counts, trend_site, flags, lists, years_before, years_after)
    flagged = pd.DataFrame([{"list": LABELS[k], "flagged_sites": int(flags.loc[list(lists[k])].sum())}
                            for k in ["eb", "raw", "eb_w1", "raw_weighted"]])
    area = location_only_table(cfg, after, lists, counts, major_levels, years_after)
    by_source = pd.concat([E.major_by_source(after, lists[k], major_levels).assign(list=LABELS[k])
                           for k in ["eb", "raw"]]).reset_index(names="source")
    cov = coverage_table(after, before, r)
    overlap_aug = R.overlap(lists["eb_to_aug2019"], lists["eb"])

    lt.to_csv(out_dir / "lists.csv", index=False)
    ct.to_csv(out_dir / "consistency.csv", index=False)
    bt.to_csv(out_dir / "bootstrap.csv", index=False)
    rtm.to_csv(out_dir / "rtm_by_list.csv")
    cov.to_csv(out_dir / "coverage.csv")
    growth.to_frame().to_csv(out_dir / "growth_by_type.csv")
    area.to_csv(out_dir / "location_only.csv", index=False)
    by_source.to_csv(out_dir / "major_by_source.csv", index=False)
    src_growth.rename("growth").to_frame().to_csv(out_dir / "growth_by_source.csv")

    figs = cfg["paths"]["figures"]
    oracle_vals = {"total": counts.loc[oracle["total"], "total"].sum() / years_after,
                   "major": counts.loc[oracle["major"], "major"].sum() / years_after}
    plot_totals(bt, oracle_vals, figs / "13_after_period_totals.png")
    plot_before_after(r, counts, lists, years_before, years_after, figs / "14_before_vs_after.png")

    rtm_summary = rtm.groupby("group").agg(sites=("n_before", "size"),
                                           before_per_year=("before_per_year", "sum"),
                                           trend_per_year=("trend_per_year", "sum"),
                                           after_per_year=("after_per_year", "sum"),
                                           after_major_per_year=("after_major_per_year", "sum")).reset_index()
    text = "\n".join([
        f"# Evaluation on 2020-2021 - {cfg['state']}", "",
        f"- rankings from 2016-2019 ({years_before:.2f} y), tested on 2020-2021 ({years_after:.2f} y)",
        f"- after-period crashes matched to a before-period site: {after['site_id'].notna().mean():.1%}",
        "- growth of matched crashes per year (after / before), by type: "
        + ", ".join(f"{k} {v:.2f}" for k, v in growth.items()),
        "- by source: " + ", ".join(f"{k} {v:.2f}" for k, v in src_growth.items()),
        f"- bootstrap: {cfg['evaluation']['bootstrap_reps']} replicates, resampling calendar weeks "
        f"(seed {cfg['random_seed']})", "",
        "## Site consistency: crashes in 2020-2021 at each top 50", "", fmt(lt, 3), "",
        "after_vs_trend: after-period crashes / what the same sites would have if each of their "
        "sources followed its statewide change. Below 1 = the sites fell back by more than "
        "the reporting change explains (regression to the mean, or local coverage loss).", "",
        "## Continuity screen (POST-HOC)", "",
        "A flagged site stopped having crashes recorded under it in the last before-year. In CA "
        "the cause was a source renaming the road (e.g. MANCHESTER AVE -> FIRESTONE BLVD, "
        "WHITTIER BLVD -> I-605 in 2019), not a feed that stopped.", "",
        f"Flag: crashes in {cfg['periods']['before'][1]} below "
        f"{cfg['evaluation']['continuity_threshold']:.0%} of the site's earlier yearly rate "
        f"(before-period data only; sites with at least {cfg['evaluation']['continuity_min_rate']} "
        f"crashes a year). {int(flags.sum()):,} of {len(flags):,} sites flagged. "
        "This rule was added after seeing the 2020-2021 results, so the screened lists are "
        "an optimistic, exploratory check, not a clean test.", "", fmt(flagged, 0), "",
        "## Bootstrap (crashes per year, 95% interval)", "", fmt(bt), "",
        "## Robustness: sites by location only (ignoring road names)", "", fmt(area, 1), "",
        "strict = crashes matched to the site by the Phase 3 rules (street stretches by name). "
        "location_only = every 2020-2021 crash in the site's circle or 500 m cell, whatever its "
        "road name (a loose upper bound: a cell can also hold a freeway). If a source renames a "
        "road, the strict count misses those crashes; the location-only count does not.", "",
        "## Major crashes by reporting source (2020-2021)", "", fmt(by_source, 3), "",
        "Sources code severity differently, so the fair comparison of major shares is within "
        "one source.", "",
        "## Method consistency and total rank difference (same method in both periods)", "",
        fmt(ct, 0), "",
        f"The EB list made with the before period cut at 2019-08-31 shares {overlap_aug} of {n} sites "
        "with the main EB list.", "",
        "## Sites that only one method picked", "", fmt(rtm_summary), "",
        fmt(rtm.reset_index()[["group", "roads", "city", "n_before", "n_major", "source2_share",
                               "flagged_2019", "before_per_year", "trend_per_year", "after_per_year",
                               "after_major_per_year", "after_vs_trend"]]), "",
        "## Coverage of the after period by source", "", cov.to_markdown(floatfmt=".3f"),
    ])
    (out_dir / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
