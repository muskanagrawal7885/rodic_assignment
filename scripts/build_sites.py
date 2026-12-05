"""Phase 3: group crashes into sites and check the result.

Sites are built from 2016-2019 crashes only. 2020-2021 crashes are then
matched to those frozen sites with the same rules.

Outputs
  data/processed/<STATE>_sites.parquet               one row per site (before-period stats)
  data/processed/<STATE>_site_model.json             node centres, radii, cell size (to re-apply rules)
  data/processed/<STATE>_crash_sites_before.parquet  crash -> site, before period
  data/processed/<STATE>_crash_sites_after.parquet   crash -> site, after period (evaluation only)
  outputs/sites/summary.md, sensitivity.csv
  outputs/figures/09_sites_statewide.png
  outputs/maps/site_grouping_demo.html

Usage:  python scripts/build_sites.py [--sensitivity]
"""
import argparse
import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import pandas as pd  # noqa: E402

from src import maps, sites  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402

log = logging.getLogger("build_sites")
KEEP = ["ID", "Source", "Severity", "Start_Time", "Year", "period"]


def load_periods(cfg):
    path = cfg["paths"]["processed"] / f"{cfg['state']}_clean.parquet"
    if not path.exists():
        sys.exit(f"{path.name} not found - run scripts/run_eda.py first")
    df = pd.read_parquet(path)
    no_street = df["Street_norm"].isna()
    log.info("dropping %d crashes with no street name (%.2f%%)", no_street.sum(), 100 * no_street.mean())
    df = df[~no_street]
    before = df[df["period"] == "before"].copy()
    after = df[df["period"] == "after"].copy()
    return before, after, int(no_street.sum())


def run(before, after, cfg, proj):
    model = sites.build_sites(before, cfg, proj)
    a_before = sites.assign_sites(before, model, proj)
    table = sites.site_table(before, a_before, proj, cfg)
    a_after = sites.match_to_sites(after, model, proj, set(table.index))
    return model, a_before, table, a_after


def sensitivity(before, after, cfg, proj):
    """How the main numbers move with the radius and the cell size."""
    rows = []
    variants = ([(r, 150, 500) for r in (50, 76, 100)]
                + [(76, ic, 500) for ic in (100, 250)]
                + [(76, 150, s) for s in (300, 1000)])
    for radius, ic_radius, seg in variants:
        c = json.loads(json.dumps(cfg, default=str))  # cheap deep copy
        c["sites"]["intersection_radius_m"] = radius
        c["sites"]["interchange_radius_m"] = ic_radius
        c["sites"]["segment_length_m"] = seg
        _, a_b, table, a_a = run(before, after, c, proj)
        rows.append({
            "intersection_radius_m": radius,
            "interchange_radius_m": ic_radius,
            "segment_length_m": seg,
            "sites": len(table),
            "share_crashes_at_intersections": round(a_b["site_type"].eq("intersection").mean(), 3),
            "share_crashes_at_interchanges": round(a_b["site_type"].eq("interchange").mean(), 3),
            "share_sites_with_1_crash": round(table["n_before"].eq(1).mean(), 3),
            "median_crashes_per_site": table["n_before"].median(),
            "after_matched_share": round(a_a["site_id"].notna().mean(), 3),
        })
        log.info("sensitivity %s", rows[-1])
    return pd.DataFrame(rows)


def summary_md(cfg, table, a_before, a_after, after, model, n_no_street):
    by_type = table.groupby("site_type").agg(sites=("n_before", "size"), crashes=("n_before", "sum"),
                                             median=("n_before", "median"), max=("n_before", "max"))
    by_type["share_of_crashes"] = (by_type["crashes"] / by_type["crashes"].sum()).round(3)

    bins = pd.cut(table["n_before"], [0, 1, 4, 9, 49, 199, float("inf")],
                  labels=["1", "2-4", "5-9", "10-49", "50-199", "200+"])
    dist = bins.value_counts().sort_index().rename("sites").to_frame()
    dist["share"] = (dist["sites"] / len(table)).round(3)

    matched = a_after["site_id"].notna()
    by_src = matched.groupby(after["Source"].astype(str)).mean().round(3)
    by_type_after = a_after.loc[matched, "site_type"].value_counts(normalize=True).round(3)

    top = table.head(15)[["site_type", "roads", "city", "n_before", "n_minor", "n_major"]]

    lines = [
        f"# Sites - {cfg['state']}", "",
        "Built from before-period crashes only. See docs/phase3_sites.md for the rules.", "",
        f"- crashes dropped for missing street: {n_no_street:,}",
        f"- before-period crashes assigned: {a_before['site_id'].notna().sum():,} of {len(a_before):,}",
        f"- sites: {len(table):,}",
        "",
        "## Sites by type", "", by_type.to_markdown(), "",
        "## Crashes per site (before period)", "", dist.to_markdown(), "",
        "## After period (2020-2021) matched to frozen sites", "",
        f"- matched: {matched.sum():,} of {len(after):,} ({matched.mean():.1%})",
        "", "Matched share by source:", "", by_src.to_frame("matched_share").to_markdown(), "",
        "Matched crashes by site type:", "", by_type_after.to_frame("share").to_markdown(), "",
        "## 15 sites with most before-period crashes (raw count, not the ranking)", "", top.to_markdown(),
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sensitivity", action="store_true", help="also run radius / cell-size variants")
    args = parser.parse_args()

    setup_logging()
    cfg = load_config()
    if cfg["loading"].get("sample_frac"):
        log.warning("SAMPLE MODE: site counts will be thinned")
    state = cfg["state"]
    bbox = cfg["state_bbox"].get(state)
    if bbox is None:
        sys.exit(f"add a state_bbox entry for {state} in config.yaml")
    proj = sites.make_projection(bbox)
    processed = cfg["paths"]["processed"]
    out_dir = cfg["paths"]["outputs"] / "sites"
    out_dir.mkdir(parents=True, exist_ok=True)

    before, after, n_no_street = load_periods(cfg)

    t0 = time.time()
    model, a_before, table, a_after = run(before, after, cfg, proj)
    log.info("sites built and matched in %.0f s", time.time() - t0)

    table.to_parquet(processed / f"{state}_sites.parquet")
    before[KEEP].join(a_before).to_parquet(processed / f"{state}_crash_sites_before.parquet", index=False)
    after[KEEP].join(a_after).to_parquet(processed / f"{state}_crash_sites_after.parquet", index=False)
    (processed / f"{state}_site_model.json").write_text(json.dumps({
        "nodes": {k: v.tolist() for k, v in model["nodes"].items()},
        "radius": model["radius"],
        "cell_m": model["cell_m"],
    }))

    text = summary_md(cfg, table, a_before, a_after, after, model, n_no_street)
    if args.sensitivity:
        sens = sensitivity(before, after, cfg, proj)
        sens.to_csv(out_dir / "sensitivity.csv", index=False)
        text += "\n\n## Sensitivity to radius and cell size\n\n" + sens.to_markdown(index=False)
    (out_dir / "summary.md").write_text(text, encoding="utf-8")

    maps.plot_sites_static(table, cfg["paths"]["figures"] / "09_sites_statewide.png",
                           cfg["sites"]["min_crashes_to_plot"])
    area = cfg["sites"]["demo_area"]
    demo = before.join(a_before)
    demo = demo[demo["Start_Lat"].between(*area["lat"]) & demo["Start_Lng"].between(*area["lng"])]
    maps.grouping_map(demo, table, model["radius"], cfg["paths"]["maps"] / "site_grouping_demo.html")

    print(text)


if __name__ == "__main__":
    main()
